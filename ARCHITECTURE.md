# KiranaOS — System Architecture

> **Tagline:** Your entire shop. One intelligent assistant.

---

## 1. Architectural Overview

KiranaOS is a local-first, multi-modular SaaS platform designed for Indian neighbourhood kirana stores. It pairs a calm, light-mode operational React dashboard with a FastAPI backend, a central single-model AI orchestrator powered by Ollama, and six dedicated MCP (Model Context Protocol) servers implemented with the official Python MCP SDK.

**Core Design Principle:** AI is an execution layer, not a cosmetic chat widget. Every AI-initiated action runs through validated MCP tool calls backed by deterministic backend calculations, database transactions, consent checks, and explicit merchant approval gates.

```
+-------------------------------------------------------------------------+
|                        FRONTEND (React + Vite + TS)                     |
|  11 Modules: Dashboard | AI Assistant | Orders | Inventory | Customers  |
|  Billing & POS | Voice & Calls | Suppliers | Growth | Reports | Settings|
+------------------------------------+------------------------------------+
                                     | REST (JSON) + WebSockets (Chat/Voice)
                                     v
+-------------------------------------------------------------------------+
|                        BACKEND API (FastAPI)                            |
|  - Auth & Store Context Middleware (store_id isolation)                 |
|  - REST Routers (/api/v1/*) & WebSocket Endpoints (/ws/*)               |
|  - APScheduler (Scheduled payment reminders & low-stock checks)         |
|  - Adapters: ReportLab PDF | SMTP/Resend/Mock | Telephony | STT/TTS     |
+------------------+-------------------------------------+----------------+
                   |                                     |
                   v                                     v
+--------------------------------------+   +------------------------------+
|     CENTRAL AI ORCHESTRATOR          |   |   MCP CLIENT POOL            |
|  - Language Detect (EN/HI/Hinglish/KN)|   |   (Official MCP Python SDK)  |
|  - Intent & Workflow Router          |<->|   Maintains stdio sessions   |
|  - Single Configurable Local LLM     |   |   to all 6 MCP servers       |
|    (Ollama: qwen3.5:4b default)      |   +--------------+---------------+
|  - Confirmation & Clarification Gate |                  |
+--------------------------------------+                  | MCP Protocol (stdio)
                                                          v
  +------------+ +-----------+ +-----------+ +------------+ +-------------+ +------------+
  | Inventory  | |  Billing  | | Customer  | |  Supplier  | |Communication| | Analytics  |
  | MCP Server | | MCP Server| | MCP Server| | MCP Server | | MCP Server  | | MCP Server |
  | (11 tools) | | (9 tools) | | (9 tools) | | (9 tools)  | |  (9 tools)  | | (11 tools) |
  +-----+------+ +-----+-----+ +-----+-----+ +-----+------+ +------+------+ +-----+------+
        |              |             |             |               |              |
        +--------------+-------------+-------------+---------------+--------------+
                                     | SQLAlchemy 2.0 (WAL mode / Postgres-compatible)
                                     v
                     +-------------------------------+
                     |  DATABASE (SQLite / Postgres) |
                     |  22 Relational Tables + Audit |
                     +-------------------------------+
```

---

## 2. Folder Structure

