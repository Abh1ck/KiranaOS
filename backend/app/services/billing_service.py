from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import AuditLog, Customer, Invoice, Order, OrderItem, Payment, Product, Store
from app.schemas.domain import (
    BillCalculateRequest,
    OrderCreateRequest,
    PaymentRecordRequest,
)
from app.services import pdf_service
from app.services.inventory_service import apply_stock_delta


def _round2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _next_sequence_number(db: Session, model, prefix: str, field) -> str:
    count = db.scalar(select(func.count()).select_from(model)) or 0
    return f"{prefix}-{count + 1:04d}"


def serialize_order(order: Order) -> dict:
    return {
        "id": order.id,
        "order_number": order.order_number,
        "customer_id": order.customer_id,
        "customer_name": order.customer.name if order.customer else "Walk-in Customer",
        "status": order.status,
        "payment_status": order.payment_status,
        "payment_method": order.payment_method,
        "source": order.source,
        "subtotal": float(order.subtotal),
        "discount_amount": float(order.discount_amount),
        "tax_amount": float(order.tax_amount),
        "total_amount": float(order.total_amount),
        "invoice_id": order.invoice.id if order.invoice else None,
        "invoice_number": order.invoice.invoice_number if order.invoice else None,
        "created_at": order.created_at,
        "items": [
            {
                "product_id": item.product_id,
                "product_name": item.product_name_snapshot,
                "quantity": float(item.quantity),
                "unit": item.product.unit if item.product else "pcs",
                "unit_price": float(item.unit_price),
                "tax_rate": float(item.tax_rate),
                "tax_amount": float(item.tax_amount),
                "line_total": float(item.line_total),
            }
            for item in order.items
        ],
    }


def calculate_bill(db: Session, store_id: str, payload: BillCalculateRequest) -> dict:
    lines_out = []
    subtotal = Decimal("0.00")
    total_tax = Decimal("0.00")
    all_in_stock = True

    # Aggregate duplicate product lines safely for stock check
    requested_by_product: dict[str, Decimal] = {}
    for line in payload.items:
        requested_by_product[line.product_id] = requested_by_product.get(
            line.product_id, Decimal("0")
        ) + Decimal(str(line.quantity))

    products_map: dict[str, Product] = {}
    for pid in requested_by_product:
        prod = db.scalar(
            select(Product).where(
                Product.id == pid, Product.store_id == store_id, Product.is_active.is_(True)
            )
        )
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product '{pid}' not found")
        products_map[pid] = prod

    for line in payload.items:
        prod = products_map[line.product_id]
        qty = Decimal(str(line.quantity))
        line_sub = _round2(prod.selling_price * qty)
        line_tax = _round2((line_sub * prod.tax_rate) / Decimal("100"))
        subtotal += line_sub
        total_tax += line_tax

        sufficient = prod.stock_quantity >= requested_by_product[line.product_id]
        if not sufficient:
            all_in_stock = False

        lines_out.append(
            {
                "product_id": prod.id,
                "product_name": prod.name,
                "unit": prod.unit,
                "quantity": float(qty),
                "unit_price": float(prod.selling_price),
                "tax_rate": float(prod.tax_rate),
                "tax_amount": float(line_tax),
                "line_total": float(line_sub),
                "available_stock": float(prod.stock_quantity),
                "is_stock_sufficient": sufficient,
            }
        )

    discount = min(subtotal, _round2(Decimal(str(payload.discount_amount))))
    grand_total = max(Decimal("0.00"), _round2(subtotal - discount + total_tax))

    return {
        "items": lines_out,
        "subtotal": float(_round2(subtotal)),
        "discount_amount": float(discount),
        "tax_amount": float(_round2(total_tax)),
        "total_amount": float(grand_total),
        "all_in_stock": all_in_stock,
    }


