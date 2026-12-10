from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    AuditLog,
    Order,
    OrderItem,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Supplier,
    SupplierProduct,
    Store,
)
from app.schemas.domain import PurchaseOrderCreate, PurchaseOrderItemIn, SupplierCreate
from app.services.inventory_service import apply_stock_delta


def list_suppliers(db: Session, store_id: str, query: str | None = None) -> list[dict]:
    suppliers = list(
        db.scalars(
            select(Supplier)
            .options(joinedload(Supplier.supplier_products), joinedload(Supplier.purchase_orders))
            .where(Supplier.store_id == store_id)
            .order_by(Supplier.name.asc())
        ).unique().all()
    )
    results = []
    for s in suppliers:
        pending_count = sum(1 for po in s.purchase_orders if po.status in {"draft", "approved", "sent"})
        last_po = max((po.created_at for po in s.purchase_orders), default=None)
        results.append(
            {
                "id": s.id,
                "name": s.name,
                "contact_person": s.contact_person,
                "phone": s.phone,
                "email": s.email,
                "address": s.address,
                "lead_time_days": s.lead_time_days,
                "supplied_product_count": len(s.supplier_products),
                "pending_orders_count": pending_count,
                "last_order_date": last_po,
            }
        )
    normalized_query = query.strip().casefold() if query else ""
    if normalized_query:
        results = [
            supplier
            for supplier in results
            if any(
                normalized_query in (supplier[field] or "").casefold()
                for field in ("name", "contact_person", "phone", "email")
            )
        ]
    return results


def create_supplier(db: Session, store_id: str, payload: SupplierCreate) -> dict:
    s = Supplier(
        store_id=store_id,
        name=payload.name.strip(),
        contact_person=payload.contact_person,
        phone=payload.phone.strip(),
        email=payload.email,
        address=payload.address,
        lead_time_days=payload.lead_time_days,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return {
        "id": s.id,
        "name": s.name,
        "contact_person": s.contact_person,
        "phone": s.phone,
        "email": s.email,
        "address": s.address,
        "lead_time_days": s.lead_time_days,
        "supplied_product_count": 0,
        "pending_orders_count": 0,
        "last_order_date": None,
    }


def update_supplier(
    db: Session,
    store_id: str,
    supplier_id: str,
    updates: dict[str, str | int],
) -> dict:
    supplier = db.scalar(
        select(Supplier).where(Supplier.id == supplier_id, Supplier.store_id == store_id)
    )
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    for field, value in updates.items():
        setattr(supplier, field, value.strip() if isinstance(value, str) else value)

    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action="supplier.updated",
            entity_type="supplier",
            entity_id=supplier.id,
            details_json={"updated_fields": sorted(updates)},
        )
    )
    db.commit()
    return next(
        entry for entry in list_suppliers(db, store_id) if entry["id"] == supplier.id
    )


def get_supplier_products(db: Session, store_id: str, supplier_id: str) -> dict:
    supplier = db.scalar(
        select(Supplier).where(Supplier.id == supplier_id, Supplier.store_id == store_id)
    )
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    products = list(
        db.scalars(
            select(SupplierProduct)
            .options(joinedload(SupplierProduct.product))
            .join(Product, Product.id == SupplierProduct.product_id)
            .where(
                SupplierProduct.store_id == store_id,
                SupplierProduct.supplier_id == supplier.id,
                Product.store_id == store_id,
            )
            .order_by(Product.name.asc())
        )
        .unique()
        .all()
    )
    return {
        "supplier_id": supplier.id,
        "supplier_name": supplier.name,
        "products": [
            {
                "product_id": entry.product_id,
                "product_name": entry.product.name,
                "supplier_sku": entry.supplier_sku,
                "unit": entry.product.unit,
                "unit_cost": entry.unit_cost,
                "min_order_qty": entry.min_order_qty,
                "stock_quantity": entry.product.stock_quantity,
            }
            for entry in products
        ],
    }


