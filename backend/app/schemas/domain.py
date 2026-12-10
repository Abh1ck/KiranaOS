from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Store & Settings ---
class StoreSettingsOut(BaseModel):
    store_id: str
    store_name: str
    owner_name: str
    phone: str
    email: str | None = None
    address: str | None = None
    gstin: str | None = None
    currency: str = "INR"
    preferred_language: str = "hinglish"
    ollama_model: str = "qwen3.5:4b"
    email_provider: str = "mock"
    telephony_provider: str = "simulated"
    low_stock_alerts: bool = True
    daily_summary_email: bool = True
    auto_backup: bool = True


class StoreSettingsUpdate(BaseModel):
    store_name: str | None = None
    owner_name: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    gstin: str | None = None
    preferred_language: str | None = None
    ollama_model: str | None = None
    email_provider: str | None = None
    telephony_provider: str | None = None
    low_stock_alerts: bool | None = None
    daily_summary_email: bool | None = None
    auto_backup: bool | None = None


# --- Categories & Products ---
class CategoryOut(ORMBase):
    id: str
    name: str
    description: str | None = None


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    sku: str = Field(min_length=1, max_length=60)
    category_name: str = Field(default="Staples", min_length=1, max_length=80)
    unit: str = Field(default="pcs", min_length=1, max_length=30)
    purchase_price: float = Field(ge=0)
    selling_price: float = Field(ge=0)
    tax_rate: float = Field(default=0.0, ge=0, le=100)
    stock_quantity: float = Field(default=0.0, ge=0)
    min_stock_level: float = Field(default=5.0, ge=0)
    expiry_date: date | None = None
    preferred_supplier_id: str | None = None
    aliases: list[str] = Field(default_factory=list)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    sku: str | None = Field(default=None, min_length=1, max_length=60)
    category_name: str | None = None
    unit: str | None = None
    purchase_price: float | None = Field(default=None, ge=0)
    selling_price: float | None = Field(default=None, ge=0)
    tax_rate: float | None = Field(default=None, ge=0, le=100)
    stock_quantity: float | None = Field(default=None, ge=0)
    min_stock_level: float | None = Field(default=None, ge=0)
    expiry_date: date | None = None
    preferred_supplier_id: str | None = None
    aliases: list[str] | None = None


class StockAdjustRequest(BaseModel):
    quantity_delta: float
    movement_type: Literal["sale", "purchase", "adjustment", "return", "damage"] = "adjustment"
    note: str = Field(default="Manual stock adjustment", max_length=255)


