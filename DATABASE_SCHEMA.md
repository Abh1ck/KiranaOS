# KiranaOS — Database Schema Design

**Engine:** SQLite (local development with WAL + foreign keys enabled) / PostgreSQL-compatible via SQLAlchemy 2.0 + Alembic migrations.  
**Isolation:** Every business table carries `store_id` referencing `stores.id` to enforce strict store-level data isolation.  
**Auditability:** All tables include `created_at` and `updated_at` UTC timestamps. Sensitive mutations write immutable rows to `audit_logs`.

---

## Entity-Relationship Overview (22 Tables)

```
stores ──< users
  ├──< categories ──< products ──< inventory_movements
  │                      ├──< supplier_products >── suppliers
  │                      └──< purchase_order_items >── purchase_orders >── suppliers
  ├──< customers ──< customer_preferences
  │      ├──< customer_memories
  │      ├──< orders ──< order_items >── products
  │      │      └──< invoices ──< payments
  │      ├──< reminders
  │      ├──< communications
  │      └──< call_logs
  ├──< conversations ──< conversation_messages
  └──< audit_logs
```

---

## Table Specifications

### 1. `stores`
- `id` (PK, UUID/String(36))
- `name` (String(150), not null) — e.g., `"Sharma General Store"`
- `owner_name` (String(120), not null)
- `phone` (String(20), not null)
- `email` (String(150))
- `address` (Text)
- `gstin` (String(20), nullable)
- `logo_url` (String(255), nullable)
- `currency` (String(10), default `"INR"`)
- `preferred_language` (String(20), default `"hinglish"`)
- `settings_json` (JSON) — notification prefs, AI model config, integration flags
- `created_at`, `updated_at` (DateTime)

### 2. `users`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `name` (String(120), not null)
- `email` (String(150), unique, indexed, not null)
- `phone` (String(20))
- `role` (String(30), default `"owner"`) — `owner`, `cashier`, `manager`
- `hashed_password` (String(255), not null)
- `is_active` (Boolean, default true)
- `created_at`, `updated_at`

### 3. `categories`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `name` (String(80), not null) — e.g., Dairy, Staples & Atta, Instant Food, Snacks, Beverages, Personal Care, Household
- `description` (String(255))
- `created_at`, `updated_at`
- **Constraint:** Unique `(store_id, name)`

### 4. `products`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `category_id` (FK -> `categories.id`, indexed)
- `sku` (String(60), indexed, not null)
- `name` (String(160), indexed, not null) — e.g., `"Maggi 2-Minute Noodles 70g"`
- `aliases` (JSON) — e.g., `["maggi", "noodles", "मैगी"]` for multilingual fuzzy matching
- `unit` (String(30), not null) — `"pcs"`, `"litre"`, `"kg"`, `"pack"`
- `purchase_price` (Numeric(10, 2), not null, `>= 0`)
- `selling_price` (Numeric(10, 2), not null, `>= 0`)
- `tax_rate` (Numeric(5, 2), default `0.00`) — GST percentage (0, 5, 12, 18)
- `stock_quantity` (Numeric(10, 3), not null, `>= 0`)
- `min_stock_level` (Numeric(10, 3), not null, default `5`)
- `expiry_date` (Date, nullable, indexed)
- `preferred_supplier_id` (FK -> `suppliers.id`, nullable)
- `is_active` (Boolean, default true)
- `created_at`, `updated_at`
- **Constraints:** Unique `(store_id, sku)`, Check `stock_quantity >= 0`

### 5. `inventory_movements`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `product_id` (FK -> `products.id`, indexed, not null)
- `movement_type` (String(30), not null) — `"sale"`, `"purchase"`, `"adjustment"`, `"return"`, `"damage"`
- `quantity_delta` (Numeric(10, 3), not null)
- `stock_before` (Numeric(10, 3), not null)
- `stock_after` (Numeric(10, 3), not null)
- `reference_type` (String(40), nullable) — `"order"`, `"purchase_order"`, `"manual"`
- `reference_id` (String(36), nullable)
- `note` (String(255))
- `created_at`, `updated_at`

### 6. `customers`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `name` (String(140), indexed, not null)
- `phone` (String(20), indexed, not null)
- `email` (String(150), nullable)
- `address` (Text, nullable)
- `preferred_language` (String(20), default `"hinglish"`) — `en`, `hi`, `hinglish`, `kn`
- `communication_consent` (Boolean, default false, not null)
- `call_consent` (Boolean, default false, not null)
- `email_consent` (Boolean, default false, not null)
- `credit_limit` (Numeric(10, 2), default `2000.00`)
- `outstanding_balance` (Numeric(10, 2), default `0.00`, `>= 0`)
- `total_spent` (Numeric(12, 2), default `0.00`)
- `notes` (Text, nullable)
- `created_at`, `updated_at`
- **Constraint:** Unique `(store_id, phone)`

