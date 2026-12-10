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

from app.models import Base, Category, Product, Store
from app.seed import seed_database

BACKEND_DIR = Path(__file__).resolve().parents[2]

EXPECTED_BILLING_TOOLS = {
    "calculate_bill",
    "create_order",
    "get_order",
    "update_order_status",
    "generate_invoice",
    "get_invoice",
    "record_payment",
    "get_payment_history",
    "get_outstanding_bills",
}


def _parse_tool_result(result: Any) -> dict[str, Any]:
    assert not result.isError, f"MCP tool raised protocol error: {result.content}"
    if getattr(result, "structuredContent", None):
        return result.structuredContent
    assert result.content, "Empty tool content"
    return json.loads(result.content[0].text)


def _setup_isolated_db(db_path: Path) -> str:
    url = f"sqlite:///{db_path}"
    eng = create_engine(url, connect_args={"check_same_thread": False}, future=True)

    @event.listens_for(eng, "connect")
    def _pragmas(conn, _rec):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON;")
        cur.execute("PRAGMA journal_mode=WAL;")
        cur.close()

    Base.metadata.create_all(bind=eng)
    Session = sessionmaker(bind=eng, autoflush=False, autocommit=False)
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
        other_cat = Category(store_id="store-other-02", name="Beverages")
        db.add(other_cat)
        db.flush()
        db.add(
            Product(
                id="other-prod-1",
                store_id="store-other-02",
                category_id=other_cat.id,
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
        )
        db.commit()
    eng.dispose()
    return url


def _server_params(db_url: str, trusted_store_id: str) -> StdioServerParameters:
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    env["KIRANAOS_TRUSTED_STORE_ID"] = trusted_store_id
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_servers.billing_server"],
        cwd=str(BACKEND_DIR),
        env=env,
    )


