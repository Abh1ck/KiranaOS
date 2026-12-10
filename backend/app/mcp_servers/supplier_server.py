from __future__ import annotations

import re
from typing import Any, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

from app.mcp_servers.common import (
    configure_mcp_stdio_and_logging,
    db_session,
    error_payload,
    ok_payload,
    resolve_trusted_store_id,
)
from app.schemas.domain import PurchaseOrderCreate, PurchaseOrderItemIn, SupplierCreate
from app.services import supplier_service

logger = configure_mcp_stdio_and_logging("supplier")

mcp = FastMCP(
    "KiranaOS-Supplier",
    instructions="Supplier and purchase-order tools for a single trusted store.",
)

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^\+?[\d ()-]+$")


class SupplierUpdateArgs(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    contact_person: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, min_length=6, max_length=20)
    email: str | None = Field(default=None, max_length=150)
    address: str | None = None
    lead_time_days: int | None = Field(default=None, ge=0)


class PurchaseOrderItemArg(BaseModel):
    product_id: str = Field(min_length=1, max_length=36)
    quantity: float = Field(gt=0, allow_inf_nan=False)


def _validate_phone(phone: str) -> str:
    normalized = phone.strip()
    if not PHONE_PATTERN.fullmatch(normalized) or sum(char.isdigit() for char in normalized) < 6:
        raise ValueError("phone must contain at least 6 digits and valid phone characters")
    return normalized


def _validate_email(email: str | None) -> str | None:
    if email is None:
        return None
    normalized = email.strip()
    if not normalized:
        return None
    if not EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("email must be a valid email address")
    return normalized


def _purchase_order_items(items: list[PurchaseOrderItemArg]) -> list[PurchaseOrderItemIn]:
    if not items:
        raise ValueError("items must contain at least one product")
    normalized = []
    for item in items:
        product_id = item.product_id.strip()
        if not product_id:
            raise ValueError("product_id is required for every item")
        normalized.append(
            PurchaseOrderItemIn(product_id=product_id, quantity=item.quantity)
        )
    return normalized


@mcp.tool()
def get_suppliers(query: str | None = None) -> dict[str, Any]:
    """List suppliers in this store, optionally matching name or contact details."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            suppliers = supplier_service.list_suppliers(
                db, store_id, query=query.strip() if query and query.strip() else None
            )
            return ok_payload({"suppliers": suppliers, "count": len(suppliers)})
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def add_supplier(
    name: str,
    phone: str,
    contact_person: str | None = None,
    email: str | None = None,
    lead_time_days: int = 2,
    address: str | None = None,
) -> dict[str, Any]:
    """Create a supplier after validating required contact details."""
    try:
        payload = SupplierCreate(
            name=name.strip(),
            phone=_validate_phone(phone),
            contact_person=contact_person.strip() if contact_person else None,
            email=_validate_email(email),
            lead_time_days=lead_time_days,
            address=address.strip() if address else None,
        )
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            supplier = supplier_service.create_supplier(db, store_id, payload)
            return ok_payload(supplier)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def update_supplier(
    supplier_id: str,
    name: str | None = None,
    phone: str | None = None,
    contact_person: str | None = None,
    email: str | None = None,
    lead_time_days: int | None = None,
    address: str | None = None,
) -> dict[str, Any]:
    """Update supplier contact details or lead time."""
    try:
        if not supplier_id.strip():
            raise ValueError("supplier_id is required")
        values = {
            "name": name.strip() if name is not None else None,
            "phone": _validate_phone(phone) if phone is not None else None,
            "contact_person": contact_person.strip() if contact_person is not None else None,
            "email": _validate_email(email),
            "lead_time_days": lead_time_days,
            "address": address.strip() if address is not None else None,
        }
        updates = {
            key: value for key, value in values.items() if value is not None
        }
        payload = SupplierUpdateArgs(**updates)
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise ValueError("At least one supplier field must be provided")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            supplier = supplier_service.update_supplier(
                db, store_id, supplier_id.strip(), updates
            )
            return ok_payload(supplier)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_supplier_products(supplier_id: str) -> dict[str, Any]:
    """List products supplied to this store by a supplier, with cost and stock."""
    try:
        if not supplier_id.strip():
            raise ValueError("supplier_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            products = supplier_service.get_supplier_products(
                db, store_id, supplier_id.strip()
            )
            return ok_payload(products)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_reorder_suggestions(product_id: str | None = None) -> dict[str, Any]:
    """Recommend reorder quantities using actual stock and the last 14 days of sales."""
    try:
        if product_id is not None and not product_id.strip():
            raise ValueError("product_id cannot be blank")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            suggestions = supplier_service.get_reorder_suggestions(
                db,
                store_id,
                product_id=product_id.strip() if product_id else None,
            )
            return ok_payload(
                {"suggestions": suggestions, "count": len(suggestions)}
            )
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def create_purchase_order(
    supplier_id: str,
    items: list[PurchaseOrderItemArg],
    draft_message: str | None = None,
) -> dict[str, Any]:
    """Create a draft purchase order; this tool does not send it to the supplier."""
    try:
        if not supplier_id.strip():
            raise ValueError("supplier_id is required")
        payload = PurchaseOrderCreate(
            supplier_id=supplier_id.strip(),
            items=_purchase_order_items(items),
            draft_message=draft_message.strip() if draft_message else None,
        )
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            purchase_order = supplier_service.create_purchase_order(
                db, store_id, payload
            )
            return ok_payload(purchase_order)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_purchase_orders(
    supplier_id: str | None = None,
    status: Literal["draft", "approved", "sent", "received", "cancelled"] | None = None,
) -> dict[str, Any]:
    """List purchase orders in this store, optionally filtered by supplier or status."""
    try:
        if supplier_id is not None and not supplier_id.strip():
            raise ValueError("supplier_id cannot be blank")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            orders = supplier_service.list_purchase_orders(
                db,
                store_id,
                supplier_id=supplier_id.strip() if supplier_id else None,
                status=status,
            )
            return ok_payload({"purchase_orders": orders, "count": len(orders)})
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def draft_reorder_message(
    supplier_id: str,
    items: list[PurchaseOrderItemArg],
) -> dict[str, Any]:
    """Draft a grounded Hindi or English reorder message for merchant review."""
    try:
        if not supplier_id.strip():
            raise ValueError("supplier_id is required")
        validated_items = _purchase_order_items(items)
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            draft = supplier_service.draft_reorder_message(
                db, store_id, supplier_id.strip(), validated_items
            )
            return ok_payload(draft)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def update_purchase_order_status(
    purchase_order_id: str,
    status: Literal["draft", "approved", "sent", "received", "cancelled"],
) -> dict[str, Any]:
    """Update an order's status; receiving applies stock through inventory services."""
    try:
        if not purchase_order_id.strip():
            raise ValueError("purchase_order_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            updated = supplier_service.update_purchase_order_status(
                db, store_id, purchase_order_id.strip(), status
            )
            return ok_payload(updated)
    except Exception as exc:
        return error_payload(exc, logger)


if __name__ == "__main__":
    mcp.run(transport="stdio")
