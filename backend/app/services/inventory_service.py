from datetime import date, timedelta
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    AuditLog,
    Category,
    InventoryMovement,
    OrderItem,
    Product,
    PurchaseOrderItem,
    Supplier,
)
from app.schemas.domain import ProductCreate, ProductUpdate, StockAdjustRequest


def _to_float(val: Decimal | float | int | None) -> float:
    return float(val) if val is not None else 0.0


def serialize_product(p: Product) -> dict:
    return {
        "id": p.id,
        "sku": p.sku,
        "name": p.name,
        "category": p.category.name if p.category else "Uncategorized",
        "unit": p.unit,
        "purchase_price": _to_float(p.purchase_price),
        "selling_price": _to_float(p.selling_price),
        "tax_rate": _to_float(p.tax_rate),
        "stock_quantity": _to_float(p.stock_quantity),
        "min_stock_level": _to_float(p.min_stock_level),
        "expiry_date": p.expiry_date,
        "supplier_id": p.preferred_supplier_id,
        "supplier_name": p.preferred_supplier.name if p.preferred_supplier else "Unassigned",
        "aliases": p.aliases or [],
        "is_active": p.is_active,
        "is_low_stock": p.stock_quantity <= p.min_stock_level,
    }


def get_or_create_category(db: Session, store_id: str, name: str) -> Category:
    clean = name.strip()
    existing = db.scalar(
        select(Category).where(Category.store_id == store_id, Category.name == clean)
    )
    if existing:
        return existing
    cat = Category(store_id=store_id, name=clean)
    db.add(cat)
    db.flush()
    return cat


def list_products(
    db: Session,
    store_id: str,
    query: str = "",
    category: str = "",
    low_stock_only: bool = False,
) -> list[dict]:
    stmt = (
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
        .where(Product.store_id == store_id, Product.is_active.is_(True))
        .order_by(Product.name.asc())
    )
    rows = list(db.scalars(stmt).all())
    q = query.strip().lower()
    cat = category.strip().lower()

    results = []
    for p in rows:
        if q:
            aliases = " ".join(str(a).lower() for a in (p.aliases or []))
            if q not in p.name.lower() and q not in p.sku.lower() and q not in aliases:
                continue
        if cat and cat != "all":
            p_cat = (p.category.name if p.category else "").lower()
            if p_cat != cat:
                continue
        if low_stock_only and p.stock_quantity > p.min_stock_level:
            continue
        results.append(serialize_product(p))
    return results


def create_product(db: Session, store_id: str, payload: ProductCreate) -> dict:
    dup = db.scalar(
        select(Product).where(Product.store_id == store_id, Product.sku == payload.sku.strip())
    )
    if dup:
        raise HTTPException(status_code=409, detail=f"SKU '{payload.sku}' already exists")

    cat = get_or_create_category(db, store_id, payload.category_name)
    if payload.preferred_supplier_id:
        sup = db.scalar(
            select(Supplier).where(
                Supplier.id == payload.preferred_supplier_id, Supplier.store_id == store_id
            )
        )
        if not sup:
            raise HTTPException(status_code=404, detail="Preferred supplier not found")

    product = Product(
        store_id=store_id,
        category_id=cat.id,
        sku=payload.sku.strip(),
        name=payload.name.strip(),
        aliases=payload.aliases or [payload.name.strip().lower()],
        unit=payload.unit.strip(),
        purchase_price=Decimal(str(payload.purchase_price)),
        selling_price=Decimal(str(payload.selling_price)),
        tax_rate=Decimal(str(payload.tax_rate)),
        stock_quantity=Decimal(str(payload.stock_quantity)),
        min_stock_level=Decimal(str(payload.min_stock_level)),
        expiry_date=payload.expiry_date,
        preferred_supplier_id=payload.preferred_supplier_id,
    )
    db.add(product)
    db.flush()

    if payload.stock_quantity > 0:
        db.add(
            InventoryMovement(
                store_id=store_id,
                product_id=product.id,
                movement_type="purchase",
                quantity_delta=Decimal(str(payload.stock_quantity)),
                stock_before=Decimal("0.000"),
                stock_after=Decimal(str(payload.stock_quantity)),
                reference_type="manual",
                reference_id=product.id,
                note="Initial opening stock",
            )
        )

    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="product.created",
            entity_type="product",
            entity_id=product.id,
            details_json={"sku": product.sku, "name": product.name},
        )
    )
    db.commit()
    db.refresh(product)
    # Reload relationships
    loaded = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
        .where(Product.id == product.id)
    )
    return serialize_product(loaded or product)


