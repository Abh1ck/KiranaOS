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
import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from app.models import Base, Category, Product, Store
from app.seed import seed_database

BACKEND_DIR = Path(__file__).resolve().parents[2]

EXPECTED_INVENTORY_TOOLS = {
    "search_product",
    "get_product_details",
    "check_stock",
    "add_product",
    "update_product",
    "delete_product",
    "update_stock",
    "get_low_stock_products",
    "check_expiry_dates",
    "find_alternative_products",
    "get_inventory_summary",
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
        # Seed a second isolated tenant store to verify strict store_id isolation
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
        args=["-m", "app.mcp_servers.inventory_server"],
        cwd=str(BACKEND_DIR),
        env=env,
    )


def test_inventory_mcp_protocol_full_flow(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_inv.db")

    async def _run():
        params = _server_params(db_url, "store-sharma-01")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                init_res = await session.initialize()
                assert init_res.serverInfo.name == "KiranaOS-Inventory"

                tools_res = await session.list_tools()
                tool_names = {t.name for t in tools_res.tools}
                assert tool_names == EXPECTED_INVENTORY_TOOLS
                for t in tools_res.tools:
                    assert isinstance(t.inputSchema, dict)
                    assert t.description

                # 1. search_product (including UTF-8 Hindi alias)
                s_res = _parse_tool_result(
                    await session.call_tool("search_product", {"query": "दूध"})
                )
                assert s_res["ok"] is True
                assert s_res["data"]["total"] == 1
                assert s_res["data"]["products"][0]["id"] == "prod-2"

                # 2. get_product_details
                det = _parse_tool_result(
                    await session.call_tool("get_product_details", {"product_id": "prod-1"})
                )
                assert det["ok"] is True
                assert det["data"]["sku"] == "KIR-MAG-70"

                # 3. check_stock (sufficient and insufficient)
                ok_stk = _parse_tool_result(
                    await session.call_tool("check_stock", {"query": "maggi", "requested_qty": 2})
                )
                assert ok_stk["ok"] is True
                assert ok_stk["data"]["is_sufficient"] is True

                low_stk = _parse_tool_result(
                    await session.call_tool("check_stock", {"product_id": "prod-2", "requested_qty": 20})
                )
                assert low_stk["ok"] is True
                assert low_stk["data"]["is_sufficient"] is False

                # 4. get_low_stock_products & check_expiry_dates & find_alternative_products & summary
                low_list = _parse_tool_result(
                    await session.call_tool("get_low_stock_products", {"include_out_of_stock": True})
                )
                assert any(p["id"] == "prod-2" for p in low_list["data"]["products"])

                exp_list = _parse_tool_result(
                    await session.call_tool("check_expiry_dates", {"within_days": 14})
                )
                assert exp_list["data"]["count"] >= 2

                alt_res = _parse_tool_result(
                    await session.call_tool("find_alternative_products", {"product_id": "prod-2"})
                )
                assert alt_res["data"]["requires_merchant_approval"] is True
                assert len(alt_res["data"]["alternatives"]) >= 1

                sum_res = _parse_tool_result(await session.call_tool("get_inventory_summary", {}))
                assert sum_res["data"]["total_skus"] == 16
                assert sum_res["data"]["total_retail_value"] > 0

                # 5. add_product -> update_product -> update_stock -> negative stock rejection -> delete_product
                added = _parse_tool_result(
                    await session.call_tool(
                        "add_product",
                        {
                            "name": "MTR Rava Idli Mix 500g",
                            "sku": "KIR-MTR-500",
                            "category_name": "Instant Food",
                            "unit": "pack",
                            "purchase_price": 85.0,
                            "selling_price": 99.0,
                            "stock_quantity": 10.0,
                            "min_stock_level": 4.0,
                        },
                    )
                )
                assert added["ok"] is True
                new_id = added["data"]["id"]

                upd = _parse_tool_result(
                    await session.call_tool(
                        "update_product",
                        {"product_id": new_id, "selling_price": 105.0},
                    )
                )
                assert upd["ok"] is True
                assert upd["data"]["selling_price"] == 105.0

                stk_add = _parse_tool_result(
                    await session.call_tool(
                        "update_stock",
                        {
                            "product_id": new_id,
                            "quantity_delta": 5.0,
                            "movement_type": "purchase",
                            "note": "Supplier delivery",
                        },
                    )
                )
                assert stk_add["ok"] is True
                assert stk_add["data"]["stock_quantity"] == 15.0

                # Negative stock MUST be rejected
                neg_stk = _parse_tool_result(
                    await session.call_tool(
                        "update_stock",
                        {
                            "product_id": new_id,
                            "quantity_delta": -50.0,
                            "movement_type": "sale",
                            "note": "Oversell attempt",
                        },
                    )
                )
                assert neg_stk["ok"] is False
                assert neg_stk["code"] == "validation_error"

                # Invalid inputs MUST return structured error without crashing server
                bad_add = _parse_tool_result(
                    await session.call_tool(
                        "add_product",
                        {
                            "name": "Bad Item",
                            "sku": "BAD-1",
                            "unit": "pcs",
                            "purchase_price": -10.0,
                            "selling_price": 10.0,
                            "stock_quantity": 5.0,
                            "min_stock_level": 1.0,
                        },
                    )
                )
                assert bad_add["ok"] is False
                assert bad_add["code"] == "validation_error"

                zero_delta = _parse_tool_result(
                    await session.call_tool(
                        "update_stock",
                        {"product_id": new_id, "quantity_delta": 0.0, "movement_type": "adjustment"},
                    )
                )
                assert zero_delta["ok"] is False

                # Delete unreferenced product hard-deletes; referenced product soft-deletes
                del_new = _parse_tool_result(
                    await session.call_tool("delete_product", {"product_id": new_id})
                )
                assert del_new["ok"] is True
                assert del_new["data"]["soft_deleted"] is False

                del_ref = _parse_tool_result(
                    await session.call_tool("delete_product", {"product_id": "prod-1"})
                )
                assert del_ref["ok"] is True
                assert del_ref["data"]["soft_deleted"] is True

    anyio.run(_run)

    # Verify DB persistence outside MCP session
    eng = create_engine(db_url)
    Session = sessionmaker(bind=eng)
    with Session() as db:
        prod1 = db.scalar(select(Product).where(Product.id == "prod-1"))
        assert prod1 is not None and prod1.is_active is False
        deleted_mtr = db.scalar(select(Product).where(Product.sku == "KIR-MTR-500"))
        assert deleted_mtr is None
    eng.dispose()


def test_inventory_mcp_tenant_isolation(tmp_path: Path):
    db_url = _setup_isolated_db(tmp_path / "mcp_tenant.db")

    async def _run():
        params = _server_params(db_url, "store-other-02")
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()

                # Store 2 sees only its own product, never Store 1's Maggi
                s_maggi = _parse_tool_result(
                    await session.call_tool("search_product", {"query": "Maggi"})
                )
                assert s_maggi["ok"] is True
                assert s_maggi["data"]["total"] == 0

                # Store 2 cannot read or mutate Store 1's prod-1
                det = _parse_tool_result(
                    await session.call_tool("get_product_details", {"product_id": "prod-1"})
                )
                assert det["ok"] is False
                assert det["code"] == "not_found"

                mut = _parse_tool_result(
                    await session.call_tool(
                        "update_stock",
                        {"product_id": "prod-1", "quantity_delta": -1.0, "movement_type": "sale"},
                    )
                )
                assert mut["ok"] is False
                assert mut["code"] == "not_found"

                # Store 2 can see its own product
                own = _parse_tool_result(
                    await session.call_tool("get_product_details", {"product_id": "other-prod-1"})
                )
                assert own["ok"] is True
                assert own["store_id"] == "store-other-02"

    anyio.run(_run)

    # Verify Store 1 prod-1 stock was untouched
    eng = create_engine(db_url)
    Session = sessionmaker(bind=eng)
    with Session() as db:
        prod1 = db.scalar(select(Product).where(Product.id == "prod-1"))
        assert prod1 is not None and prod1.stock_quantity == Decimal("48.000")
    eng.dispose()
