from decimal import Decimal
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select

from app.models import (
    Base,
    Customer,
    InventoryMovement,
    Invoice,
    Order,
    Payment,
    Product,
)


def test_all_22_tables_registered():
    expected = {
        "stores",
        "users",
        "categories",
        "products",
        "inventory_movements",
        "customers",
        "customer_preferences",
        "customer_memories",
        "orders",
        "order_items",
        "invoices",
        "payments",
        "suppliers",
        "supplier_products",
        "purchase_orders",
        "purchase_order_items",
        "reminders",
        "communications",
        "call_logs",
        "conversations",
        "conversation_messages",
        "audit_logs",
    }
    assert set(Base.metadata.tables.keys()) == expected


def test_alembic_upgrade_on_fresh_db(tmp_path: Path):
    fresh_db = tmp_path / "migration_check.db"
    alembic_ini = Path(__file__).resolve().parent.parent / "alembic.ini"
    cfg = Config(str(alembic_ini))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{fresh_db}")
    command.upgrade(cfg, "head")

    from sqlalchemy import create_engine

    eng = create_engine(f"sqlite:///{fresh_db}")
    inspector = inspect(eng)
    assert len(inspector.get_table_names()) >= 22
    eng.dispose()


def test_seed_data_internal_consistency(db_session):
    orders = db_session.scalars(select(Order)).all()
    assert len(orders) >= 140

    # Verify every order matches sum of items + tax - discount and matches invoice
    for order in orders:
        items_sub = sum((i.line_total for i in order.items), Decimal("0.00"))
        items_tax = sum((i.tax_amount for i in order.items), Decimal("0.00"))
        assert order.subtotal == items_sub
        assert order.tax_amount == items_tax
        assert order.total_amount == (items_sub - order.discount_amount + items_tax)
        assert order.invoice is not None
        assert order.invoice.total_amount == order.total_amount

    # Verify Rahul Verma exact ₹450 pending balance
    rahul = db_session.scalar(select(Customer).where(Customer.id == "cust-1"))
    assert rahul is not None
    assert rahul.outstanding_balance == Decimal("450.00")

    # Verify Manjunath & Sunita balances match unpaid orders
    manjunath = db_session.scalar(select(Customer).where(Customer.id == "cust-3"))
    sunita = db_session.scalar(select(Customer).where(Customer.id == "cust-4"))
    assert manjunath.outstanding_balance == Decimal("680.00")
    assert sunita.outstanding_balance == Decimal("215.00")

    # Verify inventory ledger reconciles to current stock
    products = db_session.scalars(select(Product)).all()
    for p in products:
        movements = db_session.scalars(
            select(InventoryMovement).where(InventoryMovement.product_id == p.id)
        ).all()
        net = sum((m.quantity_delta for m in movements), Decimal("0.000"))
        assert net == p.stock_quantity


def test_sqlite_persistence_across_restart(tmp_path: Path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.models import Base
    from app.schemas.domain import ProductCreate
    from app.seed import seed_database
    from app.services import inventory_service

    db_file = tmp_path / "persist.db"
    url = f"sqlite:///{db_file}"

    eng1 = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng1)
    S1 = sessionmaker(bind=eng1, autoflush=False, autocommit=False)
    with S1() as s1:
        seed_database(s1)
        inventory_service.create_product(
            s1,
            "store-sharma-01",
            ProductCreate(
                name="MTR Poha 500g",
                sku="KIR-POHA-500",
                category_name="Staples",
                unit="pack",
                purchase_price=36.0,
                selling_price=45.0,
                stock_quantity=10.0,
                min_stock_level=4.0,
            ),
        )
    eng1.dispose()

    # Re-open fresh engine simulating process restart
    eng2 = create_engine(url, connect_args={"check_same_thread": False})
    S2 = sessionmaker(bind=eng2, autoflush=False, autocommit=False)
    with S2() as s2:
        items = inventory_service.list_products(s2, "store-sharma-01", query="MTR Poha")
        assert len(items) == 1
        assert items[0]["stock_quantity"] == 10.0
    eng2.dispose()
