from __future__ import annotations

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
from app.schemas.domain import (
    BillCalculateRequest,
    BillLineInput,
    OrderCreateRequest,
    PaymentRecordRequest,
)
from app.services import billing_service

logger = configure_mcp_stdio_and_logging("billing")

mcp = FastMCP(
    "KiranaOS-Billing",
    instructions="Deterministic billing, order, invoice, and payment tools for a single trusted store.",
)


class BillItemArg(BaseModel):
    product_id: str
    quantity: float = Field(gt=0)


@mcp.tool()
def calculate_bill(
    items: list[BillItemArg],
    discount_amount: float = 0.0,
) -> dict[str, Any]:
    """Calculate authoritative subtotal, tax, discount, and grand total from store DB prices."""
    try:
        store_id = resolve_trusted_store_id()
        payload = BillCalculateRequest(
            items=[BillLineInput(product_id=i.product_id, quantity=i.quantity) for i in items],
            discount_amount=discount_amount,
        )
        with db_session() as db:
            res = billing_service.calculate_bill(db, store_id, payload)
            return ok_payload(res)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def create_order(
    items: list[BillItemArg],
    customer_id: str | None = None,
    payment_method: Literal["cash", "upi", "credit"] = "upi",
    discount_amount: float = 0.0,
    source: Literal["pos", "ai_assistant", "voice"] = "ai_assistant",
    idempotency_key: str | None = None,
    confirm_immediately: bool = False,
    notes: str | None = None,
) -> dict[str, Any]:
    """Create a draft or confirmed order. Deducts stock and issues invoice only when confirmed."""
    try:
        store_id = resolve_trusted_store_id()
        payload = OrderCreateRequest(
            customer_id=customer_id,
            items=[BillLineInput(product_id=i.product_id, quantity=i.quantity) for i in items],
            discount_amount=discount_amount,
            payment_method=payment_method,
            source=source,
            confirm_immediately=confirm_immediately,
            idempotency_key=idempotency_key,
            notes=notes,
        )
        with db_session() as db:
            order = billing_service.create_order(db, store_id, payload)
            return ok_payload(order)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_order(
    order_id: str | None = None,
    order_number: str | None = None,
) -> dict[str, Any]:
    """Retrieve order details, line items, invoice, and payment status by order_id or order_number."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            order = billing_service.get_order(
                db,
                store_id,
                order_id=order_id.strip() if order_id else None,
                order_number=order_number.strip() if order_number else None,
            )
            return ok_payload(order)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def update_order_status(
    order_id: str,
    new_status: Literal["draft", "confirmed", "packed", "completed", "cancelled"],
) -> dict[str, Any]:
    """Transition order status. Deducts stock on confirmation and restores stock on cancellation."""
    try:
        if not order_id.strip():
            raise ValueError("order_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            order = billing_service.update_order_status(db, store_id, order_id.strip(), new_status)
            return ok_payload(order)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def generate_invoice(order_id: str) -> dict[str, Any]:
    """Generate a unique 1:1 invoice and ReportLab PDF file for an order."""
    try:
        if not order_id.strip():
            raise ValueError("order_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            inv = billing_service.generate_invoice_with_pdf(db, store_id, order_id.strip())
            return ok_payload(inv)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_invoice(
    invoice_id: str | None = None,
    invoice_number: str | None = None,
    order_id: str | None = None,
) -> dict[str, Any]:
    """Retrieve invoice details and PDF URL by invoice_id, invoice_number, or order_id."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            inv = billing_service.get_invoice(
                db,
                store_id,
                invoice_id=invoice_id.strip() if invoice_id else None,
                invoice_number=invoice_number.strip() if invoice_number else None,
                order_id=order_id.strip() if order_id else None,
            )
            return ok_payload(inv)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def record_payment(
    order_id: str,
    amount: float,
    method: Literal["cash", "upi", "credit"] = "upi",
    reference_code: str | None = None,
    is_simulated: bool = True,
) -> dict[str, Any]:
    """Record a payment against an order and update invoice/order/customer balance."""
    try:
        if not order_id.strip():
            raise ValueError("order_id is required")
        store_id = resolve_trusted_store_id()
        payload = PaymentRecordRequest(
            amount=amount,
            method=method,
            reference_code=reference_code,
            is_simulated=is_simulated,
        )
        with db_session() as db:
            payment = billing_service.record_payment(db, store_id, order_id.strip(), payload)
            return ok_payload(payment)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_payment_history(
    customer_id: str | None = None,
    order_id: str | None = None,
    limit: int = 50,
) -> dict[str, Any]:
    """Retrieve chronological payment records for the store, optionally filtered by customer or order."""
    try:
        if limit < 1 or limit > 200:
            raise ValueError("limit must be between 1 and 200")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            payments = billing_service.get_payment_history(
                db,
                store_id,
                customer_id=customer_id.strip() if customer_id else None,
                order_id=order_id.strip() if order_id else None,
                limit=limit,
            )
            return ok_payload({"payments": payments, "count": len(payments)})
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_outstanding_bills(customer_id: str | None = None) -> dict[str, Any]:
    """List unpaid, pending, and partial bills with total outstanding amount."""
    try:
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            res = billing_service.get_outstanding_bills(
                db,
                store_id,
                customer_id=customer_id.strip() if customer_id else None,
            )
            return ok_payload(res)
    except Exception as exc:
        return error_payload(exc, logger)


if __name__ == "__main__":
    mcp.run(transport="stdio")