def test_billing_mcp_protocol_full_flow(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_bill.db")

    async def _run():
        params = _server_params(db_url, "store-sharma-01")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                init_res = await session.initialize()
                assert init_res.serverInfo.name == "KiranaOS-Billing"

                tools_res = await session.list_tools()
                assert {t.name for t in tools_res.tools} == EXPECTED_BILLING_TOOLS
                for t in tools_res.tools:
                    assert isinstance(t.inputSchema, dict)
                    assert t.description

                # 1. calculate_bill: 2x Maggi (28 + 3.36 GST) + 1x Milk (54) = 85.36
                calc = _parse_tool_result(
                    await session.call_tool(
                        "calculate_bill",
                        {
                            "items": [
                                {"product_id": "prod-1", "quantity": 2},
                                {"product_id": "prod-2", "quantity": 1},
                            ]
                        },
                    )
                )
                assert calc["ok"] is True
                assert calc["data"]["total_amount"] == 85.36
                assert calc["data"]["all_in_stock"] is True

                # 2. create_order as draft (confirm_immediately=False) -> stock NOT deducted
                draft = _parse_tool_result(
                    await session.call_tool(
                        "create_order",
                        {
                            "customer_id": "cust-1",
                            "items": [{"product_id": "prod-1", "quantity": 2}],
                            "payment_method": "credit",
                            "confirm_immediately": False,
                            "idempotency_key": "mcp-draft-001",
                        },
                    )
                )
                assert draft["ok"] is True
                draft_id = draft["data"]["id"]
                draft_num = draft["data"]["order_number"]
                assert draft["data"]["status"] == "draft"

                # Idempotent retry returns same draft
                draft_retry = _parse_tool_result(
                    await session.call_tool(
                        "create_order",
                        {
                            "customer_id": "cust-1",
                            "items": [{"product_id": "prod-1", "quantity": 2}],
                            "payment_method": "credit",
                            "confirm_immediately": False,
                            "idempotency_key": "mcp-draft-001",
                        },
                    )
                )
                assert draft_retry["data"]["id"] == draft_id

                # 3. get_order by order_number
                fetched = _parse_tool_result(
                    await session.call_tool("get_order", {"order_number": draft_num})
                )
                assert fetched["ok"] is True
                assert fetched["data"]["id"] == draft_id

                # 4. update_order_status: draft -> confirmed deducts stock
                conf = _parse_tool_result(
                    await session.call_tool(
                        "update_order_status",
                        {"order_id": draft_id, "new_status": "confirmed"},
                    )
                )
                assert conf["ok"] is True
                assert conf["data"]["status"] == "confirmed"

                # 5. generate_invoice + get_invoice
                inv = _parse_tool_result(
                    await session.call_tool("generate_invoice", {"order_id": draft_id})
                )
                assert inv["ok"] is True
                inv_id = inv["data"]["id"]
                inv_num = inv["data"]["invoice_number"]
                assert Path(inv["data"]["pdf_path"]).exists()

                inv_get = _parse_tool_result(
                    await session.call_tool("get_invoice", {"invoice_number": inv_num})
                )
                assert inv_get["ok"] is True
                assert inv_get["data"]["id"] == inv_id

                # 6. record_payment (overpayment rejected, valid payment succeeds)
                overpay = _parse_tool_result(
                    await session.call_tool(
                        "record_payment",
                        {"order_id": draft_id, "amount": 500.0, "method": "upi"},
                    )
                )
                assert overpay["ok"] is False

                paid = _parse_tool_result(
                    await session.call_tool(
                        "record_payment",
                        {"order_id": draft_id, "amount": 31.36, "method": "upi"},
                    )
                )
                assert paid["ok"] is True
                assert paid["data"]["is_simulated"] is True

                # 7. get_payment_history & get_outstanding_bills
                hist = _parse_tool_result(
                    await session.call_tool(
                        "get_payment_history", {"order_id": draft_id, "limit": 10}
                    )
                )
                assert hist["ok"] is True
                assert hist["data"]["count"] == 1

                out = _parse_tool_result(
                    await session.call_tool("get_outstanding_bills", {"customer_id": "cust-1"})
                )
                assert out["ok"] is True
                assert out["data"]["count"] >= 1

                # 8. Invalid status transition (completed -> draft) blocked; cancel restores stock
                bad_trans = _parse_tool_result(
                    await session.call_tool(
                        "update_order_status",
                        {"order_id": draft_id, "new_status": "draft"},
                    )
                )
                assert bad_trans["ok"] is False

                cancelled = _parse_tool_result(
                    await session.call_tool(
                        "update_order_status",
                        {"order_id": draft_id, "new_status": "cancelled"},
                    )
                )
                assert cancelled["ok"] is True
                assert cancelled["data"]["status"] == "cancelled"

                reopen = _parse_tool_result(
                    await session.call_tool(
                        "update_order_status",
                        {"order_id": draft_id, "new_status": "confirmed"},
                    )
                )
                assert reopen["ok"] is False

    anyio.run(_run)

    # Verify stock was restored to original 48.000 after cancellation
    eng = create_engine(db_url)
    Session = sessionmaker(bind=eng)
    with Session() as db:
        prod1 = db.scalar(select(Product).where(Product.id == "prod-1"))
        assert prod1 is not None and prod1.stock_quantity == Decimal("48.000")
    eng.dispose()


def test_billing_mcp_tenant_isolation(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_bill_tenant.db")

    async def _run():
        params = _server_params(db_url, "store-other-02")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                # Store 2 has no outstanding bills from Store 1
                out = _parse_tool_result(await session.call_tool("get_outstanding_bills", {}))
                assert out["ok"] is True
                assert out["data"]["count"] == 0

                # Store 2 cannot calculate or create order using Store 1's prod-1
                calc = _parse_tool_result(
                    await session.call_tool(
                        "calculate_bill",
                        {"items": [{"product_id": "prod-1", "quantity": 1}]},
                    )
                )
                assert calc["ok"] is False
                assert calc["code"] == "not_found"

    anyio.run(_run)