### 7. `customer_preferences`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `customer_id` (FK -> `customers.id`, indexed, not null)
- `preference_key` (String(80), not null) — e.g., `"milk_brand"`, `"delivery_time"`, `"payment_mode"`
- `preference_value` (String(255), not null)
- `created_at`, `updated_at`
- **Constraint:** Unique `(customer_id, preference_key)`

### 8. `customer_memories`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `customer_id` (FK -> `customers.id`, indexed, not null)
- `memory_type` (String(40), not null) — `"order_note"`, `"preference"`, `"follow_up"`
- `content` (Text, not null)
- `source_reference` (String(80), nullable) — grounded order/conversation ID (prevents fabricated memories)
- `created_at`, `updated_at`

### 9. `orders`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `order_number` (String(40), unique, indexed, not null) — e.g., `"ORD-20261210-0014"`
- `customer_id` (FK -> `customers.id`, indexed, nullable for walk-in)
- `status` (String(30), indexed, not null) — `"draft"`, `"confirmed"`, `"packed"`, `"completed"`, `"cancelled"`
- `payment_status` (String(30), indexed, not null) — `"unpaid"`, `"pending"`, `"paid"`, `"partial"`
- `payment_method` (String(30), nullable) — `"cash"`, `"upi"`, `"credit"`
- `source` (String(30), default `"pos"`) — `"pos"`, `"ai_assistant"`, `"voice"`
- `subtotal` (Numeric(10, 2), not null)
- `discount_amount` (Numeric(10, 2), default `0.00`)
- `tax_amount` (Numeric(10, 2), default `0.00`)
- `total_amount` (Numeric(10, 2), not null)
- `idempotency_key` (String(80), unique, nullable)
- `notes` (Text, nullable)
- `confirmed_at` (DateTime, nullable)
- `created_at`, `updated_at`

### 10. `order_items`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `order_id` (FK -> `orders.id`, indexed, not null)
- `product_id` (FK -> `products.id`, indexed, not null)
- `product_name_snapshot` (String(160), not null)
- `quantity` (Numeric(10, 3), not null, `> 0`)
- `unit_price` (Numeric(10, 2), not null)
- `cost_price_snapshot` (Numeric(10, 2), not null) — enables accurate gross profit analytics
- `tax_rate` (Numeric(5, 2), default `0.00`)
- `tax_amount` (Numeric(10, 2), default `0.00`)
- `line_total` (Numeric(10, 2), not null)
- `created_at`, `updated_at`

### 11. `invoices`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `order_id` (FK -> `orders.id`, unique, not null) — 1:1 prevents duplicate billing
- `customer_id` (FK -> `customers.id`, indexed, nullable)
- `invoice_number` (String(40), unique, indexed, not null) — e.g., `"INV-2026-0042"`
- `subtotal` (Numeric(10, 2), not null)
- `discount_amount` (Numeric(10, 2), default `0.00`)
- `tax_amount` (Numeric(10, 2), default `0.00`)
- `total_amount` (Numeric(10, 2), not null)
- `status` (String(30), not null) — `"unpaid"`, `"pending"`, `"paid"`
- `pdf_path` (String(255), nullable)
- `issued_at` (DateTime, not null)
- `due_date` (Date, nullable)
- `created_at`, `updated_at`

### 12. `payments`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `order_id` (FK -> `orders.id`, indexed, not null)
- `invoice_id` (FK -> `invoices.id`, indexed, nullable)
- `customer_id` (FK -> `customers.id`, indexed, nullable)
- `amount` (Numeric(10, 2), not null, `> 0`)
- `method` (String(30), not null) — `"cash"`, `"upi"`, `"credit"`
- `status` (String(30), not null) — `"completed"`, `"pending"`, `"failed"`
- `reference_code` (String(80), nullable) — UPI transaction ref / simulated ref (no PINs/OTPs)
- `is_simulated` (Boolean, default true)
- `paid_at` (DateTime, nullable)
- `created_at`, `updated_at`

### 13. `suppliers`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `name` (String(150), indexed, not null)
- `contact_person` (String(120))
- `phone` (String(20), not null)
- `email` (String(150), nullable)
- `address` (Text, nullable)
- `lead_time_days` (Integer, default `2`)
- `notes` (Text, nullable)
- `created_at`, `updated_at`

