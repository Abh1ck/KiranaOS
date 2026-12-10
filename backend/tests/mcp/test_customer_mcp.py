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
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker

from app.models import AuditLog, Base, Customer, Order, OrderItem, Store
from app.seed import seed_database

BACKEND_DIR = Path(__file__).resolve().parents[2]

EXPECTED_CUSTOMER_TOOLS = {
    "search_customer",
    "create_customer",
    "update_customer",
    "get_customer_profile",
    "get_customer_history",
    "get_customer_preferences",
    "save_customer_preference",
    "get_customer_favourite_products",
    "get_outstanding_balance",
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
        db.add(
            Customer(
                id="other-cust-1",
                store_id="store-other-02",
                name="Other Store Customer",
                phone="+91 90000 11111",
                preferred_language="en",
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
        args=["-m", "app.mcp_servers.customer_server"],
        cwd=str(BACKEND_DIR),
        env=env,
    )


def test_customer_mcp_protocol_full_flow(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_cust.db")

    async def _run():
        params = _server_params(db_url, "store-sharma-01")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                init_res = await session.initialize()
                assert init_res.serverInfo.name == "KiranaOS-Customer"

                tools_res = await session.list_tools()
                assert {t.name for t in tools_res.tools} == EXPECTED_CUSTOMER_TOOLS
                for t in tools_res.tools:
                    assert isinstance(t.inputSchema, dict)
                    assert t.description

                # 1. search_customer
                s_res = _parse_tool_result(
                    await session.call_tool("search_customer", {"query": "Rahul"})
                )
                assert s_res["ok"] is True
                assert s_res["data"]["count"] == 1
                assert s_res["data"]["customers"][0]["id"] == "cust-1"
                ambiguous = _parse_tool_result(
                    await session.call_tool("search_customer", {"query": "a"})
                )
                assert ambiguous["data"]["ambiguous"] is True

                # 2. get_customer_profile, history, preferences, favourites, outstanding_balance
                prof = _parse_tool_result(
                    await session.call_tool("get_customer_profile", {"customer_id": "cust-1"})
                )
                assert prof["ok"] is True
                assert prof["data"]["name"] == "Rahul Verma"

                hist = _parse_tool_result(
                    await session.call_tool(
                        "get_customer_history", {"customer_id": "cust-1", "limit": 5}
                    )
                )
                assert hist["ok"] is True
                assert len(hist["data"]["orders"]) >= 1
                assert len(hist["data"]["orders"][0]["items"]) >= 1

                prefs = _parse_tool_result(
                    await session.call_tool("get_customer_preferences", {"customer_id": "cust-1"})
                )
                assert prefs["ok"] is True
                assert len(prefs["data"]["preferences"]) >= 1
                assert any(
                    memory["source"] == "PAY-HISTORY"
                    and memory["content"] == "Usually settles monthly khata balance via UPI."
                    for memory in prefs["data"]["memories"]
                )

                favs = _parse_tool_result(
                    await session.call_tool(
                        "get_customer_favourite_products", {"customer_id": "cust-1", "limit": 3}
                    )
                )
                assert favs["ok"] is True
                assert len(favs["data"]["favourite_products"]) >= 1

                bal = _parse_tool_result(
                    await session.call_tool("get_outstanding_balance", {"customer_id": "cust-1"})
                )
                assert bal["ok"] is True
                assert bal["data"]["outstanding_balance"] == 450.0
                assert len(bal["data"]["pending_bills"]) == 1

                # 3. save_customer_preference & verify persistence
                saved_pref = _parse_tool_result(
                    await session.call_tool(
                        "save_customer_preference",
                        {
                            "customer_id": "cust-1",
                            "preference_key": "payment_mode",
                            "preference_value": "UPI",
                        },
                    )
                )
                assert saved_pref["ok"] is True

                prefs_after = _parse_tool_result(
                    await session.call_tool("get_customer_preferences", {"customer_id": "cust-1"})
                )
                assert any(
                    p["key"] == "payment_mode" and p["value"] == "UPI"
                    for p in prefs_after["data"]["preferences"]
                )

                # 4. create_customer + duplicate phone check + update_customer
                created = _parse_tool_result(
                    await session.call_tool(
                        "create_customer",
                        {
                            "name": "Kiran Shetty",
                            "phone": "+91 98440 12345",
                            "preferred_language": "kn",
                            "call_consent": True,
                        },
                    )
                )
                assert created["ok"] is True
                assert created["data"]["preferred_language"] == "kn"
                assert created["data"]["call_consent"] is True
                new_cid = created["data"]["id"]

                dup = _parse_tool_result(
                    await session.call_tool(
                        "create_customer",
                        {"name": "Dup", "phone": "+91 98440 12345"},
                    )
                )
                assert dup["ok"] is False
                assert dup["code"] == "conflict"

                upd = _parse_tool_result(
                    await session.call_tool(
                        "update_customer",
                        {"customer_id": new_cid, "email": "kiran@example.in"},
                    )
                )
                assert upd["ok"] is True
                assert upd["data"]["email"] == "kiran@example.in"

    anyio.run(_run)

    engine = create_engine(db_url)
    with engine.connect() as conn:
        update_audit = conn.execute(
            select(AuditLog.action, AuditLog.details_json).where(
                AuditLog.action == "customer.updated"
            )
        ).one()
        assert update_audit.action == "customer.updated"
        assert update_audit.details_json == {"updated_fields": ["email"]}
    engine.dispose()


def test_customer_mcp_rejects_invalid_inputs(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_cust_validation.db")

    async def _run():
        params = _server_params(db_url, "store-sharma-01")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                invalid_calls = [
                    ("search_customer", {"query": "   "}),
                    ("create_customer", {"name": "   ", "phone": "+91 90000 22222"}),
                    ("update_customer", {"customer_id": "cust-1", "name": "   "}),
                    (
                        "get_customer_history",
                        {"customer_id": "cust-1", "limit": 0},
                    ),
                    (
                        "save_customer_preference",
                        {
                            "customer_id": "cust-1",
                            "preference_key": "   ",
                            "preference_value": "value",
                        },
                    ),
                    (
                        "get_customer_favourite_products",
                        {"customer_id": "cust-1", "limit": 26},
                    ),
                ]
                for tool_name, arguments in invalid_calls:
                    result = _parse_tool_result(
                        await session.call_tool(tool_name, arguments)
                    )
                    assert result["ok"] is False
                    assert result["code"] == "validation_error"

    anyio.run(_run)


def test_customer_mcp_favourite_order_count_uses_distinct_orders(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_cust_favourites.db")
    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        order = db.scalar(select(Order).where(Order.customer_id == "cust-1").limit(1))
        original_item = db.scalar(select(OrderItem).where(OrderItem.order_id == order.id).limit(1))
        db.add(
            OrderItem(
                store_id=order.store_id,
                order_id=order.id,
                product_id=original_item.product_id,
                product_name_snapshot=original_item.product_name_snapshot,
                quantity=Decimal("1.000"),
                unit_price=original_item.unit_price,
                cost_price_snapshot=original_item.cost_price_snapshot,
                tax_rate=original_item.tax_rate,
                tax_amount=Decimal("0.00"),
                line_total=original_item.unit_price,
            )
        )
        db.commit()
        distinct_order_count, item_count = db.execute(
            select(
                func.count(func.distinct(OrderItem.order_id)),
                func.count(OrderItem.id),
            )
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                Order.customer_id == "cust-1",
                OrderItem.product_id == original_item.product_id,
            )
        ).one()
        product_id = original_item.product_id
    engine.dispose()
    assert distinct_order_count < item_count

    async def _run():
        params = _server_params(db_url, "store-sharma-01")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = _parse_tool_result(
                    await session.call_tool(
                        "get_customer_favourite_products",
                        {"customer_id": "cust-1", "limit": 25},
                    )
                )
                assert result["ok"] is True
                product = next(
                    item
                    for item in result["data"]["favourite_products"]
                    if item["product_id"] == product_id
                )
                assert product["order_count"] == distinct_order_count

    anyio.run(_run)


def test_customer_mcp_tenant_isolation(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_cust_tenant.db")

    async def _run():
        params = _server_params(db_url, "store-other-02")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                # Store 2 cannot search or read Store 1's Rahul Verma
                s_rahul = _parse_tool_result(
                    await session.call_tool("search_customer", {"query": "Rahul"})
                )
                assert s_rahul["ok"] is True
                assert s_rahul["data"]["count"] == 0

                prof = _parse_tool_result(
                    await session.call_tool("get_customer_profile", {"customer_id": "cust-1"})
                )
                assert prof["ok"] is False
                assert prof["code"] == "not_found"

                bal = _parse_tool_result(
                    await session.call_tool("get_outstanding_balance", {"customer_id": "cust-1"})
                )
                assert bal["ok"] is False
                assert bal["code"] == "not_found"

                for tool_name, arguments in (
                    ("get_customer_history", {"customer_id": "cust-1"}),
                    ("get_customer_preferences", {"customer_id": "cust-1"}),
                    ("get_customer_favourite_products", {"customer_id": "cust-1"}),
                ):
                    result = _parse_tool_result(
                        await session.call_tool(tool_name, arguments)
                    )
                    assert result["ok"] is False
                    assert result["code"] == "not_found"

                saved = _parse_tool_result(
                    await session.call_tool(
                        "save_customer_preference",
                        {
                            "customer_id": "cust-1",
                            "preference_key": "hidden",
                            "preference_value": "must not be saved",
                        },
                    )
                )
                assert saved["ok"] is False
                assert saved["code"] == "not_found"

                updated = _parse_tool_result(
                    await session.call_tool(
                        "update_customer",
                        {"customer_id": "cust-1", "name": "Cross-tenant update"},
                    )
                )
                assert updated["ok"] is False
                assert updated["code"] == "not_found"

                created = _parse_tool_result(
                    await session.call_tool(
                        "create_customer",
                        {"name": "Local Customer", "phone": "+91 98112 45012"},
                    )
                )
                assert created["ok"] is True

                # Store 2 sees its own customer
                own = _parse_tool_result(
                    await session.call_tool("get_customer_profile", {"customer_id": "other-cust-1"})
                )
                assert own["ok"] is True
                assert own["store_id"] == "store-other-02"

    anyio.run(_run)