def create_order(db: Session, store_id: str, payload: OrderCreateRequest) -> dict:
    # Idempotency check prevents duplicate orders/invoices
    if payload.idempotency_key:
        existing = db.scalar(
            select(Order)
            .options(
                joinedload(Order.customer),
                joinedload(Order.items).joinedload(OrderItem.product),
                joinedload(Order.invoice),
            )
            .where(
                Order.store_id == store_id,
                Order.idempotency_key == payload.idempotency_key,
            )
        )
        if existing:
            return serialize_order(existing)

    customer: Customer | None = None
    if payload.customer_id:
        customer = db.scalar(
            select(Customer).where(
                Customer.id == payload.customer_id, Customer.store_id == store_id
            )
        )
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")

    calc = calculate_bill(
        db,
        store_id,
        BillCalculateRequest(items=payload.items, discount_amount=payload.discount_amount),
    )
    if payload.confirm_immediately and not calc["all_in_stock"]:
        raise HTTPException(
            status_code=400,
            detail="Insufficient stock for one or more items in this order",
        )

    now = datetime.now(timezone.utc)
    order_num = _next_sequence_number(
        db, Order, f"ORD-{now.strftime('%Y%m%d')}", Order.order_number
    )
    is_confirmed = payload.confirm_immediately
    is_credit = payload.payment_method == "credit"

    order = Order(
        store_id=store_id,
        order_number=order_num,
        customer_id=customer.id if customer else None,
        status="completed" if (is_confirmed and not is_credit) else ("confirmed" if is_confirmed else "draft"),
        payment_status=("pending" if is_credit else "paid") if is_confirmed else "unpaid",
        payment_method=payload.payment_method,
        source=payload.source,
        subtotal=Decimal(str(calc["subtotal"])),
        discount_amount=Decimal(str(calc["discount_amount"])),
        tax_amount=Decimal(str(calc["tax_amount"])),
        total_amount=Decimal(str(calc["total_amount"])),
        idempotency_key=payload.idempotency_key,
        notes=payload.notes,
        confirmed_at=now if is_confirmed else None,
    )
    db.add(order)
    db.flush()

    for line in calc["items"]:
        prod = db.scalar(select(Product).where(Product.id == line["product_id"]))
        assert prod is not None
        db.add(
            OrderItem(
                store_id=store_id,
                order_id=order.id,
                product_id=prod.id,
                product_name_snapshot=prod.name,
                quantity=Decimal(str(line["quantity"])),
                unit_price=prod.selling_price,
                cost_price_snapshot=prod.purchase_price,
                tax_rate=prod.tax_rate,
                tax_amount=Decimal(str(line["tax_amount"])),
                line_total=Decimal(str(line["line_total"])),
            )
        )
        if is_confirmed:
            apply_stock_delta(
                db,
                store_id=store_id,
                product=prod,
                delta=-Decimal(str(line["quantity"])),
                movement_type="sale",
                reference_type="order",
                reference_id=order.order_number,
                note=f"Order {order.order_number}",
            )

    if is_confirmed:
        inv_num = _next_sequence_number(
            db, Invoice, f"INV-{now.strftime('%Y')}", Invoice.invoice_number
        )
        invoice = Invoice(
            store_id=store_id,
            order_id=order.id,
            customer_id=customer.id if customer else None,
            invoice_number=inv_num,
            subtotal=order.subtotal,
            discount_amount=order.discount_amount,
            tax_amount=order.tax_amount,
            total_amount=order.total_amount,
            status=order.payment_status,
            issued_at=now,
        )
        db.add(invoice)
        db.flush()

        if not is_credit and order.total_amount > Decimal("0"):
            db.add(
                Payment(
                    store_id=store_id,
                    order_id=order.id,
                    invoice_id=invoice.id,
                    customer_id=customer.id if customer else None,
                    amount=order.total_amount,
                    method=payload.payment_method,
                    status="completed",
                    reference_code=f"SIM-{order.order_number}",
                    is_simulated=True,
                    paid_at=now,
                )
            )
        if customer:
            customer.total_spent += order.total_amount
            if is_credit:
                customer.outstanding_balance += order.total_amount

    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="order.created",
            entity_type="order",
            entity_id=order.id,
            details_json={
                "order_number": order.order_number,
                "total": float(order.total_amount),
                "confirmed": is_confirmed,
            },
        )
    )
    db.commit()
    return get_order(db, store_id, order.id)


def get_order(
    db: Session,
    store_id: str,
    order_id: str | None = None,
    order_number: str | None = None,
) -> dict:
    if not order_id and not order_number:
        raise HTTPException(status_code=400, detail="Either order_id or order_number is required")
    stmt = (
        select(Order)
        .options(
            joinedload(Order.customer),
            joinedload(Order.items).joinedload(OrderItem.product),
            joinedload(Order.invoice),
        )
        .where(Order.store_id == store_id)
    )
    if order_id:
        stmt = stmt.where(Order.id == order_id)
    else:
        stmt = stmt.where(Order.order_number == order_number)
    order = db.scalar(stmt)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return serialize_order(order)


