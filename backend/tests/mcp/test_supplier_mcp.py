from __future__ import annotations

from decimal import Decimal
import json
import os
from pathlib import Path
import sys
from typing import Any

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from app.models import (
    Base,
    Category,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Store,
    Supplier,
    SupplierProduct,
)
from app.seed import seed_database

BACKEND_DIR = Path(__file__).resolve().parents[2]

EXPECTED_SUPPLIER_TOOLS = {
    "get_suppliers",
    "add_supplier",
    "update_supplier",
    "get_supplier_products",
    "get_reorder_suggestions",
    "create_purchase_order",
    "get_purchase_orders",
    "draft_reorder_message",
    "update_purchase_order_status",
}


def _parse_tool_result(result: Any) -> dict[str, Any]:
    assert not result.isError, f"MCP tool raised protocol error: {result.content}"
    if getattr(result, "structuredContent", None):
        return result.structuredContent
    assert result.content, "Empty tool content"
    return json.loads(result.content[0].text)


def _setup_isolated_db(db_path: Path) -> str:
    url = f"sqlite:///{db_path}"
    engine = create_engine(url, connect_args={"check_same_thread": False}, future=True)

    @event.listens_for(engine, "connect")
    def _pragmas(conn, _record):
        cursor = conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with Session() as db:
        seed_database(db)
        other_store = Store(
            id="store-other-02",
            name="Other Neighbourhood Mart",
            owner_name="Suresh",
            phone="+91 90000 00002",
            currency="INR",
            preferred_language="en",
            settings_json={},
        )
        db.add(other_store)
        db.flush()
        other_supplier = Supplier(
            id="other-sup-1",
            store_id=other_store.id,
            name="Other Store Supplier",
            phone="+91 90000 22222",
            lead_time_days=3,
        )
        other_category = Category(
            store_id=other_store.id,
            name="Other Store Category",
        )
        db.add_all([other_supplier, other_category])
        db.flush()
        other_product = Product(
            id="other-prod-1",
            store_id=other_store.id,
            category_id=other_category.id,
            sku="OTH-TEA-1",
            name="Other Store Tea",
            aliases=["chai"],
            unit="pack",
            purchase_price=Decimal("50.00"),
            selling_price=Decimal("60.00"),
            tax_rate=Decimal("5.00"),
            stock_quantity=Decimal("10.000"),
            min_stock_level=Decimal("3.000"),
            is_active=True,
        )
        db.add(other_product)
        db.flush()
        db.add(
            SupplierProduct(
                store_id=other_store.id,
                supplier_id=other_supplier.id,
                product_id=other_product.id,
                unit_cost=Decimal("48.00"),
            )
        )
        db.commit()
    engine.dispose()
    return url


def _server_params(db_url: str, trusted_store_id: str) -> StdioServerParameters:
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    env["KIRANAOS_TRUSTED_STORE_ID"] = trusted_store_id
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_servers.supplier_server"],
        cwd=str(BACKEND_DIR),
        env=env,
    )


