from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import AuditLog, CallLog, Communication, Customer, Reminder, Store
from app.schemas.domain import CallInitiateRequest, ReminderCreateRequest


def list_calls(db: Session, store_id: str, limit: int = 50) -> list[dict]:
    calls = list(
        db.scalars(
            select(CallLog)
            .where(CallLog.store_id == store_id)
            .order_by(CallLog.created_at.desc())
            .limit(limit)
        ).all()
    )
    customers = {
        c.id: c.name
        for c in db.scalars(select(Customer).where(Customer.store_id == store_id)).all()
    }
    return [
        {
            "id": cl.id,
            "customer_id": cl.customer_id,
            "customer_name": customers.get(cl.customer_id or "", "Customer"),
            "phone_number": cl.phone_number,
            "language": cl.language,
            "duration_seconds": cl.duration_seconds,
            "outcome": cl.outcome,
            "is_simulated": cl.is_simulated,
            "consent_verified": cl.consent_verified,
            "script": cl.script,
            "transcript": cl.transcript,
            "started_at": cl.started_at or cl.created_at,
        }
        for cl in calls
    ]


def initiate_call(db: Session, store_id: str, payload: CallInitiateRequest) -> dict:
    if not payload.approved:
        raise HTTPException(
            status_code=400,
            detail="Merchant approval is required before initiating outbound calls",
        )
    customer = db.scalar(
        select(Customer).where(
            Customer.id == payload.customer_id, Customer.store_id == store_id
        )
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    if not customer.call_consent:
        raise HTTPException(
            status_code=403,
            detail=f"Customer {customer.name} has not granted call consent",
        )

    store = db.scalar(select(Store).where(Store.id == store_id))
    store_name = store.name if store else "Sharma General Store"
    first_name = customer.name.split()[0]
    script = payload.script or (
        f"Namaste {first_name} ji, {store_name} se bol rahe hain. "
        f"Aapka ₹{float(customer.outstanding_balance):g} ka pending bill hai. "
        "Kya aap payment karna chahenge?"
    )

    now = datetime.now(timezone.utc)
    comm = Communication(
        store_id=store_id,
        customer_id=customer.id,
        channel="call",
        direction="outbound",
        subject="Payment reminder call",
        body=script,
        status="simulated" if settings.telephony_provider == "simulated" else "sent",
        provider=settings.telephony_provider,
        consent_verified=True,
        sent_at=now,
    )
    db.add(comm)
    db.flush()

    transcript = (
        f"AI: {script}\n"
        f"{first_name}: Ji haan, main aaj shaam tak UPI se payment kar deta hoon."
    )
    call_log = CallLog(
        store_id=store_id,
        customer_id=customer.id,
        communication_id=comm.id,
        phone_number=customer.phone,
        language=payload.language,
        script=script,
        transcript=transcript,
        duration_seconds=34,
        outcome="simulated" if settings.telephony_provider == "simulated" else "answered",
        provider=settings.telephony_provider,
        is_simulated=settings.telephony_provider == "simulated",
        consent_verified=True,
        started_at=now,
    )
    db.add(call_log)
    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="call.initiated",
            entity_type="call_log",
            entity_id=comm.id,
            details_json={"customer_id": customer.id, "simulated": call_log.is_simulated},
        )
    )
    db.commit()
    db.refresh(call_log)
    return {
        "id": call_log.id,
        "customer_id": customer.id,
        "customer_name": customer.name,
        "phone_number": call_log.phone_number,
        "language": call_log.language,
        "duration_seconds": call_log.duration_seconds,
        "outcome": call_log.outcome,
        "is_simulated": call_log.is_simulated,
        "consent_verified": call_log.consent_verified,
        "script": call_log.script,
        "transcript": call_log.transcript,
        "started_at": call_log.started_at,
    }


def list_reminders(db: Session, store_id: str) -> list[dict]:
    rows = list(
        db.scalars(
            select(Reminder)
            .where(Reminder.store_id == store_id)
            .order_by(Reminder.scheduled_for.asc())
        ).all()
    )
    cust_map = {
        c.id: c for c in db.scalars(select(Customer).where(Customer.store_id == store_id)).all()
    }
    return [
        {
            "id": r.id,
            "customer_id": r.customer_id,
            "customer_name": cust_map[r.customer_id].name if r.customer_id in cust_map else "Customer",
            "amount": float(cust_map[r.customer_id].outstanding_balance)
            if r.customer_id in cust_map
            else 0.0,
            "channel": r.channel,
            "scheduled_for": r.scheduled_for,
            "message": r.message,
            "status": r.status,
        }
        for r in rows
    ]


def create_reminder(db: Session, store_id: str, payload: ReminderCreateRequest) -> dict:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == payload.customer_id, Customer.store_id == store_id
        )
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    msg = payload.message or (
        f"Payment reminder for {customer.name}: ₹{float(customer.outstanding_balance):g} pending."
    )
    rem = Reminder(
        store_id=store_id,
        customer_id=customer.id,
        channel=payload.channel,
        scheduled_for=payload.scheduled_for,
        message=msg,
        status="scheduled",
    )
    db.add(rem)
    db.commit()
    db.refresh(rem)
    return {
        "id": rem.id,
        "customer_id": customer.id,
        "customer_name": customer.name,
        "amount": float(customer.outstanding_balance),
        "channel": rem.channel,
        "scheduled_for": rem.scheduled_for,
        "message": rem.message,
        "status": rem.status,
    }