```
c:\KiranaOS\
├── ARCHITECTURE.md
├── DATABASE_SCHEMA.md
├── MCP_TOOLS.md
├── API_DOCUMENTATION.md
├── SETUP.md
├── TESTING.md
├── PROJECT_PROGRESS.md
├── README.md                          # (Phase 9)
├── .env.example                       # (Phase 2/9)
├── start-dev.ps1                      # (Phase 9)
│
├── frontend/                          # React + TypeScript + Vite + Tailwind + shadcn/ui
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── vitest.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── index.css                  # Design tokens & Inter font setup
│       ├── lib/
│       │   ├── api.ts                 # Typed HTTP & WebSocket client
│       │   ├── format.ts              # INR currency, dates, tabular formatting
│       │   └── utils.ts
│       ├── components/
│       │   ├── layout/                # AppShell, Sidebar, Topbar, PageHeader
│       │   ├── ui/                    # shadcn/ui primitives (Dialog, Drawer, Badge, etc.)
│       │   └── shared/                # KpiCard, DataTable, StatusBadge, ConfirmationPanel,
│       │                              # ChartContainer, EmptyState, LoadingSkeleton, FilterBar
│       ├── pages/
│       │   ├── DashboardPage.tsx
│       │   ├── AssistantPage.tsx
│       │   ├── OrdersPage.tsx
│       │   ├── InventoryPage.tsx
│       │   ├── CustomersPage.tsx
│       │   ├── BillingPosPage.tsx
│       │   ├── VoiceCallsPage.tsx
│       │   ├── SuppliersPage.tsx
│       │   ├── GrowthInsightsPage.tsx
│       │   ├── ReportsPage.tsx
│       │   └── SettingsPage.tsx
│       └── test/                      # Vitest + React Testing Library specs
│
└── backend/                           # Python 3.13 + FastAPI + MCP SDK + SQLAlchemy
    ├── requirements.txt
    ├── alembic.ini
    ├── alembic/
    │   └── versions/
    ├── app/
    │   ├── main.py                    # FastAPI entrypoint, lifespan (MCP pool + scheduler)
    │   ├── config.py                  # Pydantic settings (.env)
    │   ├── database.py                # Engine (SQLite WAL / PostgreSQL URL), SessionLocal
    │   ├── models/                    # SQLAlchemy 2.0 ORM models (22 tables)
    │   ├── schemas/                   # Pydantic request/response schemas
    │   ├── services/                  # Shared deterministic domain logic (used by API & MCP)
    │   ├── adapters/
    │   │   ├── pdf_invoice.py         # ReportLab PDF invoices & business reports
    │   │   ├── email_adapter.py       # SMTP / Resend / Mock outbox
    │   │   ├── telephony_adapter.py   # Simulated call mode + Twilio/Exotel interface
    │   │   ├── voice_adapter.py       # STT/TTS adapters + browser/text fallback
    │   │   ├── payment_adapter.py     # Cash/UPI/Credit + payment sandbox verification
    │   │   └── scheduler.py           # APScheduler reminder runner
    │   ├── mcp_servers/               # 6 official MCP Python SDK servers
    │   │   ├── common.py              # Shared DB session & store_id guard for MCP servers
    │   │   ├── inventory_server.py
    │   │   ├── billing_server.py
    │   │   ├── customer_server.py
    │   │   ├── supplier_server.py
    │   │   ├── communication_server.py
    │   │   └── analytics_server.py
    │   ├── mcp_client/
    │   │   └── manager.py             # Official MCP ClientSession pool + tool discovery
    │   ├── ai/
    │   │   ├── orchestrator.py        # Central 9-step agent loop
    │   │   ├── ollama_client.py       # Local Ollama chat + structured tool calling
    │   │   ├── language.py            # EN / HI / Hinglish / KN detection
    │   │   ├── prompts.py             # Workflow prompts & multilingual guidelines
    │   │   └── workflows.py           # Confirmation state & workflow guards
    │   ├── api/
    │   │   └── v1/                    # Modular FastAPI routers per domain
    │   └── seed.py                    # Realistic Indian kirana seed data generator
    ├── storage/
    │   ├── invoices/                  # Generated PDF invoices
    │   ├── reports/                   # Generated PDF reports
    │   └── outbox/                    # Local mock email/call artifacts
    └── tests/                         # Pytest suites (API, DB, MCP, AI, Scenarios)
```

---

## 3. Core Architectural Decisions

1. **Shared Domain Services (`app/services/`):**  
   Both the FastAPI REST endpoints (e.g., Billing & POS UI) and the 6 MCP servers import the exact same validated service layer for stock mutations, bill calculation, and audit logging. This guarantees zero drift between manual POS clicks and AI-executed MCP tool calls.

2. **Real MCP Protocol Execution:**  
   Each of the 6 MCP servers is a standalone runnable Python module using the official `mcp` SDK (`mcp.server.fastmcp` / `mcp.server.stdio`). The FastAPI backend manages `stdio` client sessions via `MCPClientManager` (`mcp.ClientSession`), discovers tool schemas dynamically, and dispatches validated tool calls through the MCP protocol.

3. **Single Local LLM + Modular Workflows:**  
   One configurable Ollama model (`qwen3.5:4b` default, switchable via Settings / `.env`) powers the central orchestrator. Instead of 6 competing models that would exhaust 16 GB RAM, the orchestrator selects the relevant workflow and subset of MCP tool schemas based on detected intent.

4. **Deterministic Financial & Inventory Safety:**  
   - The LLM never computes subtotals, GST, discounts, or balances. `calculate_bill` and `create_order` compute everything from `products.selling_price` in the DB.
   - Inventory is never deducted on draft/quote; stock only changes inside an atomic DB transaction when an order is confirmed (`update_order_status` -> `confirmed` or POS confirm sale).
   - Sensitive mutations (confirming AI-drafted orders, product substitutions, purchase order sends, outbound emails, outbound calls) pause and return a structured **Confirmation Card** stored in DB (`pending_action`) until the merchant clicks Confirm or replies affirmatively.

5. **SQLite WAL Mode & PostgreSQL Compatibility:**  
   All columns use standard SQLAlchemy types (no SQLite-only syntax in queries). SQLite runs with `PRAGMA journal_mode=WAL` and `PRAGMA foreign_keys=ON` so FastAPI and the 6 MCP subprocesses can read/write safely without lock contention, while switching `DATABASE_URL` to `postgresql+psycopg://...` works seamlessly in production.