def test_supplier_mcp_protocol_full_flow(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_supplier.db")
    state: dict[str, str] = {}

    async def _run():
        params = _server_params(db_url, "store-sharma-01")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                initialized = await session.initialize()
                assert initialized.serverInfo.name == "KiranaOS-Supplier"
                tools = await session.list_tools()
                assert {tool.name for tool in tools.tools} == EXPECTED_SUPPLIER_TOOLS
                for tool in tools.tools:
                    assert isinstance(tool.inputSchema, dict)
                    assert tool.description

                suppliers = _parse_tool_result(
                    await session.call_tool("get_suppliers", {"query": "Kaveri"})
                )
                assert suppliers["ok"] is True
                assert suppliers["data"]["count"] == 1
                assert suppliers["data"]["suppliers"][0]["id"] == "sup-1"

                added = _parse_tool_result(
                    await session.call_tool(
                        "add_supplier",
                        {
                            "name": "Local Test Supplies",
                            "phone": "+91 98450 12345",
                            "contact_person": "Ravi",
                            "email": "ravi@example.in",
                            "lead_time_days": 5,
                        },
                    )
                )
                assert added["ok"] is True
                state["supplier_id"] = added["data"]["id"]

                updated = _parse_tool_result(
                    await session.call_tool(
                        "update_supplier",
                        {
                            "supplier_id": state["supplier_id"],
                            "contact_person": "Ravi Kumar",
                            "lead_time_days": 7,
                        },
                    )
                )
                assert updated["ok"] is True
                assert updated["data"]["contact_person"] == "Ravi Kumar"
                assert updated["data"]["lead_time_days"] == 7

                products = _parse_tool_result(
                    await session.call_tool("get_supplier_products", {"supplier_id": "sup-1"})
                )
                assert products["ok"] is True
                assert products["data"]["products"]
                assert any(
                    product["product_id"] == "prod-2"
                    and product["unit_cost"] == 50.0
                    for product in products["data"]["products"]
                )

                reorder = _parse_tool_result(
                    await session.call_tool(
                        "get_reorder_suggestions", {"product_id": "prod-2"}
                    )
                )
                assert reorder["ok"] is True
                assert reorder["data"]["count"] == 1
                suggestion = reorder["data"]["suggestions"][0]
                assert suggestion["product_id"] == "prod-2"
                assert suggestion["suggested_qty"] > 0

                draft_message = _parse_tool_result(
                    await session.call_tool(
                        "draft_reorder_message",
                        {
                            "supplier_id": "sup-1",
                            "items": [{"product_id": "prod-2", "quantity": 5}],
                        },
                    )
                )
                assert draft_message["ok"] is True
                assert "Amul Taaza Toned Milk 1L" in draft_message["data"]["message"]
                assert draft_message["data"]["requires_approval"] is True

                created_po = _parse_tool_result(
                    await session.call_tool(
                        "create_purchase_order",
                        {
                            "supplier_id": "sup-1",
                            "items": [{"product_id": "prod-2", "quantity": 10}],
                        },
                    )
                )
                assert created_po["ok"] is True
                assert created_po["data"]["status"] == "draft"
                assert created_po["data"]["total_amount"] == 500.0
                assert "Sharma General Store" in created_po["data"]["draft_message"]
                state["purchase_order_id"] = created_po["data"]["id"]

                listed = _parse_tool_result(
                    await session.call_tool(
                        "get_purchase_orders",
                        {"supplier_id": "sup-1", "status": "draft"},
                    )
                )
                assert listed["ok"] is True
                assert any(
                    order["id"] == state["purchase_order_id"]
                    for order in listed["data"]["purchase_orders"]
                )

                for status in ("approved", "sent", "received"):
                    result = _parse_tool_result(
                        await session.call_tool(
                            "update_purchase_order_status",
                            {
                                "purchase_order_id": state["purchase_order_id"],
                                "status": status,
                            },
                        )
                    )
                    assert result["ok"] is True
                    assert result["data"]["status"] == status

                duplicate_receive = _parse_tool_result(
                    await session.call_tool(
                        "update_purchase_order_status",
                        {
                            "purchase_order_id": state["purchase_order_id"],
                            "status": "received",
                        },
                    )
                )
                assert duplicate_receive["ok"] is True

                invalid_transition = _parse_tool_result(
                    await session.call_tool(
                        "update_purchase_order_status",
                        {
                            "purchase_order_id": state["purchase_order_id"],
                            "status": "sent",
                        },
                    )
                )
                assert invalid_transition["ok"] is False
                assert invalid_transition["code"] == "conflict"

    anyio.run(_run)

    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        supplier = db.get(Supplier, state["supplier_id"])
        purchase_order = db.get(PurchaseOrder, state["purchase_order_id"])
        product = db.get(Product, "prod-2")
        assert supplier is not None
        assert supplier.contact_person == "Ravi Kumar"
        assert purchase_order is not None and purchase_order.status == "received"
        assert product is not None and product.stock_quantity == Decimal("16.000")
        assert (
            db.scalar(
                select(PurchaseOrderItem.id).where(
                    PurchaseOrderItem.purchase_order_id == purchase_order.id
                )
            )
            is not None
        )
    engine.dispose()


def test_supplier_mcp_rejects_invalid_inputs(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_supplier_invalid.db")

    async def _run():
        params = _server_params(db_url, "store-sharma-01")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                invalid_calls = (
                    (
                        "add_supplier",
                        {"name": "Bad Phone", "phone": "not-a-phone"},
                    ),
                    (
                        "add_supplier",
                        {
                            "name": "Bad Email",
                            "phone": "+91 98450 12345",
                            "email": "not-an-email",
                        },
                    ),
                    (
                        "add_supplier",
                        {
                            "name": "Negative Lead Time",
                            "phone": "+91 98450 12345",
                            "lead_time_days": -1,
                        },
                    ),
                    ("update_supplier", {"supplier_id": "sup-1"}),
                    (
                        "update_supplier",
                        {"supplier_id": "sup-1", "name": "   "},
                    ),
                    ("get_supplier_products", {"supplier_id": " "}),
                    ("get_reorder_suggestions", {"product_id": " "}),
                    (
                        "create_purchase_order",
                        {"supplier_id": "sup-1", "items": []},
                    ),
                    (
                        "create_purchase_order",
                        {
                            "supplier_id": "sup-1",
                            "items": [{"product_id": "prod-1", "quantity": 0}],
                        },
                    ),
                    (
                        "get_purchase_orders",
                        {"supplier_id": " "},
                    ),
                    (
                        "draft_reorder_message",
                        {"supplier_id": "sup-1", "items": []},
                    ),
                    (
                        "update_purchase_order_status",
                        {"purchase_order_id": " ", "status": "draft"},
                    ),
                )
                for tool_name, arguments in invalid_calls:
                    response = await session.call_tool(tool_name, arguments)
                    if response.isError:
                        error_text = " ".join(
                            content.text
                            for content in response.content
                            if hasattr(content, "text")
                        )
                        assert "validation error" in error_text.lower()
                    else:
                        result = _parse_tool_result(response)
                        assert result["ok"] is False
                        assert result["code"] == "validation_error"

                missing = _parse_tool_result(
                    await session.call_tool(
                        "get_supplier_products", {"supplier_id": "missing-supplier"}
                    )
                )
                assert missing["ok"] is False
                assert missing["code"] == "not_found"

    anyio.run(_run)


def test_supplier_mcp_tenant_isolation(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_supplier_tenant.db")
    engine = create_engine(db_url)
    with engine.connect() as conn:
        foreign_po_id = conn.execute(
            select(PurchaseOrder.id)
            .where(PurchaseOrder.store_id == "store-sharma-01")
            .limit(1)
        ).scalar_one()
    engine.dispose()

    async def _run():
        params = _server_params(db_url, "store-other-02")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                suppliers = _parse_tool_result(
                    await session.call_tool("get_suppliers", {"query": "Kaveri"})
                )
                assert suppliers["ok"] is True
                assert suppliers["data"]["count"] == 0

                own_products = _parse_tool_result(
                    await session.call_tool(
                        "get_supplier_products", {"supplier_id": "other-sup-1"}
                    )
                )
                assert own_products["ok"] is True
                assert own_products["data"]["products"][0]["product_id"] == "other-prod-1"

                for tool_name, arguments in (
                    ("get_supplier_products", {"supplier_id": "sup-1"}),
                    (
                        "update_supplier",
                        {"supplier_id": "sup-1", "name": "Cross-tenant"},
                    ),
                    (
                        "create_purchase_order",
                        {
                            "supplier_id": "sup-1",
                            "items": [{"product_id": "prod-2", "quantity": 1}],
                        },
                    ),
                    (
                        "get_reorder_suggestions",
                        {"product_id": "prod-2"},
                    ),
                    (
                        "update_purchase_order_status",
                        {"purchase_order_id": foreign_po_id, "status": "cancelled"},
                    ),
                ):
                    result = _parse_tool_result(
                        await session.call_tool(tool_name, arguments)
                    )
                    assert result["ok"] is False
                    assert result["code"] == "not_found"

                own_orders = _parse_tool_result(
                    await session.call_tool("get_purchase_orders", {})
                )
                assert own_orders["ok"] is True
                assert own_orders["data"]["count"] == 0

    anyio.run(_run)
