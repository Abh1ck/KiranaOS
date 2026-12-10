# 🏪 KiranaOS
### Your Entire Shop. One Intelligent Assistant.

KiranaOS is an AI-powered, MCP-driven retail management platform designed for neighbourhood kirana stores. It brings everyday store operations—including inventory, billing, customers, suppliers, communication, and business insights—into one unified workspace.

The project combines a modern React frontend, a FastAPI backend, database-backed business logic, and modular Model Context Protocol (MCP) servers. Its goal is to make retail operations easier to manage while keeping important actions structured, verifiable, and approval-controlled.

> **Project status:** Active development. Some integrations and agentic workflows are still in progress. The screenshots below show the current application interface; simulated integrations are labelled accordingly.

---

## 📸 Application Preview

### Store Dashboard
The store overview brings key operational metrics into one place, including revenue, orders, estimated gross profit, outstanding payments, revenue trends, and low-stock alerts.

![KiranaOS Store Dashboard](assets/screenshots/01-dashboard.png)

### AI Assistant
The assistant interface is designed for multilingual operational requests. The example below shows a proposed customer order with a review and approval step before execution.

![KiranaOS AI Assistant](assets/screenshots/02-ai-assistant.png)

### Voice & Calls
The communication workspace includes voice capture, speech transcription, payment-reminder preparation, call history, transcripts, and scheduled reminders. The screenshot shows **simulated mode**; real outbound calling requires a configured telephony provider.

![KiranaOS Voice and Calls](assets/screenshots/03-voice-calls.png)

### Growth Insights
The insights workspace presents historical sales comparisons, revenue and profit estimates, repeat-customer metrics, inventory valuation, and demand estimates. Forecasts are estimates, not guaranteed outcomes.

![KiranaOS Growth Insights](assets/screenshots/04-growth-insights.png)

---

## 🚀 The Problem

Neighbourhood retailers often manage day-to-day operations using paper registers, spreadsheets, or disconnected applications. This can make it difficult to:

- Track stock levels, expiry dates, and low-stock products.
- Create bills and follow payment status.
- Maintain customer purchase history and credit balances.
- Coordinate supplier information and purchase orders.
- Follow up with customers while respecting consent.
- Understand sales patterns and plan inventory.

KiranaOS aims to bring these workflows together in a single system.

## 💡 Core Capabilities

### Inventory Management
- Product and stock management.
- Product search and stock visibility.
- Low-stock and expiry monitoring.
- Stock movement and inventory summaries.

### Billing & Point of Sale
- Order and bill management.
- Backend-calculated totals.
- Invoice generation.
- Payment tracking across supported payment methods.
- Outstanding balance visibility.

### Customer Management
- Customer profiles and search.
- Order history.
- Customer preferences.
- Outstanding balance tracking.
- Communication consent preferences.

### Supplier Management
- Supplier records.
- Supplier-product relationships.
- Reorder suggestions.
- Purchase order workflows and status tracking.

### Communication Management
- Multilingual voice capture and text fallback.
- Payment-reminder preparation.
- Communication history and transcripts.
- Consent checks and merchant approval workflows.
- Simulated communication adapter for development.

### Growth Insights
- Historical sales comparisons.
- Revenue and profit estimates.
- Repeat-customer metrics.
- Inventory valuation.
- Clearly labelled demand estimates.

---

## 🧠 Model Context Protocol (MCP)

KiranaOS uses the Model Context Protocol to expose business operations as structured tools. This allows an MCP-compatible client or agent to discover and invoke capabilities through defined schemas rather than relying on unstructured database access.

### MCP server plan

| MCP server | Planned tools | Responsibility |
|---|---:|---|
| Inventory | 11 | Products, stock, and expiry |
| Billing | 9 | Orders, invoices, and payments |
| Customer | 9 | Customer profiles and history |
| Supplier | 9 | Suppliers and purchase orders |
| Communication | 9 | Consent-aware communication workflows |
| Analytics | 11 | Business intelligence |

**Planned total: 58 tools across 6 MCP servers.**

Based on the latest development progress, the Inventory, Billing, Customer, Supplier, and Communication servers account for **47 implemented tools**. Analytics MCP and the remaining integration work are still in development. Update this status as implementation progresses.

### How a tool call is handled

1. An MCP client discovers an available tool and its input schema.
2. The caller submits structured arguments.
3. Inputs are validated.
4. Store context is resolved by the backend.
5. Shared business logic performs the operation.
6. Database changes are handled through controlled sessions and transactions.
7. A structured result or error is returned to the caller.

---

## 🏗️ Architecture