def get_reorder_suggestions(
    db: Session, store_id: str, product_id: str | None = None
) -> list[dict]:
    if product_id and not db.scalar(
        select(Product.id).where(Product.id == product_id, Product.store_id == store_id)
    ):
        raise HTTPException(status_code=404, detail="Product not found")

    low_products = list(
        db.scalars(
            select(Product)
            .options(joinedload(Product.preferred_supplier))
            .where(
                Product.store_id == store_id,
                Product.is_active.is_(True),
                Product.stock_quantity <= Product.min_stock_level,
                *([Product.id == product_id] if product_id else []),
            )
            .order_by(Product.stock_quantity.asc())
        ).all()
    )
    since = datetime.now(timezone.utc) - timedelta(days=14)
    suggestions = []
    for p in low_products:
        sold_14d = db.scalar(
            select(func.sum(OrderItem.quantity))
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                Order.store_id == store_id,
                Order.status != "cancelled",
                Order.created_at >= since,
                OrderItem.store_id == store_id,
                OrderItem.product_id == p.id,
            )
        ) or Decimal("0")
        daily_avg = float(sold_14d) / 14.0
        lead = p.preferred_supplier.lead_time_days if p.preferred_supplier else 2
        target_stock = max(float(p.min_stock_level) * 2, daily_avg * (lead + 7))
        suggested_qty = max(5, int(round(target_stock - float(p.stock_quantity))))
        suggestions.append(
            {
                "product_id": p.id,
                "product_name": p.name,
                "unit": p.unit,
                "current_stock": float(p.stock_quantity),
                "min_stock_level": float(p.min_stock_level),
                "avg_daily_sales_14d": round(daily_avg, 2),
                "suggested_qty": suggested_qty,
                "unit_cost": float(p.purchase_price),
                "supplier_id": p.preferred_supplier_id,
                "supplier_name": p.preferred_supplier.name if p.preferred_supplier else "Unassigned",
            }
        )
    return suggestions


def list_purchase_orders(
    db: Session,
    store_id: str,
    supplier_id: str | None = None,
    status: str | None = None,
) -> list[dict]:
    if supplier_id and not db.scalar(
        select(Supplier.id).where(
            Supplier.id == supplier_id, Supplier.store_id == store_id
        )
    ):
        raise HTTPException(status_code=404, detail="Supplier not found")

    filters = [PurchaseOrder.store_id == store_id]
    if supplier_id:
        filters.append(PurchaseOrder.supplier_id == supplier_id)
    if status:
        filters.append(PurchaseOrder.status == status)

    pos = list(
        db.scalars(
            select(PurchaseOrder)
            .options(
                joinedload(PurchaseOrder.supplier),
                joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product),
            )
            .where(*filters)
            .order_by(PurchaseOrder.created_at.desc())
        ).unique().all()
    )
    return [
        {
            "id": po.id,
            "po_number": po.po_number,
            "supplier_id": po.supplier_id,
            "supplier_name": po.supplier.name if po.supplier else "Unknown",
            "status": po.status,
            "total_amount": float(po.total_amount),
            "draft_message": po.draft_message,
            "created_at": po.created_at,
            "items": [
                {
                    "product_id": it.product_id,
                    "product_name": it.product.name if it.product else "Item",
                    "quantity": float(it.quantity),
                    "unit_cost": float(it.unit_cost),
                    "line_total": float(it.line_total),
                }
                for it in po.items
            ],
        }
        for po in pos
    ]


def create_purchase_order(db: Session, store_id: str, payload: PurchaseOrderCreate) -> dict:
    supplier = db.scalar(
        select(Supplier).where(Supplier.id == payload.supplier_id, Supplier.store_id == store_id)
    )
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    now = datetime.now(timezone.utc)
    po_number = f"PO-{now.strftime('%Y')}-{uuid.uuid4().hex.upper()}"

    po = PurchaseOrder(
        store_id=store_id,
        po_number=po_number,
        supplier_id=supplier.id,
        status="draft",
        total_amount=Decimal("0.00"),
        draft_message=payload.draft_message,
    )
    db.add(po)
    db.flush()

    total = Decimal("0.00")
    item_descriptions = []
    for line in payload.items:
        prod = db.scalar(
            select(Product).where(Product.id == line.product_id, Product.store_id == store_id)
        )
        if not prod:
            raise HTTPException(status_code=404, detail=f"Product '{line.product_id}' not found")
        sp = db.scalar(
            select(SupplierProduct).where(
                SupplierProduct.store_id == store_id,
                SupplierProduct.supplier_id == supplier.id,
                SupplierProduct.product_id == prod.id,
            )
        )
        unit_cost = sp.unit_cost if sp else prod.purchase_price
        qty = Decimal(str(line.quantity))
        line_total = (unit_cost * qty).quantize(Decimal("0.01"))
        total += line_total
        item_descriptions.append(f"{int(qty) if qty == int(qty) else float(qty)} {prod.unit} {prod.name}")
        db.add(
            PurchaseOrderItem(
                store_id=store_id,
                purchase_order_id=po.id,
                product_id=prod.id,
                quantity=qty,
                unit_cost=unit_cost,
                line_total=line_total,
            )
        )

    po.total_amount = total
    if not po.draft_message:
        store = db.scalar(select(Store).where(Store.id == store_id))
        if not store:
            raise HTTPException(status_code=404, detail="Store not found")
        contact = supplier.contact_person or supplier.name
        po.draft_message = (
            f"Namaste {contact} ji, {store.name} se bol rahe hain. "
            f"Kripya yeh order bhej dijiye: {', '.join(item_descriptions)}."
        )

    db.commit()
    return next(x for x in list_purchase_orders(db, store_id) if x["id"] == po.id)


