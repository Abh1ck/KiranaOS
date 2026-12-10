from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    AuditLog,
    CallLog,
    Communication,
    Customer,
    CustomerMemory,
    CustomerPreference,
    Order,
    OrderItem,
    Payment,
)
from app.schemas.domain import CustomerCreate, CustomerPreferenceIn, CustomerUpdate


def list_customers(db: Session, store_id: str, query: str = "") -> list[dict]:
    customers = list(
        db.scalars(
            select(Customer).where(Customer.store_id == store_id).order_by(Customer.name.asc())
        ).all()
    )
    q = query.strip().lower()
    results = []
    for c in customers:
        if q and q not in c.name.lower() and q not in c.phone.lower():
            continue
        order_count, last_order_at = db.execute(
            select(func.count(Order.id), func.max(Order.created_at)).where(
                Order.store_id == store_id, Order.customer_id == c.id
            )
        ).one()
        results.append(
            {
                "id": c.id,
                "name": c.name,
                "phone": c.phone,
                "email": c.email,
                "address": c.address,
                "preferred_language": c.preferred_language,
                "communication_consent": c.communication_consent,
                "call_consent": c.call_consent,
                "email_consent": c.email_consent,
                "credit_limit": float(c.credit_limit),
                "outstanding_balance": float(c.outstanding_balance),
                "total_spent": float(c.total_spent),
                "order_count": int(order_count or 0),
                "last_order_at": last_order_at,
            }
        )
    return results


def get_customer_detail(db: Session, store_id: str, customer_id: str) -> dict:
    c = db.scalar(
        select(Customer)
        .options(joinedload(Customer.preferences), joinedload(Customer.memories))
        .where(Customer.id == customer_id, Customer.store_id == store_id)
    )
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")

    orders = list(
        db.scalars(
            select(Order)
            .options(joinedload(Order.invoice))
            .where(Order.store_id == store_id, Order.customer_id == c.id)
            .order_by(Order.created_at.desc())
            .limit(25)
        ).all()
    )

    fav_rows = db.execute(
        select(
            OrderItem.product_name_snapshot,
            func.count(OrderItem.id).label("order_freq"),
            func.sum(OrderItem.quantity).label("qty_sum"),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.store_id == store_id, Order.customer_id == c.id)
        .group_by(OrderItem.product_name_snapshot)
        .order_by(func.count(OrderItem.id).desc())
        .limit(5)
    ).all()

    payments = list(
        db.scalars(
            select(Payment)
            .where(Payment.store_id == store_id, Payment.customer_id == c.id)
            .order_by(Payment.created_at.desc())
            .limit(20)
        ).all()
    )
    comms = list(
        db.scalars(
            select(Communication)
            .where(Communication.store_id == store_id, Communication.customer_id == c.id)
            .order_by(Communication.created_at.desc())
            .limit(20)
        ).all()
    )
    calls = list(
        db.scalars(
            select(CallLog)
            .where(CallLog.store_id == store_id, CallLog.customer_id == c.id)
            .order_by(CallLog.created_at.desc())
            .limit(20)
        ).all()
    )

    return {
        "id": c.id,
        "name": c.name,
        "phone": c.phone,
        "email": c.email,
        "address": c.address,
        "preferred_language": c.preferred_language,
        "communication_consent": c.communication_consent,
        "call_consent": c.call_consent,
        "email_consent": c.email_consent,
        "credit_limit": float(c.credit_limit),
        "outstanding_balance": float(c.outstanding_balance),
        "total_spent": float(c.total_spent),
        "order_count": len(orders),
        "last_order_at": orders[0].created_at if orders else None,
        "favourite_products": [
            {"name": row[0], "count": int(row[1]), "total_qty": float(row[2] or 0)}
            for row in fav_rows
        ],
        "preferences": [
            {"key": p.preference_key, "value": p.preference_value} for p in c.preferences
        ],
        "memories": [
            {
                "id": m.id,
                "memory_type": m.memory_type,
                "content": m.content,
                "source": m.source_reference or "DB",
                "created_at": m.created_at,
            }
            for m in c.memories
        ],
        "recent_orders": [
            {
                "id": o.id,
                "order_number": o.order_number,
                "total_amount": float(o.total_amount),
                "payment_status": o.payment_status,
                "status": o.status,
                "invoice_number": o.invoice.invoice_number if o.invoice else None,
                "created_at": o.created_at,
            }
            for o in orders
        ],
        "payments": [
            {
                "id": p.id,
                "amount": float(p.amount),
                "method": p.method,
                "status": p.status,
                "paid_at": p.paid_at,
            }
            for p in payments
        ],
        "communications": [
            {
                "id": cm.id,
                "channel": cm.channel,
                "subject": cm.subject,
                "status": cm.status,
                "provider": cm.provider,
                "created_at": cm.created_at,
            }
            for cm in comms
        ],
        "call_logs": [
            {
                "id": cl.id,
                "language": cl.language,
                "duration_seconds": cl.duration_seconds,
                "outcome": cl.outcome,
                "is_simulated": cl.is_simulated,
                "script": cl.script,
                "transcript": cl.transcript,
                "started_at": cl.started_at,
            }
            for cl in calls
        ],
    }


def create_customer(db: Session, store_id: str, payload: CustomerCreate) -> dict:
    dup = db.scalar(
        select(Customer).where(
            Customer.store_id == store_id, Customer.phone == payload.phone.strip()
        )
    )
    if dup:
        raise HTTPException(status_code=409, detail="Customer with this phone already exists")

    c = Customer(
        store_id=store_id,
        name=payload.name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip() if payload.email else None,
        address=payload.address,
        preferred_language=payload.preferred_language,
        communication_consent=payload.communication_consent,
        call_consent=payload.call_consent,
        email_consent=payload.email_consent,
        credit_limit=payload.credit_limit,
        notes=payload.notes,
    )
    db.add(c)
    db.flush()
    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="customer.created",
            entity_type="customer",
            entity_id=c.id,
            details_json={"name": c.name},
        )
    )
    db.commit()
    return get_customer_detail(db, store_id, c.id)


