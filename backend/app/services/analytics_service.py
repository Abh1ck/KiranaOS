from collections import defaultdict
from datetime import datetime, timedelta, timezone
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Customer, Order, OrderItem, Product


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def get_dashboard_data(db: Session, store_id: str, period: str = "weekly") -> dict:
    now = datetime.now(timezone.utc)
    if period == "daily":
        days = 1
        prev_days = 1
    elif period == "monthly":
        days = 30
        prev_days = 30
    else:
        days = 7
        prev_days = 7

    start = now - timedelta(days=days)
    prev_start = start - timedelta(days=prev_days)

    current_orders = list(
        db.scalars(
            select(Order)
            .options(joinedload(Order.items), joinedload(Order.customer))
            .where(
                Order.store_id == store_id,
                Order.status != "cancelled",
                Order.created_at >= start,
            )
            .order_by(Order.created_at.desc())
        ).unique().all()
    )
    prev_orders = list(
        db.scalars(
            select(Order).where(
                Order.store_id == store_id,
                Order.status != "cancelled",
                Order.created_at >= prev_start,
                Order.created_at < start,
            )
        ).all()
    )

    revenue = sum(float(o.total_amount) for o in current_orders)
    prev_revenue = sum(float(o.total_amount) for o in prev_orders)
    cogs = sum(
        float(it.cost_price_snapshot) * float(it.quantity)
        for o in current_orders
        for it in o.items
    )
    gross_profit = max(0.0, round(revenue - cogs, 2))
    margin_pct = round((gross_profit / revenue) * 100, 1) if revenue > 0 else 0.0

    rev_delta_pct = (
        round(((revenue - prev_revenue) / prev_revenue) * 100, 1)
        if prev_revenue > 0
        else 0.0
    )
    order_delta = len(current_orders) - len(prev_orders)

    customers = list(db.scalars(select(Customer).where(Customer.store_id == store_id)).all())
    outstanding_total = sum(float(c.outstanding_balance) for c in customers)
    pending_customers = sum(1 for c in customers if float(c.outstanding_balance) > 0)

    # Build time series buckets from actual DB orders
    series: list[dict] = []
    if period == "daily":
        buckets = defaultdict(lambda: {"revenue": 0.0, "orders": 0})
        for o in current_orders:
            lbl = o.created_at.strftime("%H:00")
            buckets[lbl]["revenue"] += float(o.total_amount)
            buckets[lbl]["orders"] += 1
        for lbl in sorted(buckets.keys()):
            series.append({"label": lbl, "revenue": round(buckets[lbl]["revenue"], 2), "orders": buckets[lbl]["orders"]})
    else:
        bucket_days = 7 if period == "weekly" else 30
        day_map = defaultdict(lambda: {"revenue": 0.0, "orders": 0})
        for o in current_orders:
            key = o.created_at.strftime("%d %b")
            day_map[key]["revenue"] += float(o.total_amount)
            day_map[key]["orders"] += 1
        for i in range(bucket_days - 1, -1, -1):
            d = (now - timedelta(days=i)).strftime("%d %b")
            series.append(
                {
                    "label": d,
                    "revenue": round(day_map[d]["revenue"], 2),
                    "orders": day_map[d]["orders"],
                }
            )

    low_stock = list(
        db.scalars(
            select(Product)
            .where(
                Product.store_id == store_id,
                Product.is_active.is_(True),
                Product.stock_quantity <= Product.min_stock_level,
            )
            .order_by(Product.stock_quantity.asc())
            .limit(6)
        ).all()
    )

    top_rows = db.execute(
        select(
            OrderItem.product_name_snapshot,
            func.sum(OrderItem.quantity).label("units"),
            func.sum(OrderItem.line_total).label("rev"),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.store_id == store_id,
            Order.status != "cancelled",
            Order.created_at >= start,
        )
        .group_by(OrderItem.product_name_snapshot)
        .order_by(func.sum(OrderItem.line_total).desc())
        .limit(5)
    ).all()

    recent_orders = list(
        db.scalars(
            select(Order)
            .options(joinedload(Order.customer))
            .where(Order.store_id == store_id)
            .order_by(Order.created_at.desc())
            .limit(5)
        ).all()
    )

    recommendations = []
    if low_stock:
        first = low_stock[0]
        recommendations.append(
            {
                "title": f"Restock {first.name}",
                "detail": f"{float(first.stock_quantity):g} {first.unit} remaining vs minimum {float(first.min_stock_level):g}.",
                "action_label": "Review supplier PO",
                "to": "/suppliers",
            }
        )
    if pending_customers > 0:
        recommendations.append(
            {
                "title": "Follow up on pending khata bills",
                "detail": f"{pending_customers} customers owe ₹{round(outstanding_total):,} total.",
                "action_label": "Open voice & calls",
                "to": "/voice",
            }
        )
    if top_rows:
        recommendations.append(
            {
                "title": f"Top mover: {top_rows[0][0]}",
                "detail": f"Generated ₹{round(float(top_rows[0][2] or 0)):,} in the selected period.",
                "action_label": "Inspect growth insights",
                "to": "/growth",
            }
        )

    return {
        "period": period,
        "kpis": {
            "revenue": round(revenue, 2),
            "prev_revenue": round(prev_revenue, 2),
            "revenue_delta_pct": rev_delta_pct,
            "orders_count": len(current_orders),
            "orders_delta": order_delta,
            "gross_profit_estimate": gross_profit,
            "margin_pct": margin_pct,
            "outstanding_payments": round(outstanding_total, 2),
            "pending_customers_count": pending_customers,
        },
        "sales_series": series,
        "low_stock_products": [
            {
                "id": p.id,
                "name": p.name,
                "unit": p.unit,
                "stock_quantity": float(p.stock_quantity),
                "min_stock_level": float(p.min_stock_level),
            }
            for p in low_stock
        ],
        "top_products": [
            {
                "name": r[0],
                "units": float(r[1] or 0),
                "revenue": round(float(r[2] or 0), 2),
            }
            for r in top_rows
        ],
        "recent_orders": [
            {
                "id": o.id,
                "order_number": o.order_number,
                "customer_name": o.customer.name if o.customer else "Walk-in Customer",
                "total_amount": float(o.total_amount),
                "payment_status": o.payment_status,
                "created_at": o.created_at,
            }
            for o in recent_orders
        ],
        "recommendations": recommendations,
    }


