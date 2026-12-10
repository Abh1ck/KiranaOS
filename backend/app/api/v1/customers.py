from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import get_store_id
from app.database import get_db
from app.schemas.domain import CustomerCreate, CustomerPreferenceIn, CustomerUpdate
from app.services import customer_service

router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("")
def list_customers(
    q: str = Query(default=""),
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return customer_service.list_customers(db, store_id, q)


@router.post("", status_code=201)
def create_customer(
    payload: CustomerCreate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return customer_service.create_customer(db, store_id, payload)


@router.get("/{customer_id}")
def get_customer_detail(
    customer_id: str,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return customer_service.get_customer_detail(db, store_id, customer_id)


@router.patch("/{customer_id}")
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return customer_service.update_customer(db, store_id, customer_id, payload)


@router.post("/{customer_id}/preferences")
def save_preference(
    customer_id: str,
    payload: CustomerPreferenceIn,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return customer_service.save_preference(db, store_id, customer_id, payload)