def list_orders(
    db: Session,
    store_id: str,
    query: str = "",
    payment_status: str = "",
    limit: int = 100,
) -> list[dict]:
    stmt = (
        select(Order)
        .options(
            joinedload(Order.customer),
            joinedload(Order.items).joinedload(OrderItem.product),
            joinedload(Order.invoice),
        )
        .where(Order.store_id == store_id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    rows = db.scalars(stmt).unique().all()
    q = query.strip().lower()
    pay = payment_status.strip().lower()

    results = []
    for o in rows:
        cust_name = o.customer.name if o.customer else "Walk-in Customer"
        if q and q not in o.order_number.lower() and q not in cust_name.lower():
            continue
        if pay and pay != "all" and o.payment_status.lower() != pay:
            continue
        results.append(serialize_order(o))
    return results


def update_order_status(db: Session, store_id: str, order_id: str, new_status: str) -> dict:
    order = db.scalar(
        select(Order)
        .options(joinedload(Order.items), joinedload(Order.customer), joinedload(Order.invoice))
        .where(Order.id == order_id, Order.store_id == store_id)
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cancelled order cannot be updated")

    valid_transitions = {
        "draft": {"draft", "confirmed", "packed", "completed", "cancelled"},
        "confirmed": {"confirmed", "packed", "completed", "cancelled"},
        "packed": {"packed", "completed", "cancelled"},
        "completed": {"completed", "cancelled"},
        "cancelled": set(),
    }
    if new_status not in valid_transitions.get(order.status, set()):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid order status transition: {order.status} -> {new_status}",
        )

    was_deducted = order.status in {"confirmed", "packed", "completed"}
    will_deduct = new_status in {"confirmed", "packed", "completed"}

    if not was_deducted and will_deduct:
        for item in order.items:
            prod = db.scalar(select(Product).where(Product.id == item.product_id))
            if prod:
                apply_stock_delta(
                    db,
                    store_id=store_id,
                    product=prod,
                    delta=-item.quantity,
                    movement_type="sale",
                    reference_type="order",
                    reference_id=order.order_number,
                    note=f"Confirmed {order.order_number}",
                )
        order.confirmed_at = datetime.now(timezone.utc)
    elif was_deducted and new_status == "cancelled":
        for item in order.items:
            prod = db.scalar(select(Product).where(Product.id == item.product_id))
            if prod:
                apply_stock_delta(
                    db,
                    store_id=store_id,
                    product=prod,
                    delta=item.quantity,
                    movement_type="return",
                    reference_type="order",
                    reference_id=order.order_number,
                    note=f"Cancelled {order.order_number}",
                )

    order.status = new_status
    db.commit()
    return get_order(db, store_id, order.id)


def generate_or_get_invoice(db: Session, store_id: str, order_id: str) -> Invoice:
    order = db.scalar(
        select(Order)
        .options(joinedload(Order.invoice))
        .where(Order.id == order_id, Order.store_id == store_id)
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.invoice:
        return order.invoice

    now = datetime.now(timezone.utc)
    inv_num = _next_sequence_number(
        db, Invoice, f"INV-{now.strftime('%Y')}", Invoice.invoice_number
    )
    inv = Invoice(
        store_id=store_id,
        order_id=order.id,
        customer_id=order.customer_id,
        invoice_number=inv_num,
        subtotal=order.subtotal,
        discount_amount=order.discount_amount,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        status=order.payment_status,
        issued_at=now,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


def record_payment(
    db: Session, store_id: str, order_id: str, payload: PaymentRecordRequest
) -> dict:
    order = db.scalar(
        select(Order)
        .options(joinedload(Order.invoice), joinedload(Order.payments), joinedload(Order.customer))
        .where(Order.id == order_id, Order.store_id == store_id)
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if not order.invoice:
        generate_or_get_invoice(db, store_id, order.id)
        db.refresh(order)

    already_paid = sum(
        (p.amount for p in order.payments if p.status == "completed"), Decimal("0.00")
    )
    remaining = max(Decimal("0.00"), order.total_amount - already_paid)
    pay_amount = Decimal(str(payload.amount))

    if pay_amount > remaining and remaining > Decimal("0.00"):
        raise HTTPException(
            status_code=400,
            detail=f"Payment amount ₹{float(pay_amount)} exceeds remaining balance ₹{float(remaining)}",
        )

    now = datetime.now(timezone.utc)
    payment = Payment(
        store_id=store_id,
        order_id=order.id,
        invoice_id=order.invoice.id if order.invoice else None,
        customer_id=order.customer_id,
        amount=pay_amount,
        method=payload.method,
        status="completed",
        reference_code=payload.reference_code or f"SIM-PAY-{now.strftime('%H%M%S')}",
        is_simulated=payload.is_simulated,
        paid_at=now,
    )
    db.add(payment)

    new_paid_total = already_paid + pay_amount
    if new_paid_total >= order.total_amount:
        order.payment_status = "paid"
        if order.invoice:
            order.invoice.status = "paid"
        if order.status == "confirmed":
            order.status = "completed"
    else:
        order.payment_status = "partial"
        if order.invoice:
            order.invoice.status = "pending"

    if order.customer and order.customer.outstanding_balance > Decimal("0.00"):
        order.customer.outstanding_balance = max(
            Decimal("0.00"), order.customer.outstanding_balance - pay_amount
        )

    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="payment.recorded",
            entity_type="payment",
            entity_id=order.id,
            details_json={"amount": float(pay_amount), "method": payload.method},
        )
    )
    db.commit()
    db.refresh(payment)
    return {
        "id": payment.id,
        "order_id": payment.order_id,
        "invoice_id": payment.invoice_id,
        "customer_id": payment.customer_id,
        "amount": float(payment.amount),
        "method": payment.method,
        "status": payment.status,
        "reference_code": payment.reference_code,
        "is_simulated": payment.is_simulated,
        "paid_at": payment.paid_at,
        "created_at": payment.created_at,
    }


def _serialize_invoice(inv: Invoice) -> dict:
    return {
        "id": inv.id,
        "invoice_number": inv.invoice_number,
        "order_id": inv.order_id,
        "customer_id": inv.customer_id,
        "subtotal": float(inv.subtotal),
        "discount_amount": float(inv.discount_amount),
        "tax_amount": float(inv.tax_amount),
        "total_amount": float(inv.total_amount),
        "status": inv.status,
        "pdf_path": inv.pdf_path,
        "pdf_url": f"/api/v1/invoices/{inv.id}/pdf",
        "issued_at": inv.issued_at,
    }


def generate_invoice_with_pdf(db: Session, store_id: str, order_id: str) -> dict:
    inv = generate_or_get_invoice(db, store_id, order_id)
    order = db.scalar(
        select(Order)
        .options(joinedload(Order.items))
        .where(Order.id == inv.order_id, Order.store_id == store_id)
    )
    store = db.scalar(select(Store).where(Store.id == store_id))
    customer = (
        db.scalar(
            select(Customer).where(
                Customer.id == inv.customer_id, Customer.store_id == store_id
            )
        )
        if inv.customer_id
        else None
    )
    if not order or not store:
        raise HTTPException(status_code=404, detail="Order or store missing")

    pdf_path = pdf_service.generate_invoice_pdf(store, order, inv, customer)
    inv.pdf_path = str(pdf_path)
    db.commit()
    db.refresh(inv)
    return _serialize_invoice(inv)


def get_invoice(
    db: Session,
    store_id: str,
    invoice_id: str | None = None,
    invoice_number: str | None = None,
    order_id: str | None = None,
) -> dict:
    if not invoice_id and not invoice_number and not order_id:
        raise HTTPException(
            status_code=400,
            detail="One of invoice_id, invoice_number, or order_id is required",
        )
    stmt = select(Invoice).where(Invoice.store_id == store_id)
    if invoice_id:
        stmt = stmt.where(Invoice.id == invoice_id)
    elif invoice_number:
        stmt = stmt.where(Invoice.invoice_number == invoice_number)
    else:
        stmt = stmt.where(Invoice.order_id == order_id)

    inv = db.scalar(stmt)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return _serialize_invoice(inv)


def get_payment_history(
    db: Session,
    store_id: str,
    customer_id: str | None = None,
    order_id: str | None = None,
    limit: int = 50,
) -> list[dict]:
    stmt = (
        select(Payment)
        .where(Payment.store_id == store_id)
        .order_by(Payment.created_at.desc())
        .limit(limit)
    )
    if customer_id:
        stmt = stmt.where(Payment.customer_id == customer_id)
    if order_id:
        stmt = stmt.where(Payment.order_id == order_id)
    rows = db.scalars(stmt).all()
    return [
        {
            "id": p.id,
            "order_id": p.order_id,
            "invoice_id": p.invoice_id,
            "customer_id": p.customer_id,
            "amount": float(p.amount),
            "method": p.method,
            "status": p.status,
            "reference_code": p.reference_code,
            "is_simulated": p.is_simulated,
            "paid_at": p.paid_at,
            "created_at": p.created_at,
        }
        for p in rows
    ]


def get_outstanding_bills(
    db: Session, store_id: str, customer_id: str | None = None
) -> dict:
    orders = list_orders(db, store_id, limit=200)
    pending = [
        o
        for o in orders
        if o["payment_status"] in {"unpaid", "pending", "partial"}
        and (not customer_id or o["customer_id"] == customer_id)
    ]
    total_outstanding = round(sum(float(o["total_amount"]) for o in pending), 2)
    return {
        "bills": pending,
        "count": len(pending),
        "total_outstanding": total_outstanding,
    }