### 14. `supplier_products`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `supplier_id` (FK -> `suppliers.id`, indexed, not null)
- `product_id` (FK -> `products.id`, indexed, not null)
- `supplier_sku` (String(60), nullable)
- `unit_cost` (Numeric(10, 2), not null)
- `min_order_qty` (Numeric(10, 3), default `1`)
- `created_at`, `updated_at`
- **Constraint:** Unique `(supplier_id, product_id)`

### 15. `purchase_orders`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `po_number` (String(40), unique, indexed, not null) — e.g., `"PO-2026-0009"`
- `supplier_id` (FK -> `suppliers.id`, indexed, not null)
- `status` (String(30), not null) — `"draft"`, `"approved"`, `"sent"`, `"received"`, `"cancelled"`
- `total_amount` (Numeric(10, 2), not null)
- `draft_message` (Text, nullable)
- `approved_at` (DateTime, nullable)
- `received_at` (DateTime, nullable)
- `created_at`, `updated_at`

### 16. `purchase_order_items`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `purchase_order_id` (FK -> `purchase_orders.id`, indexed, not null)
- `product_id` (FK -> `products.id`, indexed, not null)
- `quantity` (Numeric(10, 3), not null, `> 0`)
- `unit_cost` (Numeric(10, 2), not null)
- `line_total` (Numeric(10, 2), not null)
- `created_at`, `updated_at`

### 17. `reminders`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `customer_id` (FK -> `customers.id`, indexed, nullable)
- `invoice_id` (FK -> `invoices.id`, indexed, nullable)
- `channel` (String(30), not null) — `"email"`, `"call"`, `"in_app"`
- `scheduled_for` (DateTime, indexed, not null)
- `message` (Text, not null)
- `status` (String(30), indexed, default `"scheduled"`) — `"scheduled"`, `"sent"`, `"cancelled"`, `"failed"`
- `executed_at` (DateTime, nullable)
- `created_at`, `updated_at`

### 18. `communications`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `customer_id` (FK -> `customers.id`, indexed, nullable)
- `supplier_id` (FK -> `suppliers.id`, indexed, nullable)
- `channel` (String(30), not null) — `"email"`, `"message"`, `"call"`
- `direction` (String(20), default `"outbound"`)
- `subject` (String(200), nullable)
- `body` (Text, not null)
- `status` (String(30), not null) — `"draft"`, `"approved"`, `"sent"`, `"simulated"`, `"failed"`
- `provider` (String(40), not null) — `"mock"`, `"smtp"`, `"resend"`, `"telephony_sim"`
- `provider_message_id` (String(120), nullable)
- `consent_verified` (Boolean, default false, not null)
- `sent_at` (DateTime, nullable)
- `created_at`, `updated_at`

### 19. `call_logs`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `customer_id` (FK -> `customers.id`, indexed, nullable)
- `communication_id` (FK -> `communications.id`, nullable)
- `phone_number` (String(20), not null)
- `language` (String(20), default `"hi"`)
- `script` (Text, not null)
- `transcript` (Text, nullable)
- `duration_seconds` (Integer, default `0`)
- `outcome` (String(40), not null) — `"promised_payment"`, `"answered"`, `"no_answer"`, `"simulated"`, `"failed"`
- `provider` (String(40), default `"simulated"`)
- `is_simulated` (Boolean, default true)
- `consent_verified` (Boolean, default false, not null)
- `started_at` (DateTime, nullable)
- `created_at`, `updated_at`

### 20. `conversations`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `title` (String(160), not null)
- `language` (String(20), default `"hinglish"`)
- `channel` (String(20), default `"text"`) — `"text"`, `"voice"`
- `created_at`, `updated_at`

### 21. `conversation_messages`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `conversation_id` (FK -> `conversations.id`, indexed, not null)
- `role` (String(20), not null) — `"user"`, `"assistant"`, `"tool"`
- `content` (Text, not null)
- `detected_language` (String(20), nullable)
- `tool_calls_json` (JSON, nullable) — executed MCP servers/tools & latencies
- `pending_confirmation_json` (JSON, nullable) — structured approval card payload + `status` (`pending`/`approved`/`rejected`)
- `created_at`, `updated_at`

### 22. `audit_logs`
- `id` (PK, String(36))
- `store_id` (FK -> `stores.id`, indexed, not null)
- `actor_type` (String(30), not null) — `"merchant"`, `"ai_orchestrator"`, `"mcp_tool"`, `"scheduler"`
- `actor_id` (String(60), nullable)
- `action` (String(80), indexed, not null) — e.g., `"order.confirmed"`, `"stock.updated"`, `"email.sent"`
- `entity_type` (String(40), not null)
- `entity_id` (String(36), not null)
- `details_json` (JSON)
- `created_at`, `updated_at`
