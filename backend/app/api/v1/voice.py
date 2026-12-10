from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_store_id
from app.database import get_db
from app.schemas.domain import CallInitiateRequest, ReminderCreateRequest
from app.services import communication_service

router = APIRouter(tags=["voice_calls"])


@router.get("/calls")
def list_calls(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return communication_service.list_calls(db, store_id)


@router.post("/calls/initiate", status_code=201)
def initiate_call(
    payload: CallInitiateRequest,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return communication_service.initiate_call(db, store_id, payload)


@router.get("/reminders")
def list_reminders(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return communication_service.list_reminders(db, store_id)


@router.post("/reminders", status_code=201)
def create_reminder(
    payload: ReminderCreateRequest,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return communication_service.create_reminder(db, store_id, payload)
