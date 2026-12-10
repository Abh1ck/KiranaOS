# KiranaOS — MCP Servers & Tool Specifications

The six specified MCP servers use the **official MCP Python SDK** (`mcp`) and communicate over `stdio` with the FastAPI `MCPClientManager`. Inventory, Billing, Customer, and Supplier servers are implemented; Communication and Analytics remain. Each tool validates inputs with Pydantic/type schemas, enforces `store_id` isolation, and delegates to database services.

**Total MCP Servers:** 6  
**Total MCP Tools:** 58

---

## 1. Inventory MCP Server (`inventory_server.py` — 11 Tools)

| Tool | Inputs | Output / Behavior | Business Rules |
|---|---|---|---|
| `search_product` | `query`, `category?`, `limit?` | Matches product name, SKU, and multilingual `aliases` | Read-only; store-isolated |
| `get_product_details` | `product_id` | Full product record, supplier info, stock & expiry | Returns not-found cleanly |
| `check_stock` | `product_id` or `query`, `requested_qty?` | Current stock, unit, `is_sufficient`, `is_low_stock` | Never invents stock numbers |
| `add_product` | `name`, `sku`, `unit`, `purchase_price`, `selling_price`, `stock_quantity`, `min_stock_level`, `category_id?`, `expiry_date?`, `aliases?` | Creates product + initial `inventory_movement` | Rejects negative price or stock |
| `update_product` | `product_id`, partial fields | Updates product metadata/prices | Validates positive prices |
| `delete_product` | `product_id` | Soft-deactivates (`is_active=false`) if referenced by orders, else deletes | Preserves historical order integrity |
| `update_stock` | `product_id`, `quantity_delta`, `movement_type`, `note?`, `reference_id?` | Atomically updates stock & logs `inventory_movements` | **Blocks negative inventory** |
| `get_low_stock_products` | `include_out_of_stock?` | Products where `stock_quantity <= min_stock_level` | Triggers low-stock alerts |
| `check_expiry_dates` | `within_days` (default 14) | Products expiring within N days or already expired | Sorted soonest first |
| `find_alternative_products` | `product_id` | Same-category in-stock alternatives | **Suggestion only; never auto-substitutes** |
| `get_inventory_summary` | — | Total SKUs, total stock units, low-stock count, expiring count, stock value | Computed from DB |

---

## 2. Billing MCP Server (`billing_server.py` — 9 Tools)

| Tool | Inputs | Output / Behavior | Business Rules |
|---|---|---|---|
| `calculate_bill` | `items: [{product_id, quantity}]`, `discount_amount?` | Authoritative subtotal, tax, discount, grand total, per-line breakdown + stock check | **Backend-only calculation; never trusts LLM math** |
| `create_order` | `items`, `customer_id?`, `payment_method?`, `discount_amount?`, `source?`, `idempotency_key?`, `confirm_immediately?` | Creates `draft` (or `confirmed` only after merchant approval) order | Idempotent via `idempotency_key`; deducts stock ONLY when confirmed |
| `get_order` | `order_id` or `order_number` | Order header, customer, line items, invoice & payment status | Store-isolated |
| `update_order_status` | `order_id`, `new_status` | Transitions `draft`->`confirmed`->`packed`->`completed`/`cancelled` | Deducts stock on `confirmed`; restores on `cancelled` |
| `generate_invoice` | `order_id` | Creates unique `invoice_number` + ReportLab PDF file | **Prevents duplicate invoice** (1:1 per order) |
| `get_invoice` | `invoice_id` or `invoice_number` or `order_id` | Invoice details + PDF download URL | Read-only |
| `record_payment` | `order_id`, `amount`, `method` (`cash`/`upi`/`credit`), `reference_code?` | Records payment, updates order/invoice status & customer `outstanding_balance` | Distinguishes `paid`, `pending`, `unpaid`, `partial`; never fakes real gateway verification |
| `get_payment_history` | `customer_id?`, `order_id?`, `limit?` | Chronological payment records | Excludes PINs/OTPs |
| `get_outstanding_bills` | `customer_id?` | Unpaid/pending/partial invoices & balances | Computed from DB |

---

## 3. Customer MCP Server (`customer_server.py` — 9 Tools)

| Tool | Inputs | Output / Behavior | Business Rules |
|---|---|---|---|
| `search_customer` | `query` (name or phone) | Matching customer records | Store-isolated; flags ambiguous matches for clarification |
| `create_customer` | `name`, `phone`, `email?`, `preferred_language?`, `communication_consent?`, `call_consent?`, `email_consent?` | Creates persistent customer profile | Unique phone per store |
| `update_customer` | `customer_id`, partial fields | Updates profile & consent flags | Audit-logged |
| `get_customer_profile` | `customer_id` | Profile, consent flags, balance, total spent | Never leaks across customers |
| `get_customer_history` | `customer_id`, `limit?` | Past orders with items and totals | Strictly from DB (`orders` + `order_items`) |
| `get_customer_preferences` | `customer_id` | Stored preferences + grounded `customer_memories` | Never invents memories |
| `save_customer_preference` | `customer_id`, `preference_key`, `preference_value` | Upserts preference | Persistent |
| `get_customer_favourite_products` | `customer_id`, `limit?` | Most frequently purchased items computed from `order_items` | Derived from actual history |
| `get_outstanding_balance` | `customer_id` | Total unpaid credit & pending invoices | Exact DB calculation |