def update_product(db: Session, store_id: str, product_id: str, payload: ProductUpdate) -> dict:
    product = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
        .where(Product.id == product_id, Product.store_id == store_id)
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if payload.sku and payload.sku.strip() != product.sku:
        dup = db.scalar(
            select(Product).where(Product.store_id == store_id, Product.sku == payload.sku.strip())
        )
        if dup:
            raise HTTPException(status_code=409, detail=f"SKU '{payload.sku}' already exists")
        product.sku = payload.sku.strip()

    if payload.name is not None:
        product.name = payload.name.strip()
    if payload.category_name is not None:
        product.category_id = get_or_create_category(db, store_id, payload.category_name).id
    if payload.unit is not None:
        product.unit = payload.unit.strip()
    if payload.purchase_price is not None:
        product.purchase_price = Decimal(str(payload.purchase_price))
    if payload.selling_price is not None:
        product.selling_price = Decimal(str(payload.selling_price))
    if payload.tax_rate is not None:
        product.tax_rate = Decimal(str(payload.tax_rate))
    if payload.min_stock_level is not None:
        product.min_stock_level = Decimal(str(payload.min_stock_level))
    if payload.expiry_date is not None:
        product.expiry_date = payload.expiry_date
    if payload.preferred_supplier_id is not None:
        product.preferred_supplier_id = payload.preferred_supplier_id or None
    if payload.aliases is not None:
        product.aliases = payload.aliases

    if payload.stock_quantity is not None and Decimal(str(payload.stock_quantity)) != product.stock_quantity:
        new_qty = Decimal(str(payload.stock_quantity))
        delta = new_qty - product.stock_quantity
        apply_stock_delta(
            db,
            store_id=store_id,
            product=product,
            delta=delta,
            movement_type="adjustment",
            reference_type="manual",
            reference_id=product.id,
            note="Product edit stock update",
        )

    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="product.updated",
            entity_type="product",
            entity_id=product.id,
            details_json={"sku": product.sku},
        )
    )
    db.commit()
    loaded = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
        .where(Product.id == product.id)
    )
    return serialize_product(loaded or product)


def delete_product(db: Session, store_id: str, product_id: str) -> dict:
    product = db.scalar(
        select(Product).where(Product.id == product_id, Product.store_id == store_id)
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    has_orders = (
        db.scalar(
            select(func.count(OrderItem.id)).where(
                OrderItem.store_id == store_id, OrderItem.product_id == product_id
            )
        )
        or 0
    )
    has_pos = (
        db.scalar(
            select(func.count(PurchaseOrderItem.id)).where(
                PurchaseOrderItem.store_id == store_id,
                PurchaseOrderItem.product_id == product_id,
            )
        )
        or 0
    )
    soft_deleted = bool(has_orders > 0 or has_pos > 0)

    if soft_deleted:
        product.is_active = False
    else:
        db.delete(product)

    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="product.deleted",
            entity_type="product",
            entity_id=product_id,
            details_json={"sku": product.sku, "soft_deleted": soft_deleted},
        )
    )
    db.commit()
    return {"deleted": True, "product_id": product_id, "soft_deleted": soft_deleted}


def apply_stock_delta(
    db: Session,
    *,
    store_id: str,
    product: Product,
    delta: Decimal,
    movement_type: str,
    reference_type: str,
    reference_id: str,
    note: str,
) -> InventoryMovement:
    before = product.stock_quantity
    after = before + delta
    if after < Decimal("0"):
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient stock for {product.name}: available {float(before)}, requested {abs(float(delta))}",
        )
    product.stock_quantity = after
    mov = InventoryMovement(
        store_id=store_id,
        product_id=product.id,
        movement_type=movement_type,
        quantity_delta=delta,
        stock_before=before,
        stock_after=after,
        reference_type=reference_type,
        reference_id=reference_id,
        note=note,
    )
    db.add(mov)
    return mov


def adjust_product_stock(
    db: Session,
    store_id: str,
    product_id: str,
    payload: StockAdjustRequest,
    reference_id: str | None = None,
) -> dict:
    product = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
        .where(Product.id == product_id, Product.store_id == store_id, Product.is_active.is_(True))
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    apply_stock_delta(
        db,
        store_id=store_id,
        product=product,
        delta=Decimal(str(payload.quantity_delta)),
        movement_type=payload.movement_type,
        reference_type="manual" if not reference_id else "mcp_tool",
        reference_id=reference_id or product.id,
        note=payload.note,
    )
    db.commit()
    db.refresh(product)
    return serialize_product(product)


