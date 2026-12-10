from typing import Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import get_store_id
from app.database import get_db
from app.services import analytics_service, billing_service, inventory_service

router = APIRouter(tags=["analytics_reports"])


@router.get("/dashboard")
def get_dashboard(
    period: Literal["daily", "weekly", "monthly"] = Query(default="weekly"),
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return analytics_service.get_dashboard_data(db, store_id, period)


@router.get("/analytics/growth")
def get_growth(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    return analytics_service.get_growth_analytics(db, store_id)


@router.get("/reports/summary")
def get_report_summary(
    report_type: Literal["daily", "weekly", "monthly", "products", "inventory", "payments"] = Query(
        default="weekly"
    ),
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    growth = analytics_service.get_growth_analytics(db, store_id)
    dash = analytics_service.get_dashboard_data(
        db,
        store_id,
        "daily" if report_type == "daily" else ("monthly" if report_type == "monthly" else "weekly"),
    )
    products = inventory_service.list_products(db, store_id)
    orders = billing_service.list_orders(db, store_id, limit=50)
    paid_total = sum(o["total_amount"] for o in orders if o["payment_status"] == "paid")

    return {
        "report_type": report_type,
        "inventory_cost_valuation": growth["inventory_cost_valuation"],
        "inventory_retail_valuation": growth["inventory_retail_valuation"],
        "collected_recent": round(paid_total, 2),
        "outstanding_payments": dash["kpis"]["outstanding_payments"],
        "period_revenue": dash["kpis"]["revenue"],
        "period_orders": dash["kpis"]["orders_count"],
        "products": products[:12],
        "orders": orders[:12],
    }