---

## 4. Supplier MCP Server (`supplier_server.py` — 9 Tools)

| Tool | Inputs | Output / Behavior | Business Rules |
|---|---|---|---|
| `get_suppliers` | `query?` | Supplier directory with contact & lead times | Store-isolated |
| `add_supplier` | `name`, `phone`, `contact_person?`, `email?`, `lead_time_days?` | Creates supplier | Validated phone/email |
| `update_supplier` | `supplier_id`, partial fields | Updates supplier record | Validated |
| `get_supplier_products` | `supplier_id` | Products supplied, unit costs, current stock | Read-only |
| `get_reorder_suggestions` | `product_id?` | Calculates suggested reorder qty from `min_stock_level`, current stock, and 14-day sales velocity | Clearly explains calculation |
| `create_purchase_order` | `supplier_id`, `items: [{product_id, quantity}]`, `draft_message?` | Creates `draft` PO with unique `po_number` | **Does NOT send automatically** |
| `get_purchase_orders` | `supplier_id?`, `status?` | Lists draft, approved, sent, received POs | Read-only |
| `draft_reorder_message` | `supplier_id`, `items` | Generates Hindi/English reorder message for merchant review | Approval required before sending |
| `update_purchase_order_status` | `purchase_order_id`, `status` | Updates PO status; on `"received"`, adds incoming stock to `products` & logs `inventory_movements` | Incoming inventory tracking |

---

## 5. Communication MCP Server (`communication_server.py` — 9 Tools)

| Tool | Inputs | Output / Behavior | Business Rules |
|---|---|---|---|
| `draft_email` | `recipient_email`, `subject`, `body`, `customer_id?` | Stores `draft` communication record for approval | Requires approval before sending |
| `send_email` | `communication_id` (or approved payload) | Sends via SMTP / Resend / Mock outbox | **Requires consent + merchant approval**; reports actual provider status |
| `send_invoice_email` | `invoice_id`, `approved?` | Attaches PDF invoice & emails customer | Checks `email_consent` & approval; never claims sent on error |
| `draft_payment_reminder` | `customer_id`, `language?` | Drafts polite reminder with exact `outstanding_balance` | No sensitive data leaked |
| `schedule_payment_reminder` | `customer_id`, `scheduled_for`, `channel`, `message` | Saves `reminders` row & registers APScheduler job | Respects customer consent |
| `get_communication_history` | `customer_id?`, `supplier_id?`, `limit?` | Chronological log of emails, messages, reminders | Audit trail |
| `initiate_call` | `customer_id`, `script`, `language`, `approved?` | Places call via simulated or configured telephony adapter | **Requires `call_consent` + merchant approval** |
| `get_call_status` | `call_log_id` | Current call status, provider, `is_simulated` flag | Honest simulated/live distinction |
| `get_call_transcript` | `call_log_id` | Returns transcript, duration, outcome | Stored in `call_logs` |

---

## 6. Analytics MCP Server (`analytics_server.py` — 11 Tools)

| Tool | Inputs | Output / Behavior | Business Rules |
|---|---|---|---|
| `get_daily_sales` | `date?` (default today) | Revenue, order count, gross profit estimate, payment breakdown | Actual DB records |
| `get_weekly_sales` | `week_offset?` (0=current) | 7-day revenue, orders, daily series | Actual DB records |
| `get_monthly_sales` | `year?`, `month?` | Monthly revenue, orders, profit estimate | Actual DB records |
| `compare_sales_periods` | `period_type` (`week`/`month`), `periods?` (default 2) | Compares current vs previous period with % delta | Never fabricates missing history |
| `get_top_selling_products` | `days?` (default 30), `limit?` | Ranked by units sold & revenue | Derived from confirmed `order_items` |
| `get_slow_moving_products` | `days?` (default 30), `limit?` | In-stock products with lowest sales velocity | Actionable reorder warning |
| `get_profit_summary` | `days?` (default 30) | Revenue, COGS (`cost_price_snapshot`), gross profit & margin % | Labelled as gross profit estimate |
| `get_inventory_valuation` | — | Total cost value & retail value of current stock | Exact DB calculation |
| `forecast_product_demand` | `product_id?`, `horizon_days` (7 or 30) | Weighted moving-average + weekday/weekend adjustment | **Explicitly labelled `is_estimate: true`**; warns if < 14 days data |
| `generate_growth_insights` | `period?` | Structured insights (weekend spikes, low-stock warnings, slow movers) | Grounded in actual SQL metrics |
| `get_customer_purchase_trends` | `days?` (default 30) | Repeat rate, average order value, top credit & cash customers | Aggregated safely |
