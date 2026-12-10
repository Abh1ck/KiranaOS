# KiranaOS — REST & WebSocket API Documentation (Planned)

**Base URL:** `http://127.0.0.1:8000/api/v1`  
**Interactive Docs (FastAPI):** `http://127.0.0.1:8000/docs`

---

## Health & System
- `GET /health` — Backend DB status, Ollama reachability & active model, MCP server statuses.
- `GET /mcp/status` — Live connection status and discovered tool counts for all 6 MCP servers.

## Dashboard & Analytics
- `GET /dashboard?period=daily|weekly|monthly` — KPIs, sales series, recent orders, low stock, top products, customer activity, AI insights.
- `GET /analytics/growth?period=daily|weekly|monthly` — Period comparisons, top/slow products, profit summary, inventory valuation.
- `GET /analytics/forecast?horizon=7|30&product_id=...` — Demand forecast (explicit `is_estimate: true` + confidence/data sufficiency note).

## AI Assistant & Conversations
- `GET /conversations` — List saved assistant conversations.
- `POST /conversations` — Create new conversation.
- `GET /conversations/{id}` — Load full message history + tool execution metadata.
- `POST /assistant/chat` — Send text message -> Orchestrator -> MCP tools -> response (with optional `pending_confirmation`).
- `POST /assistant/confirmations/{message_id}` — Approve or reject a pending action (`approve` / `reject`), executing the gated MCP tool(s) and logging audit trail.
- `WS /ws/assistant/{conversation_id}` — Real-time streaming status (detecting language, running MCP tools, final reply).

## Orders & Billing / POS
- `GET /orders` — Filter by status, payment status, search query, date range.
- `GET /orders/{id}` — Order detail + line items + invoice + payments.
- `POST /orders/calculate` — Deterministic backend bill preview (cart items + discount).
- `POST /orders` — Create & confirm POS/manual order (atomic stock deduction + invoice).
- `PATCH /orders/{id}/status` — Update order status.
- `POST /orders/{id}/invoice` — Generate PDF invoice.
- `GET /invoices/{id}/pdf` — Download generated ReportLab PDF invoice.
- `POST /invoices/{id}/email` — Send invoice email (checks consent + confirmation).
- `POST /orders/{id}/payments` — Record cash/UPI/credit payment + simulated verification.
- `GET /billing/outstanding` — All unpaid/pending/partial bills.

## Inventory
- `GET /products` — Catalogue with search, category filter, low-stock & expiring filters.
- `POST /products` — Add product.
- `PATCH /products/{id}` — Update product.
- `DELETE /products/{id}` — Delete/deactivate product.
- `POST /products/{id}/stock` — Adjust stock with movement reason.
- `GET /inventory/movements` — Stock movement ledger.
- `GET /categories` — Product categories.

## Customers
- `GET /customers` — Search & list customers.
- `POST /customers` — Create customer.
- `GET /customers/{id}` — Full profile, preferences, memories, favourites, orders, payments, communications.
- `PATCH /customers/{id}` — Update profile & consent flags.
- `POST /customers/{id}/preferences` — Save customer preference.

## Suppliers & Purchase Orders
- `GET /suppliers` — Supplier directory.
- `POST /suppliers` — Add supplier.
- `PATCH /suppliers/{id}` — Update supplier.
- `GET /suppliers/reorder-suggestions` — Stock/demand-based reorder recommendations.
- `GET /purchase-orders` — List POs.
- `POST /purchase-orders` — Create draft PO & message.
- `POST /purchase-orders/{id}/approve-send` — Merchant-approved send.
- `PATCH /purchase-orders/{id}/status` — Mark received (updates inventory).

## Voice, Calls & Reminders
- `POST /voice/transcribe` — Speech-to-text adapter endpoint (with browser/text fallback).
- `POST /voice/speak` — Text-to-speech adapter endpoint.
- `GET /calls` — Call logs with scripts, transcripts, outcomes, simulation flags.
- `POST /calls/initiate` — Consent-checked, approval-gated outbound call (simulated or configured provider).
- `GET /reminders` — Scheduled reminders.
- `POST /reminders` — Schedule reminder via APScheduler.

## Reports & Settings
- `GET /reports/summary?type=daily|weekly|monthly|sales|products|inventory|payments` — Structured report data.
- `GET /reports/export/pdf?type=...` — Download ReportLab PDF report.
- `GET /settings` — Store profile, preferences, AI model, email/telephony adapter status.
- `PATCH /settings` — Update store profile & configuration.
- `POST /settings/backup` — Export SQLite backup snapshot.
