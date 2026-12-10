# KiranaOS — Project Progress & Master Checklist

**Current Phase:** Phase 3 — MCP Implementation (In Progress: Inventory + Billing + Customer + Supplier MCP Complete)
**Last Updated:** 2026-12-10  
**Target Environment:** Windows 11 Home (Intel Core Ultra 7 155H, Intel Arc iGPU, 16 GB RAM, 512 GB NVMe SSD)

---

## Phase Overview

| Phase | Name | Status | Scope Summary |
|---|---|---|---|
| 0 | Inspect & Plan | Completed | Environment audit, Unslop review, architecture, DB schema, MCP plan, docs |
| 1 | Design & Frontend Foundation | Completed | Design system, app shell, all 11 modules with realistic sample data, Unslop audit |
| 2 | Backend & Database | Completed | FastAPI, SQLite/SQLAlchemy, Alembic, 22 tables, 60-day seed data, CRUD APIs, FE wiring |
| 3 | MCP Implementation | In Progress | Official MCP SDK `1.30.0`; Inventory (`11`) + Billing (`9`) + Customer (`9`) + Supplier (`9`) = `38/58` tools complete |
| 4 | AI Integration | Pending | Ollama + Qwen3.5 4B, central orchestrator, language detection, approvals, chat persistence |
| 5 | Business Workflows | Pending | End-to-end order, billing, PDF invoice, payments, email/reminder, supplier PO flows |
| 6 | Voice & Multilingual | Pending | STT/TTS adapters, Hindi/Hinglish/Kannada/English, voice orders, simulated call mode |
| 7 | Growth Intelligence | Pending | Daily/weekly/monthly comparisons, demand forecasting, labeled recommendations, PDF reports |
| 8 | Integration & QA | Pending | Pytest, Vitest, RTL, MCP tests, 7 demo scenarios, security & responsive checks |
| 9 | Final Delivery | Pending | README, `.env.example`, startup scripts, test report, hackathon demo runbook |

---

## Detailed Implementation Checklist