def get_product_details(db: Session, store_id: str, product_id: str) -> dict:
    product = db.scalar(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
        .where(Product.id == product_id, Product.store_id == store_id, Product.is_active.is_(True))
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return serialize_product(product)


def check_stock(
    db: Session,
    store_id: str,
    product_id: str | None = None,
    query: str | None = None,
    requested_qty: float | None = None,
) -> dict:
    if requested_qty is not None and requested_qty <= 0:
        raise HTTPException(status_code=400, detail="requested_qty must be greater than 0")

    product: Product | None = None
    if product_id:
        product = db.scalar(
            select(Product)
            .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
            .where(
                Product.id == product_id,
                Product.store_id == store_id,
                Product.is_active.is_(True),
            )
        )
    elif query and query.strip():
        matches = list_products(db, store_id, query=query.strip())
        if len(matches) == 1:
            return _build_stock_status(matches[0], requested_qty)
        if len(matches) > 1:
            return {
                "ambiguous": True,
                "matches": [_build_stock_status(m, requested_qty) for m in matches[:10]],
            }
    else:
        raise HTTPException(status_code=400, detail="Either product_id or query is required")

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return _build_stock_status(serialize_product(product), requested_qty)


def _build_stock_status(prod: dict, requested_qty: float | None) -> dict:
    stock = float(prod["stock_quantity"])
    sufficient = True if requested_qty is None else stock >= requested_qty
    return {
        "product_id": prod["id"],
        "sku": prod["sku"],
        "name": prod["name"],
        "unit": prod["unit"],
        "stock_quantity": stock,
        "min_stock_level": float(prod["min_stock_level"]),
        "requested_qty": requested_qty,
        "is_sufficient": sufficient,
        "is_low_stock": bool(prod["is_low_stock"]),
    }


def get_low_stock_products(
    db: Session, store_id: str, include_out_of_stock: bool = True
) -> list[dict]:
    items = list_products(db, store_id, low_stock_only=True)
    if not include_out_of_stock:
        items = [p for p in items if p["stock_quantity"] > 0]
    items.sort(key=lambda x: x["stock_quantity"])
    return items


def check_expiry_dates(db: Session, store_id: str, within_days: int = 14) -> list[dict]:
    if within_days < 0:
        raise HTTPException(status_code=400, detail="within_days must be non-negative")
    cutoff = date.today() + timedelta(days=within_days)
    rows = list(
        db.scalars(
            select(Product)
            .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
            .where(
                Product.store_id == store_id,
                Product.is_active.is_(True),
                Product.expiry_date.is_not(None),
                Product.expiry_date <= cutoff,
            )
            .order_by(Product.expiry_date.asc())
        ).all()
    )
    today = date.today()
    results = []
    for p in rows:
        item = serialize_product(p)
        item["days_remaining"] = (p.expiry_date - today).days if p.expiry_date else None
        item["is_expired"] = bool(p.expiry_date and p.expiry_date < today)
        results.append(item)
    return results


def find_alternative_products(db: Session, store_id: str, product_id: str) -> dict:
    target = db.scalar(
        select(Product)
        .options(joinedload(Product.category))
        .where(Product.id == product_id, Product.store_id == store_id, Product.is_active.is_(True))
    )
    if not target:
        raise HTTPException(status_code=404, detail="Product not found")

    stmt = (
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.preferred_supplier))
        .where(
            Product.store_id == store_id,
            Product.is_active.is_(True),
            Product.id != target.id,
            Product.stock_quantity > 0,
        )
        .order_by(Product.stock_quantity.desc())
    )
    if target.category_id:
        stmt = stmt.where(Product.category_id == target.category_id)
    alternatives = [serialize_product(p) for p in db.scalars(stmt).all()]
    return {
        "target_product": {"id": target.id, "name": target.name},
        "requires_merchant_approval": True,
        "alternatives": alternatives,
    }


def get_inventory_summary(db: Session, store_id: str) -> dict:
    products = list_products(db, store_id)
    expiring = check_expiry_dates(db, store_id, within_days=14)
    total_units = sum(p["stock_quantity"] for p in products)
    low_stock_count = sum(1 for p in products if p["is_low_stock"])
    out_of_stock_count = sum(1 for p in products if p["stock_quantity"] <= 0)
    cost_value = sum(p["purchase_price"] * p["stock_quantity"] for p in products)
    retail_value = sum(p["selling_price"] * p["stock_quantity"] for p in products)
    return {
        "total_skus": len(products),
        "total_stock_units": round(total_units, 3),
        "low_stock_count": low_stock_count,
        "out_of_stock_count": out_of_stock_count,
        "expiring_within_14_days": len(expiring),
        "total_cost_value": round(cost_value, 2),
        "total_retail_value": round(retail_value, 2),
    }


def list_inventory_movements(db: Session, store_id: str, limit: int = 50) -> list[dict]:
    stmt = (
        select(InventoryMovement)
        .options(joinedload(InventoryMovement.product))
        .where(InventoryMovement.store_id == store_id)
        .order_by(InventoryMovement.created_at.desc())
        .limit(limit)
    )
    rows = db.scalars(stmt).all()
    return [
        {
            "id": m.id,
            "product_id": m.product_id,
            "product_name": m.product.name if m.product else "Unknown",
            "movement_type": m.movement_type,
            "quantity_delta": _to_float(m.quantity_delta),
            "stock_before": _to_float(m.stock_before),
            "stock_after": _to_float(m.stock_after),
            "reference": m.reference_id or m.reference_type or "-",
            "note": m.note or "",
            "created_at": m.created_at,
        }
        for m in rows
    ]
