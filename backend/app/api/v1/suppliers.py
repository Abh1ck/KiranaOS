from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_store_id
from app.database import get_db
from app.schemas.domain import PurchaseOrderCreate, PurchaseOrderStatusUpdate, SupplierCreate
from app.services import supplier_service

router = APIRouter(tags=["suppliers"])


@router.get("/suppliers")
def list_suppliers(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return supplier_service.list_suppliers(db, store_id)


@router.post("/suppliers", status_code=201)
def create_supplier(
    payload: SupplierCreate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return supplier_service.create_supplier(db, store_id, payload)


@router.get("/suppliers/reorder-suggestions")
def reorder_suggestions(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return supplier_service.get_reorder_suggestions(db, store_id)


@router.get("/purchase-orders")
def list_purchase_orders(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return supplier_service.list_purchase_orders(db, store_id)


@router.post("/purchase-orders", status_code=201)
def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return supplier_service.create_purchase_order(db, store_id, payload)


@router.patch("/purchase-orders/{po_id}/status")
def update_po_status(
    po_id: str,
    payload: PurchaseOrderStatusUpdate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return supplier_service.update_purchase_order_status(db, store_id, po_id, payload.status)