### Phase 0 — Inspect and Plan
- [x] Inspect workspace (`c:\`) and verify clean project directory (`c:\KiranaOS`)
- [x] Check installed development tools (`node v24.15.0`, `npm 11.12.1`, `git 2.52.0`)
- [x] Identify Python 3.12+ binary (`Python 3.13.7` at `AppData\Local\Programs\Python\Python313\python.exe`; default `python` in PATH is `2.7.11`)
- [x] Check Ollama installation (`0.40.21` installed; service stopped; no models pulled yet)
- [x] Inspect Unslop skill (`C:\Users\abhis\.gemini\config\skills\unslop\SKILL.md`, `tokens.md`, `signs.md`)
- [x] Document architecture (`ARCHITECTURE.md`)
- [x] Document database schema (`DATABASE_SCHEMA.md`)
- [x] Document MCP servers & 58 tools (`MCP_TOOLS.md`)
- [x] Document REST/WebSocket API plan (`API_DOCUMENTATION.md`)
- [x] Document setup & testing plans (`SETUP.md`, `TESTING.md`)
- [x] User approval to proceed to Phase 1

### Phase 1 — Design and Frontend Foundation
- [x] Initialize React + Vite + TypeScript + Tailwind CSS + shadcn/ui + Radix + Lucide + Recharts + React Router in `frontend/`
- [x] Configure design tokens (`#F7F8F7` canvas, `#FFFFFF` cards/sidebar, `#EDF3F0` active nav, `#202824` primary text, `#78827D` secondary text, `#E7EBE8` borders, `#327A68` primary accent, `#547BA6` secondary accent, semantic badges)
- [x] Configure Inter + JetBrains Mono (`tabular-nums` for figures)
- [x] Build reusable primitives: `AppShell` (`Sidebar`, `Topbar`), `PageHeader`, `KpiCard`, `DataTable`, `StatusBadge`, `FilterBar`, `Dialog`, `DrawerContent`, `ToastProvider`, `EmptyState`, `LoadingSkeleton`, `ConfirmationPanel`, `ChartContainer`, `DropdownSelect`
- [x] Build all 11 module pages with realistic kirana sample data:
  - [x] Dashboard (daily/weekly/monthly filter, KPIs, sales chart, recent orders, low stock, top products, customer activity, AI recommendations)
  - [x] AI Assistant (chat history, language selector, mic button, suggested prompts, tool execution trace, confirmation cards)
  - [x] Orders (list, detail drawer, search/filters, status/payment badges)
  - [x] Inventory (catalogue, categories, SKU, cost/sell price, stock, min stock, expiry, supplier, movement history, add/edit/delete)
  - [x] Customers (directory, detail panel, preferred language, purchase history, favourites, balance, payments, communications)
  - [x] Billing & POS (product search, cart, qty controls, discounts, GST/tax, payment method, confirm sale, PDF/email triggers)
  - [x] Voice & Calls (status, languages, mic, transcript, TTS response, call logs, consent banner, provider config, reminder scheduling)
  - [x] Supplier Management (directory, supplied products, POs, reorder suggestions, message drafts, approval gate)
  - [x] Growth Insights (Daily, Weekly, Monthly, Forecasting 7d/30d with explicit estimate badges, AI recommendations)
  - [x] Reports (daily/weekly/monthly/sales/product/inventory/payment reports + PDF export preview)
  - [x] Settings (store profile, logo, address, contact, INR, language, notifications, email, AI model, MCP status, integrations, backup)
- [x] Run Unslop self-audit against `signs.md` and `tokens.md`
- [x] Verify desktop (1440px), tablet responsiveness, `tsc -b && vite build`, and Vitest (`3/3` passing)

### Phase 2 — Backend and Database
- [x] Create Python 3.13 virtual environment (`.venv`) and `backend/requirements.txt`
- [x] Configure FastAPI app, settings (`pydantic-settings`), structured logging, CORS, consistent error handlers
- [x] Implement SQLAlchemy 2.0 models for all 22 tables + constraints + indexes
- [x] Initialize Alembic and generate initial migration (`9c09ba5746b6_initial_schema.py`)
- [x] Build deterministic realistic 60-day seed script (16 products, 6 customers including Rahul with exact ₹450 balance, 4 suppliers, 144 orders/invoices, consistent stock movements)
- [x] Implement modular CRUD, billing/PDF, supplier, analytics, voice/calls, and settings REST APIs + audit logging
- [x] Connect frontend pages to real FastAPI endpoints (`src/lib/api.ts`) and verify persistence across restarts (`12/12` Pytest, `4/4` Vitest)

### Phase 3 — MCP Implementation
- [x] Install and pin official Python MCP SDK (`mcp==1.30.0`) in `backend/requirements.txt`
- [x] Implement `backend/app/mcp_servers/common.py` (stderr-only logging, UTF-8 stdio config, trusted `store_id` context, short-lived DB sessions, safe error envelope)
- [x] Build 6 standalone MCP servers using official `mcp` Python SDK (`FastMCP`):
  - [x] `inventory_server.py` (11 tools) + standalone `stdio` MCP protocol tests (`2/2` passing)
  - [x] `billing_server.py` (9 tools) + standalone `stdio` MCP protocol tests (`2/2` passing)
  - [x] `customer_server.py` (9 tools) + standalone `stdio` MCP protocol tests (`4/4` passing)
  - [x] `supplier_server.py` (9 tools) + standalone `stdio` MCP protocol tests (`3/3` passing)
  - [ ] `communication_server.py` (9 tools)
  - [ ] `analytics_server.py` (11 tools)
- [ ] Write Pytest integration tests invoking the remaining 20 tools via real MCP protocol
- [ ] Implement backend `MCPClientManager` connecting to all 6 server processes + health/status endpoint

### Phase 4 — AI Integration
- [ ] Start Ollama and pull `qwen3.5:4b` (verify structured tool calling)
- [ ] Implement central AI Orchestrator (`backend/app/ai/`):
  - [ ] Language detector (English, Hindi, Hinglish, Kannada)
  - [ ] Intent & workflow router
  - [ ] Dynamic MCP tool schema binding + argument validation
  - [ ] Clarification flow for ambiguous product/customer names
  - [ ] Merchant approval gate (`pending_confirmations` persisted in DB) for orders, substitutions, POs, outbound emails/calls
  - [ ] Conversation & message persistence (`conversations`, `conversation_messages`)
  - [ ] Graceful fallback message when Ollama is offline

### Phase 5 — Business Workflows
- [ ] Order creation -> stock validation -> merchant confirmation -> backend price/tax calculation -> invoice -> stock deduction -> movement log -> audit log
- [ ] ReportLab PDF invoice generation & download endpoint
- [ ] Payment recording (cash, UPI, credit) + simulated payment verification adapter
- [ ] Email adapter (SMTP / Resend / local mock outbox) + invoice email + payment reminder
- [ ] APScheduler recurring & scheduled reminder jobs
- [ ] Supplier reorder calculation + message draft + approval-gated send

### Phase 6 — Voice and Multilingual Capabilities
- [ ] STT adapter (Web Speech API / configurable local Whisper-compatible or mock fallback)
- [ ] TTS adapter (configurable local/browser speech synthesis)
- [ ] Hinglish, Hindi, Kannada, and English prompt/response verification
- [ ] Simulated outbound call adapter + future Twilio/Exotel provider interface + consent enforcement

### Phase 7 — Growth Intelligence
- [ ] Deterministic weekly & monthly sales comparison from real SQLite records
- [ ] Top-selling & slow-moving product rankings, profit summary, inventory valuation
- [ ] 7-day & 30-day demand forecasting (moving average + weekday/weekend weighting when sufficient data exists, honest insufficiency warning otherwise)
- [ ] Grounded AI business recommendations referencing real DB metrics
- [ ] ReportLab PDF business report exports

### Phase 8 — Integration and Quality Assurance
- [ ] Pytest suite (models, APIs, 58 MCP tools, workflows, security/isolation)
- [ ] Vitest + React Testing Library suite (components, key flows, error/empty states)
- [ ] End-to-end verification of all 7 Demo Scenarios
- [ ] Security audit (no invented totals, no negative stock, consent checks, no secret leakage)

### Phase 9 — Final Delivery
- [ ] Finalize `README.md`, `.env.example`, startup scripts (`start-dev.ps1`), and all 7 docs
- [ ] Produce final test report and hackathon demo script

---

## Technical Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Default `python` in PATH is Python 2.7.11 | High — FastAPI/MCP SDK require 3.12+ | Always invoke `Python313\python.exe` to build `.venv`; document in `SETUP.md` and scripts |
| Ollama not running / `qwen3.5:4b` not pulled yet | High — AI orchestrator needs local model | Pull `qwen3.5:4b` in Phase 4; keep model name configurable in `.env`/Settings; handle offline Ollama gracefully |
| 16 GB RAM shared between OS, Vite, FastAPI, 6 MCP processes, and Ollama | Medium — Memory pressure | Keep 1 quantized 4B model loaded; cap `num_ctx`; lightweight stdio MCP servers sharing SQLite WAL mode |
| SQLite concurrent access from 6 MCP servers + FastAPI | Medium — `database is locked` errors | Enable SQLite `PRAGMA journal_mode=WAL` and `busy_timeout=5000`; keep transactions short and atomic |
| Qwen3.5 4B hallucinating prices or skipping confirmation | High — Business/financial integrity | Backend & MCP tools compute all prices/totals deterministically; orchestrator enforces server-side confirmation state before mutating tools execute |