def get_growth_analytics(db: Session, store_id: str) -> dict:
    now = datetime.now(timezone.utc)
    week_start = now - timedelta(days=7)
    prev_week_start = now - timedelta(days=14)
    month_start = now - timedelta(days=30)
    prev_month_start = now - timedelta(days=60)

    orders_60d = list(
        db.scalars(
            select(Order)
            .options(joinedload(Order.items))
            .where(
                Order.store_id == store_id,
                Order.status != "cancelled",
                Order.created_at >= prev_month_start,
            )
        ).unique().all()
    )

    wk_curr = [o for o in orders_60d if _aware(o.created_at) >= week_start]
    wk_prev = [o for o in orders_60d if prev_week_start <= _aware(o.created_at) < week_start]
    mo_curr = [o for o in orders_60d if _aware(o.created_at) >= month_start]
    mo_prev = [o for o in orders_60d if prev_month_start <= _aware(o.created_at) < month_start]

    wk_rev = sum(float(o.total_amount) for o in wk_curr)
    wk_prev_rev = sum(float(o.total_amount) for o in wk_prev)
    mo_rev = sum(float(o.total_amount) for o in mo_curr)
    mo_prev_rev = sum(float(o.total_amount) for o in mo_prev)
    mo_cogs = sum(float(i.cost_price_snapshot) * float(i.quantity) for o in mo_curr for i in o.items)
    mo_profit = max(0.0, round(mo_rev - mo_cogs, 2))

    # Weekly day-by-day comparison (current 7d vs previous 7d)
    weekly_comparison = []
    for i in range(6, -1, -1):
        curr_day = (now - timedelta(days=i)).date()
        prev_day = curr_day - timedelta(days=7)
        c_sum = sum(float(o.total_amount) for o in wk_curr if o.created_at.date() == curr_day)
        p_sum = sum(float(o.total_amount) for o in wk_prev if o.created_at.date() == prev_day)
        weekly_comparison.append(
            {
                "day": curr_day.strftime("%a"),
                "current": round(c_sum, 2),
                "previous": round(p_sum, 2),
            }
        )

    # Product forecasts (weighted 30d velocity, explicitly labelled is_estimate=True)
    products = list(
        db.scalars(
            select(Product).where(Product.store_id == store_id, Product.is_active.is_(True))
        ).all()
    )
    qty_30d: dict[str, float] = defaultdict(float)
    sunday_qty: dict[str, float] = defaultdict(float)
    for o in mo_curr:
        for it in o.items:
            qty_30d[it.product_id] += float(it.quantity)
            if o.created_at.weekday() == 6:
                sunday_qty[it.product_id] += float(it.quantity)

    forecasts = []
    for p in products:
        sold = qty_30d.get(p.id, 0.0)
        daily_rate = sold / 30.0
        est_7d = round(daily_rate * 7, 1)
        est_30d = round(daily_rate * 30, 1)
        sun_share = (sunday_qty.get(p.id, 0.0) / sold) if sold > 0 else 0.0
        if p.stock_quantity <= p.min_stock_level:
            note = "Below minimum threshold; restock recommended"
        elif sun_share > 0.22:
            note = f"Strong Sunday demand ({round(sun_share * 100)}% of monthly volume)"
        elif sold < 3:
            note = "Slow-moving item over the last 30 days"
        else:
            note = "Steady daily movement"
        forecasts.append(
            {
                "product_id": p.id,
                "product_name": p.name,
                "unit": p.unit,
                "current_stock": float(p.stock_quantity),
                "sold_last_30d": round(sold, 1),
                "estimated_7d_demand": est_7d,
                "estimated_30d_demand": est_30d,
                "is_estimate": True,
                "note": note,
            }
        )
    forecasts.sort(key=lambda x: x["sold_last_30d"], reverse=True)

    repeat_customers = len({o.customer_id for o in mo_curr if o.customer_id})
    total_customers = db.scalar(select(func.count(Customer.id)).where(Customer.store_id == store_id)) or 1
    repeat_rate = round((repeat_customers / total_customers) * 100)

    inventory_cost_val = sum(float(p.purchase_price) * float(p.stock_quantity) for p in products)
    inventory_retail_val = sum(float(p.selling_price) * float(p.stock_quantity) for p in products)

    return {
        "weekly_revenue": round(wk_rev, 2),
        "weekly_growth_pct": round(((wk_rev - wk_prev_rev) / wk_prev_rev) * 100, 1) if wk_prev_rev > 0 else 0.0,
        "monthly_revenue": round(mo_rev, 2),
        "monthly_growth_pct": round(((mo_rev - mo_prev_rev) / mo_prev_rev) * 100, 1) if mo_prev_rev > 0 else 0.0,
        "monthly_profit_estimate": mo_profit,
        "repeat_customer_rate": repeat_rate,
        "active_repeat_buyers": repeat_customers,
        "inventory_cost_valuation": round(inventory_cost_val, 2),
        "inventory_retail_valuation": round(inventory_retail_val, 2),
        "weekly_comparison": weekly_comparison,
        "forecasts": forecasts[:10],
        "has_sufficient_history": len(orders_60d) >= 14,
    }
