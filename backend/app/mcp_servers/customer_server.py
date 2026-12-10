from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from app.mcp_servers.common import (
    configure_mcp_stdio_and_logging,
    db_session,
    error_payload,
    ok_payload,
    resolve_trusted_store_id,
)
from app.schemas.domain import CustomerCreate, CustomerPreferenceIn, CustomerUpdate
from app.services import customer_service

logger = configure_mcp_stdio_and_logging("customer")

mcp = FastMCP(
    "KiranaOS-Customer",
    instructions="Customer profile, preference, memory, and khata balance tools for a single trusted store.",
)


@mcp.tool()
def search_customer(query: str) -> dict[str, Any]:
    """Search store customers by name or phone number. Flags ambiguous matches."""
    try:
        if not query.strip():
            raise ValueError("query is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            matches = customer_service.list_customers(db, store_id, query=query.strip())
            return ok_payload(
                {
                    "customers": matches,
                    "count": len(matches),
                    "ambiguous": len(matches) > 1,
                }
            )
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def create_customer(
    name: str,
    phone: str,
    email: str | None = None,
    address: str | None = None,
    preferred_language: Literal["en", "hi", "hinglish", "kn"] = "hinglish",
    communication_consent: bool = False,
    call_consent: bool = False,
    email_consent: bool = False,
    credit_limit: float = 2000.0,
    notes: str | None = None,
) -> dict[str, Any]:
    """Create a persistent customer profile with language and consent flags."""
    try:
        store_id = resolve_trusted_store_id()
        payload = CustomerCreate(
            name=name.strip(),
            phone=phone.strip(),
            email=email,
            address=address,
            preferred_language=preferred_language,
            communication_consent=communication_consent,
            call_consent=call_consent,
            email_consent=email_consent,
            credit_limit=credit_limit,
            notes=notes,
        )
        with db_session() as db:
            created = customer_service.create_customer(db, store_id, payload)
            return ok_payload(created)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def update_customer(
    customer_id: str,
    name: str | None = None,
    phone: str | None = None,
    email: str | None = None,
    address: str | None = None,
    preferred_language: Literal["en", "hi", "hinglish", "kn"] | None = None,
    communication_consent: bool | None = None,
    call_consent: bool | None = None,
    email_consent: bool | None = None,
    credit_limit: float | None = None,
    notes: str | None = None,
) -> dict[str, Any]:
    """Update an existing customer's profile, language, or consent settings."""
    try:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        if name is not None and not name.strip():
            raise ValueError("name cannot be blank")
        if phone is not None and not phone.strip():
            raise ValueError("phone cannot be blank")
        store_id = resolve_trusted_store_id()
        payload = CustomerUpdate(
            name=name,
            phone=phone,
            email=email,
            address=address,
            preferred_language=preferred_language,
            communication_consent=communication_consent,
            call_consent=call_consent,
            email_consent=email_consent,
            credit_limit=credit_limit,
            notes=notes,
        )
        with db_session() as db:
            updated = customer_service.update_customer(db, store_id, customer_id.strip(), payload)
            return ok_payload(updated)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_customer_profile(customer_id: str) -> dict[str, Any]:
    """Get full customer profile, consent flags, balance, and total spent."""
    try:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            profile = customer_service.get_customer_detail(db, store_id, customer_id.strip())
            return ok_payload(profile)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_customer_history(customer_id: str, limit: int = 10) -> dict[str, Any]:
    """Get past orders with line items and totals strictly from store DB records."""
    try:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        if limit < 1 or limit > 100:
            raise ValueError("limit must be between 1 and 100")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            hist = customer_service.get_customer_history(
                db, store_id, customer_id.strip(), limit=limit
            )
            return ok_payload(hist)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_customer_preferences(customer_id: str) -> dict[str, Any]:
    """Get stored customer preferences and grounded memories."""
    try:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            prefs = customer_service.get_customer_preferences(db, store_id, customer_id.strip())
            return ok_payload(prefs)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def save_customer_preference(
    customer_id: str,
    preference_key: str,
    preference_value: str,
) -> dict[str, Any]:
    """Upsert a persistent customer preference key-value pair."""
    try:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        store_id = resolve_trusted_store_id()
        payload = CustomerPreferenceIn(
            preference_key=preference_key.strip(),
            preference_value=preference_value.strip(),
        )
        with db_session() as db:
            res = customer_service.save_preference(db, store_id, customer_id.strip(), payload)
            return ok_payload(res)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_customer_favourite_products(customer_id: str, limit: int = 5) -> dict[str, Any]:
    """Compute most frequently purchased products from actual order history."""
    try:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        if limit < 1 or limit > 25:
            raise ValueError("limit must be between 1 and 25")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            favs = customer_service.get_customer_favourite_products(
                db, store_id, customer_id.strip(), limit=limit
            )
            return ok_payload(favs)
    except Exception as exc:
        return error_payload(exc, logger)


@mcp.tool()
def get_outstanding_balance(customer_id: str) -> dict[str, Any]:
    """Get exact unpaid credit balance and pending bills for a customer."""
    try:
        if not customer_id.strip():
            raise ValueError("customer_id is required")
        store_id = resolve_trusted_store_id()
        with db_session() as db:
            bal = customer_service.get_outstanding_balance(db, store_id, customer_id.strip())
            return ok_payload(bal)
    except Exception as exc:
        return error_payload(exc, logger)


if __name__ == "__main__":
    mcp.run(transport="stdio")