def draft_reorder_message(
    db: Session,
    store_id: str,
    supplier_id: str,
    items: list[PurchaseOrderItemIn],
) -> dict:
    supplier = db.scalar(
        select(Supplier).where(Supplier.id == supplier_id, Supplier.store_id == store_id)
    )
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")
    store = db.scalar(select(Store).where(Store.id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")

    descriptions = []
    item_results = []
    for item in items:
        product = db.scalar(
            select(Product).where(
                Product.id == item.product_id,
                Product.store_id == store_id,
            )
        )
        if not product:
            raise HTTPException(
                status_code=404, detail=f"Product '{item.product_id}' not found"
            )
        quantity = Decimal(str(item.quantity))
        quantity_text = str(int(quantity)) if quantity == quantity.to_integral_value() else str(quantity)
        descriptions.append(f"{quantity_text} {product.unit} {product.name}")
        item_results.append(
            {
                "product_id": product.id,
                "product_name": product.name,
                "quantity": quantity,
                "unit": product.unit,
            }
        )

    contact = supplier.contact_person or supplier.name
    item_text = ", ".join(descriptions)
    if store.preferred_language in {"hi", "hinglish"}:
        message = (
            f"Namaste {contact} ji, {store.name} se bol rahe hain. "
            f"Kripya yeh order bhej dijiye: {item_text}."
        )
    else:
        message = (
            f"Hello {contact}, {store.name} would like to place this order: "
            f"{item_text}. Please confirm availability."
        )

    return {
        "supplier_id": supplier.id,
        "supplier_name": supplier.name,
        "items": item_results,
        "message": message,
        "requires_approval": True,
    }


def update_purchase_order_status(
    db: Session, store_id: str, po_id: str, new_status: str
) -> dict:
    po = db.scalar(
        select(PurchaseOrder)
        .options(joinedload(PurchaseOrder.items))
        .where(PurchaseOrder.id == po_id, PurchaseOrder.store_id == store_id)
    )
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")

    allowed_transitions = {
        "draft": {"approved", "received", "cancelled"},
        "approved": {"sent", "received", "cancelled"},
        "sent": {"received", "cancelled"},
        "received": set(),
        "cancelled": set(),
    }
    if new_status != po.status and new_status not in allowed_transitions.get(po.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot transition purchase order from {po.status} to {new_status}",
        )
    if new_status == po.status:
        return next(x for x in list_purchase_orders(db, store_id) if x["id"] == po.id)

    now = datetime.now(timezone.utc)
    if new_status in {"approved", "sent"} and not po.approved_at:
        po.approved_at = now
    if new_status == "received" and po.status != "received":
        po.received_at = now
        for item in po.items:
            prod = db.scalar(
                select(Product).where(
                    Product.id == item.product_id,
                    Product.store_id == store_id,
                )
            )
            if not prod:
                raise HTTPException(status_code=404, detail="Purchase order product not found")
            apply_stock_delta(
                db,
                store_id=store_id,
                product=prod,
                delta=item.quantity,
                movement_type="purchase",
                reference_type="purchase_order",
                reference_id=po.po_number,
                note=f"Received {po.po_number}",
            )

    po.status = new_status
    db.add(
        AuditLog(
            store_id=store_id,
            actor_type="merchant",
            action=f"purchase_order.{new_status}",
            entity_type="purchase_order",
            entity_id=po.id,
            details_json={"po_number": po.po_number},
        )
    )
    db.commit()
    return [x for x in list_purchase_orders(db, store_id) if x["id"] == po.id][0]
