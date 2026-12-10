from datetime import datetime, timedelta, timezone
from decimal import Decimal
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
)
from app.schemas.domain import PurchaseOrderCreate, SupplierCreate
from app.services.inventory_service import apply_stock_delta


def list_suppliers(db: Session, store_id: str) -> list[dict]:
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


def get_reorder_suggestions(db: Session, store_id: str) -> list[dict]:
    low_products = list(
        db.scalars(
            select(Product)
            .options(joinedload(Product.preferred_supplier))
            .where(
                Product.store_id == store_id,
                Product.is_active.is_(True),
                Product.stock_quantity <= Product.min_stock_level,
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


def list_purchase_orders(db: Session, store_id: str) -> list[dict]:
    pos = list(
        db.scalars(
            select(PurchaseOrder)
            .options(
                joinedload(PurchaseOrder.supplier),
                joinedload(PurchaseOrder.items).joinedload(PurchaseOrderItem.product),
            )
            .where(PurchaseOrder.store_id == store_id)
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
    count = db.scalar(select(func.count()).select_from(PurchaseOrder)) or 0
    po_number = f"PO-{now.strftime('%Y')}-{count + 1:04d}"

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
        contact = supplier.contact_person or supplier.name
        po.draft_message = (
            f"Namaste {contact} ji, Sharma General Store se bol rahe hain. "
            f"Kripya yeh order bhej dijiye: {', '.join(item_descriptions)}."
        )

    db.commit()
    return [x for x in list_purchase_orders(db, store_id) if x["id"] == po.id][0]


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

    now = datetime.now(timezone.utc)
    if new_status in {"approved", "sent"} and not po.approved_at:
        po.approved_at = now
    if new_status == "received" and po.status != "received":
        po.received_at = now
        for item in po.items:
            prod = db.scalar(select(Product).where(Product.id == item.product_id))
            if prod:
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
