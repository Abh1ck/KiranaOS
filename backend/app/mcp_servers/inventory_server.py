from __future__ import annotations

from datetime import date
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP
from sqlalchemy import select

from app.mcp_servers.common import (
    configure_mcp_stdio_and_logging,
    db_session,
    error_payload,
    ok_payload,
    resolve_trusted_store_id,
)
from app.models import Category
from app.schemas.domain import ProductCreate, ProductUpdate, StockAdjustRequest
from app.services import inventory_service

logger = configure_mcp_stdio_and_logging("inventory")

mcp = FastMCP(
    "KiranaOS-Inventory",
    instructions="Validated inventory and stock management tools for a single trusted store.",
)


@mcp.tool()
def search_product(
    query: str,
    category: str | None = None,
    limit: int = 20,
) -> dict[str, Any]:
    """Search active store products by name, SKU, or multilingual alias."""
    try:
        if limit < 1 or limit > 100:
            raise ValueError("limit must be between 1 and 100")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            items = inventory_service.list_products(
                db, store_id=store_id, query=query, category=category or ""
            )
            return ok_payload({"products": items[:limit], "total": len(items)})
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_product_details(product_id: str) -> dict[str, Any]:
    """Get full product details, pricing, stock, expiry, and supplier for a product ID."""
    try:
        if not product_id.strip():
            raise ValueError("product_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            item = inventory_service.get_product_details(db, store_id, product_id.strip())
            return ok_payload(item)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def check_stock(
    product_id: str | None = None,
    query: str | None = None,
    requested_qty: float | None = None,
) -> dict[str, Any]:
    """Check current stock availability and low-stock status by product_id or search query."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            res = inventory_service.check_stock(
                db,
                store_id=store_id,
                product_id=product_id.strip() if product_id else None,
                query=query,
                requested_qty=requested_qty,
            )
            return ok_payload(res)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def add_product(
    name: str,
    sku: str,
    unit: str,
    purchase_price: float,
    selling_price: float,
    stock_quantity: float,
    min_stock_level: float,
    category_id: str | None = None,
    category_name: str | None = None,
    expiry_date: date | None = None,
    aliases: list[str] | None = None,
    tax_rate: float = 0.0,
    preferred_supplier_id: str | None = None,
) -> dict[str, Any]:
    """Add a new product to the store catalogue and log initial opening stock."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            resolved_cat = category_name or "Staples"
            if category_id:
                cat = db.scalar(
                    select(Category).where(
                        Category.id == category_id.strip(), Category.store_id == store_id
                    )
                )
                if not cat:
                    raise ValueError("category_id not found in store")
                resolved_cat = cat.name

            payload = ProductCreate(
                name=name,
                sku=sku,
                category_name=resolved_cat,
                unit=unit,
                purchase_price=purchase_price,
                selling_price=selling_price,
                tax_rate=tax_rate,
                stock_quantity=stock_quantity,
                min_stock_level=min_stock_level,
                expiry_date=expiry_date,
                preferred_supplier_id=preferred_supplier_id,
                aliases=aliases or [],
            )
            created = inventory_service.create_product(db, store_id, payload)
            return ok_payload(created)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def update_product(
    product_id: str,
    name: str | None = None,
    sku: str | None = None,
    category_name: str | None = None,
    unit: str | None = None,
    purchase_price: float | None = None,
    selling_price: float | None = None,
    tax_rate: float | None = None,
    min_stock_level: float | None = None,
    expiry_date: date | None = None,
    aliases: list[str] | None = None,
    preferred_supplier_id: str | None = None,
) -> dict[str, Any]:
    """Update metadata, pricing, or minimum threshold for an existing product."""
    try:
        store_id = resolve_trusted_store_id()
        payload = ProductUpdate(
            name=name,
            sku=sku,
            category_name=category_name,
            unit=unit,
            purchase_price=purchase_price,
            selling_price=selling_price,
            tax_rate=tax_rate,
            min_stock_level=min_stock_level,
            expiry_date=expiry_date,
            aliases=aliases,
            preferred_supplier_id=preferred_supplier_id,
        )
        with db_session() as db:
            updated = inventory_service.update_product(db, store_id, product_id.strip(), payload)
            return ok_payload(updated)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def delete_product(product_id: str) -> dict[str, Any]:
    """Delete an unreferenced product, or soft-deactivate it if referenced by orders."""
    try:
        if not product_id.strip():
            raise ValueError("product_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            res = inventory_service.delete_product(db, store_id, product_id.strip())
            return ok_payload(res)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def update_stock(
    product_id: str,
    quantity_delta: float,
    movement_type: Literal["sale", "purchase", "adjustment", "return", "damage"] = "adjustment",
    note: str = "Stock update via MCP",
    reference_id: str | None = None,
) -> dict[str, Any]:
    """Atomically adjust stock and record movement history. Prevents negative inventory."""
    try:
        if quantity_delta == 0:
            raise ValueError("quantity_delta must be non-zero")
        store_id = resolve_trusted_store_id()
        payload = StockAdjustRequest(
            quantity_delta=quantity_delta,
            movement_type=movement_type,
            note=note,
        )
        with db_session() as db:
            updated = inventory_service.adjust_product_stock(
                db, store_id, product_id.strip(), payload, reference_id=reference_id
            )
            return ok_payload(updated)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_low_stock_products(include_out_of_stock: bool = True) -> dict[str, Any]:
    """Return all active products at or below their minimum stock threshold."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            items = inventory_service.get_low_stock_products(
                db, store_id, include_out_of_stock=include_out_of_stock
            )
            return ok_payload({"products": items, "count": len(items)})
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def check_expiry_dates(within_days: int = 14) -> dict[str, Any]:
    """List active products already expired or expiring within N days."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            items = inventory_service.check_expiry_dates(db, store_id, within_days=within_days)
            return ok_payload({"within_days": within_days, "products": items, "count": len(items)})
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def find_alternative_products(product_id: str) -> dict[str, Any]:
    """Suggest in-stock alternatives in the same category. Never auto-substitutes."""
    try:
        if not product_id.strip():
            raise ValueError("product_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            res = inventory_service.find_alternative_products(db, store_id, product_id.strip())
            return ok_payload(res)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_inventory_summary() -> dict[str, Any]:
    """Get store inventory totals: SKUs, units, low-stock count, expiring count, and valuations."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            summary = inventory_service.get_inventory_summary(db, store_id)
            return ok_payload(summary)
    except Exception as exc:
        return error_payload(exc, logger)


if __name__ == "__main__":
    mcp.run(transport="stdio")
