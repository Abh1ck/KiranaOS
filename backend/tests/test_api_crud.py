def test_health_and_mcp_status(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["database"]["ok"] is True

    mcp = client.get("/api/v1/mcp/status")
    assert mcp.status_code == 200
    assert len(mcp.json()["servers"]) == 6


def test_inventory_crud_and_negative_stock_block(client):
    # Create product
    create_res = client.post(
        "/api/v1/products",
        json={
            "name": "Britannia Good Day 100g",
            "sku": "KIR-GD-100",
            "category_name": "Snacks",
            "unit": "pack",
            "purchase_price": 16.0,
            "selling_price": 20.0,
            "tax_rate": 18.0,
            "stock_quantity": 12.0,
            "min_stock_level": 5.0,
        },
    )
    assert create_res.status_code == 201
    prod_id = create_res.json()["id"]

    # Negative stock must fail with 400
    bad_stock = client.post(
        f"/api/v1/products/{prod_id}/stock",
        json={"quantity_delta": -20, "movement_type": "sale", "note": "Oversell"},
    )
    assert bad_stock.status_code == 400

    # Valid adjustment succeeds
    ok_stock = client.post(
        f"/api/v1/products/{prod_id}/stock",
        json={"quantity_delta": 8, "movement_type": "purchase", "note": "Restock"},
    )
    assert ok_stock.status_code == 200
    assert ok_stock.json()["stock_quantity"] == 20.0

    # Delete product
    del_res = client.delete(f"/api/v1/products/{prod_id}")
    assert del_res.status_code == 200


def test_billing_calculation_order_invoice_pdf_and_payment(client):
    # Backend calculation: 2x Maggi (14 * 2 = 28 + 12% GST = 31.36) + 1x Amul Milk (54, 0% GST) = 85.36
    calc = client.post(
        "/api/v1/orders/calculate",
        json={
            "items": [
                {"product_id": "prod-1", "quantity": 2},
                {"product_id": "prod-2", "quantity": 1},
            ],
            "discount_amount": 0,
        },
    )
    assert calc.status_code == 200
    data = calc.json()
    assert data["subtotal"] == 82.0
    assert data["tax_amount"] == 3.36
    assert data["total_amount"] == 85.36

    # Create confirmed credit order with idempotency key
    ord_res = client.post(
        "/api/v1/orders",
        json={
            "customer_id": "cust-1",
            "items": [
                {"product_id": "prod-1", "quantity": 2},
                {"product_id": "prod-2", "quantity": 1},
            ],
            "payment_method": "credit",
            "source": "pos",
            "confirm_immediately": True,
            "idempotency_key": "idem-test-001",
        },
    )
    assert ord_res.status_code == 201
    order = ord_res.json()
    assert order["total_amount"] == 85.36
    assert order["payment_status"] == "pending"

    # Idempotent retry returns same order without double-charging
    retry = client.post(
        "/api/v1/orders",
        json={
            "customer_id": "cust-1",
            "items": [
                {"product_id": "prod-1", "quantity": 2},
                {"product_id": "prod-2", "quantity": 1},
            ],
            "payment_method": "credit",
            "source": "pos",
            "confirm_immediately": True,
            "idempotency_key": "idem-test-001",
        },
    )
    assert retry.status_code == 201
    assert retry.json()["id"] == order["id"]

    # Stock deducted once: Maggi 48 -> 46, Milk 6 -> 5
    prods = {p["id"]: p for p in client.get("/api/v1/products").json()}
    assert prods["prod-1"]["stock_quantity"] == 46.0
    assert prods["prod-2"]["stock_quantity"] == 5.0

    # Download PDF invoice
    pdf_res = client.get(f"/api/v1/invoices/{order['invoice_id']}/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # Record payment
    pay_res = client.post(
        f"/api/v1/orders/{order['id']}/payments",
        json={"amount": 85.36, "method": "upi"},
    )
    assert pay_res.status_code == 201
    updated_order = client.get(f"/api/v1/orders/{order['id']}").json()
    assert updated_order["payment_status"] == "paid"


def test_customers_suppliers_analytics_calls_and_settings(client):
    cust = client.get("/api/v1/customers/cust-1").json()
    assert cust["name"] == "Rahul Verma"
    assert len(cust["recent_orders"]) > 0
    assert len(cust["favourite_products"]) > 0

    # Reorder suggestions & PO receive adds stock
    suggestions = client.get("/api/v1/suppliers/reorder-suggestions").json()
    assert any(s["product_id"] == "prod-2" for s in suggestions)

    po_res = client.post(
        "/api/v1/purchase-orders",
        json={
            "supplier_id": "sup-1",
            "items": [{"product_id": "prod-2", "quantity": 10}],
        },
    )
    assert po_res.status_code == 201
    po_id = po_res.json()["id"]
    recv_res = client.patch(f"/api/v1/purchase-orders/{po_id}/status", json={"status": "received"})
    assert recv_res.status_code == 200
    prods = {p["id"]: p for p in client.get("/api/v1/products").json()}
    assert prods["prod-2"]["stock_quantity"] == 16.0

    # Dashboard & Growth Insights
    dash = client.get("/api/v1/dashboard?period=weekly").json()
    assert dash["kpis"]["orders_count"] > 0
    growth = client.get("/api/v1/analytics/growth").json()
    assert growth["monthly_revenue"] > 0
    assert growth["forecasts"][0]["is_estimate"] is True

    # Consent enforcement on calls (cust-2 has call_consent=False)
    blocked_call = client.post(
        "/api/v1/calls/initiate",
        json={"customer_id": "cust-2", "language": "en", "approved": True},
    )
    assert blocked_call.status_code == 403

    ok_call = client.post(
        "/api/v1/calls/initiate",
        json={"customer_id": "cust-1", "language": "hi", "approved": True},
    )
    assert ok_call.status_code == 201
    assert ok_call.json()["is_simulated"] is True

    # Settings update persistence
    patch_set = client.patch("/api/v1/settings", json={"preferred_language": "hi"})
    assert patch_set.status_code == 200
    assert patch_set.json()["preferred_language"] == "hi"