class ProductOut(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    unit: str
    purchase_price: float
    selling_price: float
    tax_rate: float
    stock_quantity: float
    min_stock_level: float
    expiry_date: date | None = None
    supplier_id: str | None = None
    supplier_name: str | None = None
    aliases: list[str]
    is_active: bool
    is_low_stock: bool


class StockMovementOut(BaseModel):
    id: str
    product_id: str
    product_name: str
    movement_type: str
    quantity_delta: float
    stock_before: float
    stock_after: float
    reference: str
    note: str
    created_at: datetime


# --- Customers ---
class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    phone: str = Field(min_length=6, max_length=20)
    email: str | None = None
    address: str | None = None
    preferred_language: Literal["en", "hi", "hinglish", "kn"] = "hinglish"
    communication_consent: bool = False
    call_consent: bool = False
    email_consent: bool = False
    credit_limit: float = Field(default=2000.0, ge=0)
    notes: str | None = None


class CustomerUpdate(BaseModel):
    name: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    preferred_language: Literal["en", "hi", "hinglish", "kn"] | None = None
    communication_consent: bool | None = None
    call_consent: bool | None = None
    email_consent: bool | None = None
    credit_limit: float | None = Field(default=None, ge=0)
    notes: str | None = None


class CustomerPreferenceIn(BaseModel):
    preference_key: str = Field(min_length=1, max_length=80)
    preference_value: str = Field(min_length=1, max_length=255)


class CustomerSummaryOut(BaseModel):
    id: str
    name: str
    phone: str
    email: str | None = None
    address: str | None = None
    preferred_language: str
    communication_consent: bool
    call_consent: bool
    email_consent: bool
    credit_limit: float
    outstanding_balance: float
    total_spent: float
    order_count: int
    last_order_at: datetime | None = None


class CustomerDetailOut(CustomerSummaryOut):
    favourite_products: list[dict]
    preferences: list[dict]
    memories: list[dict]
    recent_orders: list[dict]
    payments: list[dict]
    communications: list[dict]
    call_logs: list[dict]


# --- Orders, Billing & Payments ---
class BillLineInput(BaseModel):
    product_id: str
    quantity: float = Field(gt=0)


class BillCalculateRequest(BaseModel):
    items: list[BillLineInput] = Field(min_length=1)
    discount_amount: float = Field(default=0.0, ge=0)


class BillLineCalculated(BaseModel):
    product_id: str
    product_name: str
    unit: str
    quantity: float
    unit_price: float
    tax_rate: float
    tax_amount: float
    line_total: float
    available_stock: float
    is_stock_sufficient: bool


class BillCalculateResponse(BaseModel):
    items: list[BillLineCalculated]
    subtotal: float
    discount_amount: float
    tax_amount: float
    total_amount: float
    all_in_stock: bool


class OrderCreateRequest(BaseModel):
    customer_id: str | None = None
    items: list[BillLineInput] = Field(min_length=1)
    discount_amount: float = Field(default=0.0, ge=0)
    payment_method: Literal["cash", "upi", "credit"] = "upi"
    source: Literal["pos", "ai_assistant", "voice"] = "pos"
    confirm_immediately: bool = True
    idempotency_key: str | None = None
    notes: str | None = None


class OrderStatusUpdate(BaseModel):
    status: Literal["draft", "confirmed", "packed", "completed", "cancelled"]


class PaymentRecordRequest(BaseModel):
    amount: float = Field(gt=0)
    method: Literal["cash", "upi", "credit"] = "upi"
    reference_code: str | None = None
    is_simulated: bool = True


class OrderItemOut(BaseModel):
    product_id: str
    product_name: str
    quantity: float
    unit: str
    unit_price: float
    tax_rate: float
    tax_amount: float
    line_total: float


class OrderOut(BaseModel):
    id: str
    order_number: str
    customer_id: str | None = None
    customer_name: str
    status: str
    payment_status: str
    payment_method: str | None = None
    source: str
    subtotal: float
    discount_amount: float
    tax_amount: float
    total_amount: float
    invoice_id: str | None = None
    invoice_number: str | None = None
    created_at: datetime
    items: list[OrderItemOut]


class PaymentOut(BaseModel):
    id: str
    order_id: str
    invoice_id: str | None = None
    customer_id: str | None = None
    amount: float
    method: str
    status: str
    reference_code: str | None = None
    is_simulated: bool
    paid_at: datetime | None = None
    created_at: datetime


# --- Suppliers & Purchase Orders ---
class SupplierCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    contact_person: str | None = None
    phone: str = Field(min_length=6, max_length=20)
    email: str | None = None
    address: str | None = None
    lead_time_days: int = Field(default=2, ge=0)


class PurchaseOrderItemIn(BaseModel):
    product_id: str
    quantity: float = Field(gt=0)


class PurchaseOrderCreate(BaseModel):
    supplier_id: str
    items: list[PurchaseOrderItemIn] = Field(min_length=1)
    draft_message: str | None = None


class PurchaseOrderStatusUpdate(BaseModel):
    status: Literal["draft", "approved", "sent", "received", "cancelled"]


class SupplierOut(BaseModel):
    id: str
    name: str
    contact_person: str | None = None
    phone: str
    email: str | None = None
    address: str | None = None
    lead_time_days: int
    supplied_product_count: int
    pending_orders_count: int
    last_order_date: datetime | None = None


class PurchaseOrderOut(BaseModel):
    id: str
    po_number: str
    supplier_id: str
    supplier_name: str
    status: str
    total_amount: float
    draft_message: str | None = None
    created_at: datetime
    items: list[dict]


# --- Voice, Calls & Reminders ---
class CallInitiateRequest(BaseModel):
    customer_id: str
    language: Literal["en", "hi", "hinglish", "kn"] = "hi"
    script: str | None = None
    approved: bool = False


class ReminderCreateRequest(BaseModel):
    customer_id: str
    channel: Literal["call", "email", "in_app"] = "call"
    scheduled_for: datetime
    message: str | None = None
