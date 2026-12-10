from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_store_id
from app.database import get_db
from app.models import Category
from app.schemas.domain import ProductCreate, ProductUpdate, StockAdjustRequest
from app.services import inventory_service

router = APIRouter(tags=["inventory"])


@router.get("/categories")
def list_categories(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    rows = db.scalars(
        select(Category).where(Category.store_id == store_id).order_by(Category.name.asc())
    ).all()
    return [{"id": c.id, "name": c.name, "description": c.description} for c in rows]


@router.get("/products")
def list_products(
    q: str = Query(default=""),
    category: str = Query(default=""),
    low_stock_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return inventory_service.list_products(db, store_id, q, category, low_stock_only)


@router.post("/products", status_code=201)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return inventory_service.create_product(db, store_id, payload)


@router.patch("/products/{product_id}")
def update_product(
    product_id: str,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return inventory_service.update_product(db, store_id, product_id, payload)


@router.delete("/products/{product_id}")
def delete_product(
    product_id: str,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return inventory_service.delete_product(db, store_id, product_id)


@router.post("/products/{product_id}/stock")
def adjust_stock(
    product_id: str,
    payload: StockAdjustRequest,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return inventory_service.adjust_product_stock(db, store_id, product_id, payload)


@router.get("/inventory/movements")
def list_movements(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return inventory_service.list_inventory_movements(db, store_id, limit)