def update_customer(db: Session, store_id: str, customer_id: str, payload: CustomerUpdate) -> dict:
    c = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.store_id == store_id)
    )
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")

    updated_fields = []
    for field in [
        "name",
        "phone",
        "email",
        "address",
        "preferred_language",
        "communication_consent",
        "call_consent",
        "email_consent",
        "credit_limit",
        "notes",
    ]:
        val = getattr(payload, field)
        if val is not None:
            setattr(c, field, val.strip() if isinstance(val, str) else val)
            updated_fields.append(field)

    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="customer.updated",
            entity_type="customer",
            entity_id=c.id,
            details_json={"updated_fields": updated_fields},
        )
    )
    db.commit()
    return get_customer_detail(db, store_id, c.id)


def save_preference(
    db: Session, store_id: str, customer_id: str, payload: CustomerPreferenceIn
) -> dict:
    c = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.store_id == store_id)
    )
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")

    existing = db.scalar(
        select(CustomerPreference).where(
            CustomerPreference.customer_id == customer_id,
            CustomerPreference.preference_key == payload.preference_key.strip(),
        )
    )
    if existing:
        existing.preference_value = payload.preference_value.strip()
    else:
        db.add(
            CustomerPreference(
                store_id=store_id,
                customer_id=customer_id,
                preference_key=payload.preference_key.strip(),
                preference_value=payload.preference_value.strip(),
            )
        )
    db.commit()
    return {"saved": True, "customer_id": customer_id}


def get_customer_history(
    db: Session, store_id: str, customer_id: str, limit: int = 10
) -> dict:
    c = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.store_id == store_id)
    )
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")

    orders = list(
        db.scalars(
            select(Order)
            .options(joinedload(Order.items), joinedload(Order.invoice))
            .where(Order.store_id == store_id, Order.customer_id == c.id)
            .order_by(Order.created_at.desc())
            .limit(limit)
        )
        .unique()
        .all()
    )
    return {
        "customer_id": c.id,
        "customer_name": c.name,
        "orders": [
            {
                "id": o.id,
                "order_number": o.order_number,
                "status": o.status,
                "payment_status": o.payment_status,
                "payment_method": o.payment_method,
                "total_amount": float(o.total_amount),
                "invoice_number": o.invoice.invoice_number if o.invoice else None,
                "created_at": o.created_at,
                "items": [
                    {
                        "product_id": it.product_id,
                        "product_name": it.product_name_snapshot,
                        "quantity": float(it.quantity),
                        "unit_price": float(it.unit_price),
                        "line_total": float(it.line_total),
                    }
                    for it in o.items
                ],
            }
            for o in orders
        ],
    }


def get_customer_preferences(db: Session, store_id: str, customer_id: str) -> dict:
    c = db.scalar(
        select(Customer)
        .options(joinedload(Customer.preferences), joinedload(Customer.memories))
        .where(Customer.id == customer_id, Customer.store_id == store_id)
    )
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")
    return {
        "customer_id": c.id,
        "customer_name": c.name,
        "preferred_language": c.preferred_language,
        "preferences": [
            {"key": p.preference_key, "value": p.preference_value} for p in c.preferences
        ],
        "memories": [
            {
                "id": m.id,
                "memory_type": m.memory_type,
                "content": m.content,
                "source": m.source_reference or "DB",
                "created_at": m.created_at,
            }
            for m in c.memories
        ],
    }


def get_customer_favourite_products(
    db: Session, store_id: str, customer_id: str, limit: int = 5
) -> dict:
    c = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.store_id == store_id)
    )
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")

    fav_rows = db.execute(
        select(
            OrderItem.product_id,
            OrderItem.product_name_snapshot,
            func.count(func.distinct(OrderItem.order_id)).label("order_freq"),
            func.sum(OrderItem.quantity).label("qty_sum"),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.store_id == store_id,
            Order.customer_id == c.id,
            Order.status != "cancelled",
        )
        .group_by(OrderItem.product_id, OrderItem.product_name_snapshot)
        .order_by(func.count(func.distinct(OrderItem.order_id)).desc())
        .limit(limit)
    ).all()

    return {
        "customer_id": c.id,
        "customer_name": c.name,
        "favourite_products": [
            {
                "product_id": r[0],
                "name": r[1],
                "order_count": int(r[2]),
                "total_qty": float(r[3] or 0),
            }
            for r in fav_rows
        ],
    }


def get_outstanding_balance(db: Session, store_id: str, customer_id: str) -> dict:
    c = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.store_id == store_id)
    )
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found")

    pending_orders = list(
        db.scalars(
            select(Order)
            .options(joinedload(Order.invoice))
            .where(
                Order.store_id == store_id,
                Order.customer_id == c.id,
                Order.payment_status.in_(["unpaid", "pending", "partial"]),
            )
            .order_by(Order.created_at.desc())
        )
        .unique()
        .all()
    )

    return {
        "customer_id": c.id,
        "customer_name": c.name,
        "outstanding_balance": float(c.outstanding_balance),
        "credit_limit": float(c.credit_limit),
        "pending_bills": [
            {
                "order_id": o.id,
                "order_number": o.order_number,
                "invoice_number": o.invoice.invoice_number if o.invoice else None,
                "total_amount": float(o.total_amount),
                "payment_status": o.payment_status,
                "created_at": o.created_at,
            }
            for o in pending_orders
        ],
    }
