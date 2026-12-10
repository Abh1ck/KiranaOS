from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import random
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models import (
    AuditLog,
    CallLog,
    Category,
    Communication,
    Conversation,
    ConversationMessage,
    Customer,
    CustomerMemory,
    CustomerPreference,
    InventoryMovement,
    Invoice,
    Order,
    OrderItem,
    Payment,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    Reminder,
    Store,
    Supplier,
    SupplierProduct,
    User,
)


def seed_database(db: Session, force: bool = False) -> dict:
    existing_store = db.scalar(select(Store).where(Store.id == settings.default_store_id))
    if existing_store and not force:
        return {"seeded": False, "message": "Database already seeded"}

    now = datetime.now(timezone.utc)
    today = date.today()
    rng = random.Random(20261210)

    store = Store(
        id=settings.default_store_id,
        name="Sharma General Store",
        owner_name="Rajesh Sharma",
        phone="+91 98204 11290",
        email="sharma.kirana@example.in",
        address="Shop 14, Sector 7 Market, Indiranagar, Bengaluru 560038",
        gstin="29AABCS1429B1Z5",
        currency="INR",
        preferred_language="hinglish",
        settings_json={
            "ollama_model": settings.ollama_model,
            "email_provider": settings.email_provider,
            "telephony_provider": settings.telephony_provider,
            "low_stock_alerts": True,
            "daily_summary_email": True,
            "auto_backup": True,
        },
    )
    db.add(store)
    db.flush()

    db.add(
        User(
            store_id=store.id,
            name="Rajesh Sharma",
            email="rajesh@sharmakirana.in",
            phone="+91 98204 11290",
            role="owner",
            hashed_password="demo-local-owner-hash",
            is_active=True,
        )
    )

    cat_names = [
        ("Dairy", "Milk, curd, paneer, butter"),
        ("Instant Food", "Noodles, ready-to-cook"),
        ("Staples", "Atta, dal, rice, oil, salt, sugar"),
        ("Snacks", "Biscuits, namkeen, chips"),
        ("Bakery & Dairy", "Bread, rusks, cakes"),
        ("Beverages", "Tea, coffee, juices"),
        ("Household", "Detergents, soaps, cleaners"),
    ]
    categories: dict[str, Category] = {}
    for name, desc in cat_names:
        c = Category(store_id=store.id, name=name, description=desc)
        db.add(c)
        categories[name] = c
    db.flush()

    suppliers_data = [
        ("sup-1", "Kaveri Dairy Distributors", "Mahesh Gowda", "+91 98450 22108", "orders@kaveridairy.in", 1),
        ("sup-2", "Metro FMCG Wholesale", "Suresh Agarwal", "+91 98451 87412", "dispatch@metrofmcg.in", 2),
        ("sup-3", "Annapurna Grain Mills", "Prakash Kulkarni", "+91 99001 44519", "supply@annapurnamills.in", 3),
        ("sup-4", "Swadeshi Home & Care", "Deepak Jain", "+91 97310 66120", "care@swadeshihome.in", 2),
    ]
    suppliers: dict[str, Supplier] = {}
    for sid, name, contact, phone, email, lead in suppliers_data:
        sup = Supplier(
            id=sid,
            store_id=store.id,
            name=name,
            contact_person=contact,
            phone=phone,
            email=email,
            address="APMC Wholesale Yard, Bengaluru",
            lead_time_days=lead,
        )
        db.add(sup)
        suppliers[sid] = sup
    db.flush()

    # (id, sku, name, cat, unit, buy, sell, tax, stock, min_stock, exp_days, sup_id, aliases)
    products_spec = [
        ("prod-1", "KIR-MAG-70", "Maggi 2-Minute Noodles 70g", "Instant Food", "pcs", 11.50, 14.00, 12.0, 48, 20, 180, "sup-2", ["maggi", "noodles", "मैगी"]),
        ("prod-2", "KIR-AML-1L", "Amul Taaza Toned Milk 1L", "Dairy", "litre", 50.00, 54.00, 0.0, 6, 15, 3, "sup-1", ["amul milk", "doodh", "milk", "दूध", "ಹಾಲು"]),
        ("prod-3", "KIR-ASH-5K", "Aashirvaad Shudh Chakki Atta 5kg", "Staples", "pack", 218.00, 245.00, 0.0, 8, 10, 100, "sup-3", ["atta", "aashirvaad", "wheat flour", "आटा"]),
        ("prod-4", "KIR-PAR-80", "Parle-G Gold Biscuits 80g", "Snacks", "pcs", 8.00, 10.00, 18.0, 62, 24, 150, "sup-2", ["parle g", "biscuit", "parle"]),
        ("prod-5", "KIR-TAT-1K", "Tata Salt Iodized 1kg", "Staples", "pack", 23.00, 28.00, 0.0, 34, 12, None, "sup-2", ["salt", "namak", "नमक"]),
        ("prod-6", "KIR-BRD-40", "Britannia 100% Whole Wheat Bread", "Bakery & Dairy", "pack", 41.00, 48.00, 0.0, 19, 8, 2, "sup-1", ["bread", "britannia bread"]),
        ("prod-7", "KIR-RED-250", "Brooke Bond Red Label Tea 250g", "Beverages", "pack", 122.00, 140.00, 5.0, 4, 10, 260, "sup-2", ["chai", "tea", "red label", "चाय"]),
        ("prod-8", "KIR-TUR-1K", "Toor Dal Unpolished 1kg", "Staples", "kg", 142.00, 165.00, 0.0, 22, 10, 140, "sup-3", ["dal", "toor dal", "arhar dal", "दाल"]),
        ("prod-9", "KIR-CUR-400", "Amul Masti Dahi 400g", "Dairy", "cup", 30.00, 35.00, 0.0, 5, 12, 4, "sup-1", ["dahi", "curd", "दही"]),
        ("prod-10", "KIR-SUN-1L", "Sunfeast Sunflower Cooking Oil 1L", "Staples", "litre", 132.00, 152.00, 5.0, 16, 8, 240, "sup-2", ["oil", "tel", "तेल"]),
        ("prod-11", "KIR-BAS-1K", "India Gate Basmati Rice 1kg", "Staples", "kg", 92.00, 110.00, 0.0, 25, 10, 300, "sup-3", ["rice", "chawal", "basmati", "चावल"]),
        ("prod-12", "KIR-BUT-100", "Amul Pasteurised Butter 100g", "Dairy", "pack", 50.00, 56.00, 12.0, 14, 8, 45, "sup-1", ["butter", "makkhan"]),
        ("prod-13", "KIR-SUG-1K", "Madhur Pure Sugar 1kg", "Staples", "kg", 42.00, 48.00, 0.0, 30, 12, None, "sup-3", ["sugar", "chini", "चीनी"]),
        ("prod-14", "KIR-SRF-1K", "Surf Excel Easy Wash 1kg", "Household", "pack", 118.00, 136.00, 18.0, 18, 6, None, "sup-4", ["surf", "detergent", "washing powder"]),
        ("prod-15", "KIR-COF-50", "Nescafe Classic Coffee 50g", "Beverages", "jar", 154.00, 178.00, 18.0, 11, 5, 320, "sup-2", ["coffee", "nescafe"]),
        ("prod-16", "KIR-HAL-200", "Haldiram Aloo Bhujia 200g", "Snacks", "pack", 46.00, 55.00, 12.0, 21, 10, 120, "sup-2", ["bhujia", "namkeen", "haldiram"]),
    ]

    products: dict[str, Product] = {}
    for (
        pid, sku, name, cat_name, unit, buy, sell, tax, stock, min_stk, exp_days, sup_id, aliases
    ) in products_spec:
        p = Product(
            id=pid,
            store_id=store.id,
            category_id=categories[cat_name].id,
            sku=sku,
            name=name,
            aliases=aliases,
            unit=unit,
            purchase_price=Decimal(f"{buy:.2f}"),
            selling_price=Decimal(f"{sell:.2f}"),
            tax_rate=Decimal(f"{tax:.2f}"),
            stock_quantity=Decimal(f"{stock:.3f}"),
            min_stock_level=Decimal(f"{min_stk:.3f}"),
            expiry_date=(today + timedelta(days=exp_days)) if exp_days is not None else None,
            preferred_supplier_id=sup_id,
            is_active=True,
        )
        db.add(p)
        products[pid] = p
        db.add(
            SupplierProduct(
                store_id=store.id,
                supplier_id=sup_id,
                product_id=pid,
                supplier_sku=f"SUP-{sku}",
                unit_cost=Decimal(f"{buy:.2f}"),
                min_order_qty=Decimal("10.000"),
            )
        )
    db.flush()

    customers_spec = [
        ("cust-1", "Rahul Verma", "+91 98112 45012", "rahul.verma@example.in", "Flat 302, Shanti Residency, Indiranagar", "hinglish", True, True, True, 2500.0),
        ("cust-2", "Priya Nair", "+91 98455 30911", "priya.nair@example.in", "18, 2nd Cross, HAL 2nd Stage", "en", True, False, True, 3000.0),
        ("cust-3", "Manjunath Rao", "+91 97401 77823", "manjunath.rao@example.in", "45, 4th Main, Domlur Layout", "kn", True, True, True, 2000.0),
        ("cust-4", "Sunita Devi", "+91 98860 19234", None, "112, Market Lane, Indiranagar", "hi", True, True, False, 1500.0),
        ("cust-5", "Ananya Kulkarni", "+91 99021 55310", "ananya.k@example.in", "7th Main, Indiranagar", "en", True, False, True, 2500.0),
        ("cust-6", "Vikram Mehta", "+91 98220 71490", "vikram.m@example.in", "24, CMH Road, Indiranagar", "hinglish", True, True, True, 2000.0),
    ]
    customers: dict[str, Customer] = {}
    for cid, name, phone, email, addr, lang, comm_c, call_c, email_c, limit in customers_spec:
        c = Customer(
            id=cid,
            store_id=store.id,
            name=name,
            phone=phone,
            email=email,
            address=addr,
            preferred_language=lang,
            communication_consent=comm_c,
            call_consent=call_c,
            email_consent=email_c,
            credit_limit=Decimal(f"{limit:.2f}"),
            outstanding_balance=Decimal("0.00"),
            total_spent=Decimal("0.00"),
        )
        db.add(c)
        customers[cid] = c
    db.flush()

    # Customer preferences & grounded memories
    db.add_all(
        [
            CustomerPreference(store_id=store.id, customer_id="cust-1", preference_key="Milk preference", preference_value="Amul Taaza 1L blue pack"),
            CustomerPreference(store_id=store.id, customer_id="cust-1", preference_key="Delivery window", preference_value="After 7:00 PM"),
            CustomerPreference(store_id=store.id, customer_id="cust-2", preference_key="Atta pack", preference_value="5kg Aashirvaad Chakki"),
            CustomerPreference(store_id=store.id, customer_id="cust-3", preference_key="Language", preference_value="Kannada voice & receipts"),
            CustomerMemory(store_id=store.id, customer_id="cust-1", memory_type="follow_up", content="Usually settles monthly khata balance via UPI.", source_reference="PAY-HISTORY"),
            CustomerMemory(store_id=store.id, customer_id="cust-2", memory_type="preference", content="Opted out of reminder calls; prefers email invoices.", source_reference="CONSENT-LOG"),
        ]
    )

    # Generate 60 days of internally consistent orders
    ord_seq = 1
    inv_seq = 1
    sold_qty_by_product: dict[str, Decimal] = {pid: Decimal("0") for pid in products}
    popular_pool = ["prod-1", "prod-2", "prod-3", "prod-4", "prod-5", "prod-8", "prod-10", "prod-11", "prod-13", "prod-16"]

    def _create_seeded_order(
        *,
        created_dt: datetime,
        customer: Customer | None,
        line_specs: list[tuple[str, int]],
        payment_method: str,
        is_paid: bool,
        source: str = "pos",
        discount: Decimal = Decimal("0.00"),
    ) -> Order:
        nonlocal ord_seq, inv_seq
        subtotal = Decimal("0.00")
        tax_total = Decimal("0.00")
        items_objs: list[OrderItem] = []

        for pid, qty_int in line_specs:
            p = products[pid]
            qty = Decimal(str(qty_int))
            line_sub = (p.selling_price * qty).quantize(Decimal("0.01"))
            line_tax = ((line_sub * p.tax_rate) / Decimal("100")).quantize(Decimal("0.01"))
            subtotal += line_sub
            tax_total += line_tax
            sold_qty_by_product[pid] += qty
            items_objs.append(
                OrderItem(
                    store_id=store.id,
                    product_id=p.id,
                    product_name_snapshot=p.name,
                    quantity=qty,
                    unit_price=p.selling_price,
                    cost_price_snapshot=p.purchase_price,
                    tax_rate=p.tax_rate,
                    tax_amount=line_tax,
                    line_total=line_sub,
                    created_at=created_dt,
                    updated_at=created_dt,
                )
            )

        grand_total = max(Decimal("0.00"), (subtotal - discount + tax_total).quantize(Decimal("0.01")))
        order_num = f"ORD-{created_dt.strftime('%Y%m%d')}-{ord_seq:04d}"
        inv_num = f"INV-{created_dt.strftime('%Y')}-{inv_seq:04d}"
        ord_seq += 1
        inv_seq += 1

        pay_status = "paid" if is_paid else "pending"
        ord_status = "completed" if is_paid else "confirmed"

        order = Order(
            store_id=store.id,
            order_number=order_num,
            customer_id=customer.id if customer else None,
            status=ord_status,
            payment_status=pay_status,
            payment_method=payment_method,
            source=source,
            subtotal=subtotal,
            discount_amount=discount,
            tax_amount=tax_total,
            total_amount=grand_total,
            confirmed_at=created_dt,
            created_at=created_dt,
            updated_at=created_dt,
        )
        db.add(order)
        db.flush()

        for item in items_objs:
            item.order_id = order.id
            db.add(item)

        invoice = Invoice(
            store_id=store.id,
            order_id=order.id,
            customer_id=customer.id if customer else None,
            invoice_number=inv_num,
            subtotal=subtotal,
            discount_amount=discount,
            tax_amount=tax_total,
            total_amount=grand_total,
            status=pay_status,
            issued_at=created_dt,
            created_at=created_dt,
            updated_at=created_dt,
        )
        db.add(invoice)
        db.flush()

        if is_paid:
            db.add(
                Payment(
                    store_id=store.id,
                    order_id=order.id,
                    invoice_id=invoice.id,
                    customer_id=customer.id if customer else None,
                    amount=grand_total,
                    method=payment_method,
                    status="completed",
                    reference_code=f"SIM-{order_num}",
                    is_simulated=True,
                    paid_at=created_dt,
                    created_at=created_dt,
                    updated_at=created_dt,
                )
            )
        elif customer:
            customer.outstanding_balance += grand_total

        if customer:
            customer.total_spent += grand_total
        return order

    # Historical 60-day paid orders (days 60 down to 1)
    customer_list = list(customers.values())
    for days_ago in range(59, 0, -1):
        day_dt = now - timedelta(days=days_ago)
        is_weekend = day_dt.weekday() in (5, 6)
        orders_today = 3 if is_weekend else 2
        # Slight upward trend in recent 30 days
        if days_ago < 25 and is_weekend:
            orders_today = 4

        for slot in range(orders_today):
            order_dt = day_dt.replace(hour=9 + slot * 3, minute=rng.randint(5, 50), second=0, microsecond=0)
            cust = rng.choice(customer_list) if rng.random() < 0.72 else None
            num_items = rng.randint(2, 3)
            chosen = rng.sample(popular_pool, num_items)
            lines = []
            for pid in chosen:
                qty = 2 if (is_weekend and pid in ("prod-1", "prod-2")) else rng.randint(1, 2)
                lines.append((pid, qty))
            method = "upi" if rng.random() < 0.55 else "cash"
            _create_seeded_order(
                created_dt=order_dt,
                customer=cust,
                line_specs=lines,
                payment_method=method,
                is_paid=True,
                source="pos",
            )

    # Specific deterministic unpaid/recent orders for Demo Scenarios & exact ₹450 Rahul balance
    # 1) Rahul Verma exact ₹450 pending credit order (Aashirvaad Atta 245 + Toor Dal 165 + 4x Parle-G 40 = 450, 0% tax on atta/dal, let's use 1x Atta 245 + 1x Dal 165 + 1x Salt 28 + ... wait Parle-G has 18% GST! Let's make exact ₹450 using 0% GST items: 1x Atta 245 + 1x Dal 165 + ... 410 + ... wait 1x Sugar 48 = 458. What about 1x Atta (245) + 1x Dal (165) + 1x Bread (48) = 458; or 2x Rice (220) + 1x Dal (165) + 1x Bread (48)... wait: 1x Atta (245) + 1x Dal (165) + 1x Bread (48) - ₹8 discount = ₹450.00 exact!)
    _create_seeded_order(
        created_dt=now - timedelta(days=1, hours=2),
        customer=customers["cust-1"],
        line_specs=[("prod-3", 1), ("prod-8", 1), ("prod-6", 1)],
        payment_method="credit",
        is_paid=False,
        source="ai_assistant",
        discount=Decimal("8.00"),
    )
    # 2) Manjunath Rao pending credit order (₹680 exact: 4x Red Label 140*4=560 + 28 tax = 588? Better: 4x Dal 165 = 660... wait: 4x Rice (440) + 1x Atta (245) - 5 discount = ₹680)
    _create_seeded_order(
        created_dt=now - timedelta(days=2, hours=3),
        customer=customers["cust-3"],
        line_specs=[("prod-11", 4), ("prod-3", 1)],
        payment_method="credit",
        is_paid=False,
        source="pos",
        discount=Decimal("5.00"),
    )
    # 3) Sunita Devi pending credit order (₹215 exact: 1x Dal 165 + 1x Bread 48 + ... wait 1x Atta 245? 1x Dal 165 + 1x Sugar 48... = 213. Let's do 1x Rice 110 + 1x Bread 48 + 1x Salt 28 + ... = 186; 1x Oil 152 + 7.60 tax + 1x Milk 54 = 213.60. Simple exact ₹215: 1x Dal 165 + 1x Sugar 48 + 1x Salt 28 - 26 discount? No, 1x Rice 110 + 1x Sugar 48 + 1x Bread 48 + 9... let's use 1x Milk (54) + 1x Dal (165) - 4 discount = ₹215.00 exact!)
    _create_seeded_order(
        created_dt=now - timedelta(hours=3),
        customer=customers["cust-4"],
        line_specs=[("prod-2", 1), ("prod-8", 1)],
        payment_method="credit",
        is_paid=False,
        source="voice",
        discount=Decimal("4.00"),
    )
    # 4) Today's paid order for Priya Nair
    _create_seeded_order(
        created_dt=now - timedelta(hours=1),
        customer=customers["cust-2"],
        line_specs=[("prod-2", 1), ("prod-3", 1), ("prod-1", 2)],
        payment_method="upi",
        is_paid=True,
        source="pos",
    )

    # Consistent stock movements for each product (opening purchase -> total sales -> current stock)
    for pid, p in products.items():
        total_sold = sold_qty_by_product[pid]
        opening = p.stock_quantity + total_sold
        db.add(
            InventoryMovement(
                store_id=store.id,
                product_id=pid,
                movement_type="purchase",
                quantity_delta=opening,
                stock_before=Decimal("0.000"),
                stock_after=opening,
                reference_type="seed",
                reference_id="OPENING-60D",
                note="60-day cumulative stock receipts",
                created_at=now - timedelta(days=60),
                updated_at=now - timedelta(days=60),
            )
        )
        if total_sold > 0:
            db.add(
                InventoryMovement(
                    store_id=store.id,
                    product_id=pid,
                    movement_type="sale",
                    quantity_delta=-total_sold,
                    stock_before=opening,
                    stock_after=p.stock_quantity,
                    reference_type="seed",
                    reference_id="SALES-60D",
                    note="Confirmed order deductions (60 days)",
                    created_at=now - timedelta(minutes=30),
                    updated_at=now - timedelta(minutes=30),
                )
            )

    # Purchase orders
    po1 = PurchaseOrder(
        store_id=store.id,
        po_number="PO-2026-0001",
        supplier_id="sup-1",
        status="draft",
        total_amount=Decimal("1450.00"),
        draft_message="Namaste Mahesh ji, Sharma General Store se bol rahe hain. Kal subah 20L Amul Taaza Milk aur 15 cup Amul Dahi bhej dijiye.",
    )
    db.add(po1)
    db.flush()
    db.add_all(
        [
            PurchaseOrderItem(store_id=store.id, purchase_order_id=po1.id, product_id="prod-2", quantity=Decimal("20"), unit_cost=Decimal("50.00"), line_total=Decimal("1000.00")),
            PurchaseOrderItem(store_id=store.id, purchase_order_id=po1.id, product_id="prod-9", quantity=Decimal("15"), unit_cost=Decimal("30.00"), line_total=Decimal("450.00")),
        ]
    )

    po2 = PurchaseOrder(
        store_id=store.id,
        po_number="PO-2026-0002",
        supplier_id="sup-3",
        status="sent",
        total_amount=Decimal("3270.00"),
        draft_message="Namaste Prakash ji, 15 packs Aashirvaad Atta 5kg bhej dijiye.",
        approved_at=now - timedelta(days=1),
    )
    db.add(po2)
    db.flush()
    db.add(
        PurchaseOrderItem(store_id=store.id, purchase_order_id=po2.id, product_id="prod-3", quantity=Decimal("15"), unit_cost=Decimal("218.00"), line_total=Decimal("3270.00"))
    )

    # Communications, Call Logs, Reminders
    comm1 = Communication(
        store_id=store.id,
        customer_id="cust-1",
        channel="call",
        direction="outbound",
        subject="Payment reminder",
        body="Namaste Rahul ji, Sharma General Store se bol rahe hain. Aapka ₹450 ka pending bill hai.",
        status="simulated",
        provider="simulated",
        consent_verified=True,
        sent_at=now - timedelta(hours=2),
    )
    db.add(comm1)
    db.flush()

    db.add_all(
        [
            CallLog(
                store_id=store.id,
                customer_id="cust-1",
                communication_id=comm1.id,
                phone_number=customers["cust-1"].phone,
                language="hi",
                script=comm1.body,
                transcript=f"AI: {comm1.body}\nRahul: Haan bhaiya, aaj shaam 7 baje UPI kar doonga.",
                duration_seconds=38,
                outcome="promised_payment",
                provider="simulated",
                is_simulated=True,
                consent_verified=True,
                started_at=now - timedelta(hours=2),
            ),
            CallLog(
                store_id=store.id,
                customer_id="cust-3",
                phone_number=customers["cust-3"].phone,
                language="kn",
                script="Namaskara Manjunath avare, Sharma General Store ninda matanadtidivi. Nimma ₹680 bill baki ide.",
                transcript="AI: Nimma ₹680 bill baki ide.\nManjunath: Sari, naale beligge bandu kodtini.",
                duration_seconds=42,
                outcome="answered",
                provider="simulated",
                is_simulated=True,
                consent_verified=True,
                started_at=now - timedelta(days=1, hours=4),
            ),
            Reminder(
                store_id=store.id,
                customer_id="cust-1",
                channel="call",
                scheduled_for=now + timedelta(hours=8),
                message="Follow up on ₹450 pending bill for Rahul Verma.",
                status="scheduled",
            ),
            Reminder(
                store_id=store.id,
                customer_id="cust-3",
                channel="email",
                scheduled_for=now + timedelta(days=1),
                message="Email reminder for ₹680 pending bill for Manjunath Rao.",
                status="scheduled",
            ),
        ]
    )

    # Initial conversation record
    conv = Conversation(
        store_id=store.id,
        title="Morning store operations",
        language="hinglish",
        channel="text",
    )
    db.add(conv)
    db.flush()
    db.add(
        ConversationMessage(
            store_id=store.id,
            conversation_id=conv.id,
            role="assistant",
            content="Namaste Rajesh ji. Sharma General Store ka ledger aur inventory ready hai.",
            detected_language="hinglish",
        )
    )

    db.add(
        AuditLog(
            store_id=store.id,
            actor_type="system",
            action="database.seeded",
            entity_type="store",
            entity_id=store.id,
            details_json={"orders_seeded": ord_seq - 1, "products_seeded": len(products)},
        )
    )
    db.commit()

    return {
        "seeded": True,
        "products": db.scalar(select(func.count(Product.id))),
        "customers": db.scalar(select(func.count(Customer.id))),
        "suppliers": db.scalar(select(func.count(Supplier.id))),
        "orders": db.scalar(select(func.count(Order.id))),
        "invoices": db.scalar(select(func.count(Invoice.id))),
        "payments": db.scalar(select(func.count(Payment.id))),
    }


if __name__ == "__main__":
    with SessionLocal() as session:
        summary = seed_database(session)
        print("Seed summary:", summary)