```text
                 KIRANAOS
                    |
          React + Vite Frontend
                    |
              FastAPI Backend
                    |
       +------------+-------------+
       |            |             |
     REST API   Business Logic  WebSocket
       |            |
       +------------+-------------+
                    |
             MCP Integration
                    |
           Official Python MCP SDK
                    |
       +------------+-------------+
       |            |             |
   Inventory     Billing       Customer
       |            |             |
   Supplier   Communication   Analytics*
                    |
             SQLAlchemy ORM
                    |
            SQLite / PostgreSQL

       * Analytics MCP is in development.
```

The AI assistant and agent orchestration layer are being developed alongside the MCP integration. The UI may display model and phase information; do not assume every planned orchestration workflow is production-ready.

---

## 🛡️ Safety & Reliability

- **Trusted store context:** Store identity is resolved server-side rather than trusting arbitrary caller-supplied tenant identifiers.
- **Input validation:** Tool arguments are validated before business operations.
- **Approval gates:** Sensitive operations can require explicit merchant approval.
- **Customer consent:** Communication workflows check consent before proceeding.
- **Backend-authoritative calculations:** Billing totals are calculated by backend business logic.
- **Controlled database access:** Database sessions and transactions are managed by the backend.
- **Simulated integrations:** External communication is clearly identified as simulated when no real provider is configured.

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| MCP | Official Python MCP SDK |
| Database | SQLite; PostgreSQL-compatible configuration |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Migrations | Alembic |
| Testing | Pytest, Vitest, React Testing Library |
| AI integration | Ollama / Qwen model integration (development status applies) |
| PDF generation | ReportLab |

---

## 📂 Repository Structure

```text
KiranaOS/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── adapters/
│   │   ├── mcp_servers/
│   │   ├── mcp_client/
│   │   ├── ai/
│   │   └── main.py
│   ├── tests/
│   ├── requirements.txt
│   └── alembic/
├── frontend/
│   └── src/
├── assets/
│   └── screenshots/
├── .env.example
├── ARCHITECTURE.md
├── CURRENT_STATE.md
├── MCP_TOOLS.md
├── PROJECT_PROGRESS.md
├── SETUP.md
├── TESTING.md
└── README.md
```

*This is a high-level view; exact filenames may vary as the project evolves.*

---

## ⚙️ Getting Started

### Prerequisites

- Python 3.13 (or the version specified by the project configuration).
- Node.js and npm.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/Abh1ck/KiranaOS.git
cd KiranaOS
```

### 2. Configure the backend

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env
```

Configure the required values in `.env` according to `.env.example` and `SETUP.md`.

### 3. Initialize the database

Run the migration and seed commands documented by the current backend setup. For example, if the corresponding Alembic configuration and seed module are present:

```powershell
alembic upgrade head
python -m app.seed
```

### 4. Start the backend

```powershell
uvicorn app.main:app --reload --port 8000
```

API base URL: `http://localhost:8000`  
Interactive API documentation: `http://localhost:8000/docs`

### 5. Start the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Vite commonly serves the development app at `http://localhost:5173`; use the URL printed by the command if it differs.

For exact environment variables, database setup, and platform-specific instructions, refer to `SETUP.md`.

---

## 🧪 Testing

### Backend

```powershell
cd backend
python -m pytest
```

### Frontend

```powershell
cd frontend
npm test
```

Use the scripts defined in each package/configuration file if the command names differ. See `TESTING.md` for project-specific test instructions.

---

## 🗺️ Roadmap

- [x] React frontend and core workspace screens.
- [x] FastAPI backend foundation.
- [x] Database-backed business operations.
- [x] Inventory MCP server.
- [x] Billing MCP server.
- [x] Customer MCP server.
- [x] Supplier MCP server.
- [x] Communication MCP server.
- [ ] Analytics MCP server.
- [ ] Complete central MCP client integration.
- [ ] Complete end-to-end agent orchestration.
- [ ] Real telephony provider integration.
- [ ] Broader end-to-end and production-readiness testing.

---

## 🤝 Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Run the relevant tests.
5. Open a pull request with a clear description.

---

## 👨‍💻 Developer

**Abhishek Kumar**  
Computer Science & Engineering

- GitHub: [@Abh1ck](https://github.com/Abh1ck)
- Repository: [KiranaOS](https://github.com/Abh1ck/KiranaOS)

---

## 📄 License

No license has been specified in this repository yet. Unless a license is added, the project should be treated as proprietary and reuse is not automatically permitted.

---

<p align="center">

**KiranaOS — Your Entire Shop. One Intelligent Assistant.**

*Making neighbourhood retail operations simpler, smarter, and more connected.*

</p>
