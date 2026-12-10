from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.v1.deps import get_store_id
from app.database import get_db
from app.models import Customer, Invoice, Order, Store
from app.schemas.domain import (
    BillCalculateRequest,
    OrderCreateRequest,
    OrderStatusUpdate,
    PaymentRecordRequest,
)
from app.services import billing_service, pdf_service

router = APIRouter(tags=["orders_billing"])


@router.get("/orders")
def list_orders(
    q: str = Query(default=""),
    payment_status: str = Query(default=""),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return billing_service.list_orders(db, store_id, q, payment_status, limit)


@router.post("/orders/calculate")
def calculate_bill(
    payload: BillCalculateRequest,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return billing_service.calculate_bill(db, store_id, payload)


@router.post("/orders", status_code=201)
def create_order(
    payload: OrderCreateRequest,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return billing_service.create_order(db, store_id, payload)


@router.get("/orders/{order_id}")
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return billing_service.get_order(db, store_id, order_id)


@router.patch("/orders/{order_id}/status")
def update_order_status(
    order_id: str,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return billing_service.update_order_status(db, store_id, order_id, payload.status)


@router.post("/orders/{order_id}/invoice")
def generate_invoice(
    order_id: str,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    inv = billing_service.generate_or_get_invoice(db, store_id, order_id)
    return {
        "id": inv.id,
        "invoice_number": inv.invoice_number,
        "order_id": inv.order_id,
        "total_amount": float(inv.total_amount),
        "status": inv.status,
        "pdf_url": f"/api/v1/invoices/{inv.id}/pdf",
    }


@router.get("/invoices/{invoice_id}/pdf")
def download_invoice_pdf(
    invoice_id: str,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    inv = db.scalar(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.store_id == store_id)
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    order = db.scalar(
        select(Order).options(joinedload(Order.items)).where(Order.id == inv.order_id)
    )
    store = db.scalar(select(Store).where(Store.id == store_id))
    customer = (
        db.scalar(select(Customer).where(Customer.id == inv.customer_id))
        if inv.customer_id
        else None
    )
    if not order or not store:
        raise HTTPException(status_code=404, detail="Order or store missing")

    pdf_path = pdf_service.generate_invoice_pdf(store, order, inv, customer)
    inv.pdf_path = str(pdf_path)
    db.commit()
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"{inv.invoice_number}.pdf",
    )


@router.post("/orders/{order_id}/payments", status_code=201)
def record_payment(
    order_id: str,
    payload: PaymentRecordRequest,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return billing_service.record_payment(db, store_id, order_id, payload)


@router.get("/billing/outstanding")
def get_outstanding_bills(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    orders = billing_service.list_orders(db, store_id, limit=200)
    return [o for o in orders if o["payment_status"] in {"unpaid", "pending", "partial"}]
