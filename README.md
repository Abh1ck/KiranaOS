# 🏪 KiranaOS
### Your Entire Shop. One Intelligent Assistant.

**KiranaOS** is an AI-powered, MCP-driven retail management platform designed for India's neighbourhood kirana stores. It brings inventory, billing, customers, suppliers, orders, and business operations into one unified system, with a foundation for natural-language, agentic AI workflows.

Instead of making shop owners navigate multiple screens for everyday tasks, KiranaOS is designed to let them manage operations through a unified dashboard and, as the AI orchestration layer is completed, interact with their business using natural language.

---

## 🚀 The Problem

Millions of neighbourhood retail stores still depend on manual registers, spreadsheets, disconnected applications, and repetitive administrative work.

This creates everyday challenges:

- **Inventory:** Tracking stock, expiry dates, and low-stock products manually.
- **Billing:** Calculating bills, GST, discounts, and outstanding payments.
- **Customer Management:** Remembering purchase history, preferences, and credit balances.
- **Supplier Management:** Identifying reorder requirements and managing purchase orders.
- **Communication:** Following up on payments and communicating with customers.
- **Business Intelligence:** Understanding sales trends and making informed stock decisions.

KiranaOS aims to bring these operations together in one intelligent, extensible platform.

## 💡 The Solution

KiranaOS combines a modern retail management dashboard, a modular FastAPI backend, a relational database, and dedicated Model Context Protocol (MCP) servers.

Its core architectural principle:

> AI should be an execution layer, not just a chatbot.

Business operations are exposed through structured MCP tools. These tools use validated inputs, trusted store context, shared business logic, and database-backed operations.

Sensitive actions are designed around explicit merchant approval and customer consent rather than allowing an AI model to execute everything autonomously.

## ✨ Key Features

### 1. Inventory Management
- Search and manage products.
- Track available stock and stock movements.
- Identify low-stock products.
- Monitor product expiry dates.
- Find alternative products.
- View inventory summaries and stock valuation.

### 2. Billing & Point of Sale
- Calculate bills using backend-authoritative pricing.
- Create and manage customer orders.
- Generate PDF invoices.
- Track cash, UPI, and credit payments.
- Maintain payment histories.
- Monitor outstanding bills.
- Support controlled order status transitions.

### 3. Customer Management
- Create and update customer profiles.
- Search customers.
- Access previous order histories.
- Maintain customer preferences.
- Identify frequently purchased products.
- Track outstanding customer balances.
- Maintain communication and call consent preferences.

### 4. Supplier Management
- Maintain supplier information.
- View supplier-product relationships.
- Generate stock-based reorder suggestions.
- Create purchase orders.
- Track purchase order status.
- Draft supplier reorder messages.

### 5. Communication Management
- Structured communication tools through MCP.
- Customer communication and consent checks.
- Approval-gated outbound communication workflows.
- Short-lived database sessions.
- Simulated communication support.

**Important:** Real outbound calls require a configured telephony provider. The system does not claim to place real calls without an actual adapter.

### 6. Analytics & Business Intelligence
Planned MCP capabilities include sales analysis, operational insights, and business intelligence.

---

## 🧠 Model Context Protocol (MCP) Architecture

KiranaOS uses the official Python MCP SDK to expose business capabilities as independent tools.

The architecture is divided into six dedicated MCP servers:

| MCP Server | Tools | Responsibility |
|---|---:|---|
| Inventory | 11 | Products, stock, expiry |
| Billing | 9 | Orders, invoices, payments |
| Customer | 9 | Profiles, history, preferences |
| Supplier | 9 | Suppliers, purchase orders |
| Communication | 9 | Customer communication workflows |
| Analytics | 11 | Business intelligence |

**Total planned architecture: 58 MCP tools across 6 servers.**

The first five servers have been implemented, representing 47 of the 58 planned tools. Analytics MCP and the central MCP client/orchestration integration remain in development.

### How MCP Works in KiranaOS

1. A business operation is exposed through a dedicated MCP server.
2. The backend establishes communication through MCP over standard input/output (stdio).
3. MCP clients discover available tools and their schemas.
4. Tool inputs are validated before execution.
5. The trusted store context is resolved server-side.
6. Shared business services execute the operation.
7. Database changes and audit records are handled by the backend.
8. Structured results are returned to the calling application.

This modular approach makes it possible to add new business capabilities without coupling every operation to a single application component.

---

## 🏗️ System Architecture

```text
                 KIRANAOS PLATFORM
                         |
              React + Vite + TypeScript
                         |
                  FastAPI Backend
                         |
          +--------------+--------------+
          |              |              |
       REST APIs     WebSockets     Business Logic
          |              |              |
          +--------------+--------------+
                         |
                 MCP Client Layer
                  (Integration)
                         |
             Official MCP Python SDK
                         |
       +---------+---------+---------+
       |         |         |         |
    Inventory  Billing  Customer  Supplier
       |         |         |         |
       +---------+---------+---------+
                         |
               Communication MCP
                         |
              Analytics MCP
             (In development)
                         |
                 SQLAlchemy ORM
                         |
               SQLite / PostgreSQL
```

**AI orchestration is a separate development milestone:** the planned local Ollama-based agent will interpret natural-language requests, select appropriate MCP tools, handle clarification, and enforce confirmation workflows.

---

## 🛡️ Security & Reliability

Safety is an important architectural requirement in KiranaOS.

- **Store Isolation:** MCP tools resolve trusted store context on the server instead of accepting arbitrary store identifiers from tool callers.
- **Input Validation:** Structured tool inputs are validated before business operations.
- **Approval Gates:** Sensitive actions require merchant approval.
- **Customer Consent:** Communication workflows check the relevant consent settings.
- **Deterministic Billing:** Financial calculations are performed by backend business logic, not generated by an LLM.
- **Inventory Integrity:** Stock changes are handled through controlled database transactions.
- **Auditability:** Important business operations are recorded.
- **Error Handling:** MCP tools return structured errors without exposing internal stack traces or secrets.
- **Session Management:** MCP operations use controlled database session lifecycles.

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python 3.13, FastAPI |
| AI Integration | Ollama / Qwen3.5 4B (planned orchestration) |
| Agent Communication | Model Context Protocol (MCP) |
| MCP SDK | Official Python MCP SDK |
| Database | SQLite, PostgreSQL-compatible |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Validation | Pydantic |
| PDF Generation | ReportLab |
| Backend Testing | Pytest |
| Frontend Testing | Vitest, React Testing Library |

---

## 📂 Project Structure

```text
KiranaOS/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── v1/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── adapters/
│   │   ├── mcp_servers/
│   │   │   ├── common.py
│   │   │   ├── inventory_server.py
│   │   │   ├── billing_server.py
│   │   │   ├── customer_server.py
│   │   │   ├── supplier_server.py
│   │   │   ├── communication_server.py
│   │   │   └── analytics_server.py
│   │   ├── mcp_client/
│   │   ├── ai/
│   │   ├── database.py
│   │   └── main.py
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── alembic/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── lib/
│   │   └── test/
│   ├── package.json
│   └── vite.config.ts
│
├── .env.example
├── ARCHITECTURE.md
├── API_DOCUMENTATION.md
├── DATABASE_SCHEMA.md
├── MCP_TOOLS.md
├── PROJECT_PROGRESS.md
├── CURRENT_STATE.md
├── SETUP.md
├── TESTING.md
└── README.md
```

---

## ⚙️ Getting Started

### Prerequisites

Install the following:

- Python 3.13
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Abh1ck/KiranaOS.git

cd KiranaOS
```

### 2. Backend Setup

Open PowerShell:

```powershell
cd backend

# Create virtual environment
py -3.13 -m venv .venv

# Activate environment
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Configure environment
Copy-Item ..\.env.example .env

# Apply database migrations
alembic upgrade head

# Seed sample kirana store data
python -m app.seed

# Start backend
uvicorn app.main:app --reload --port 8000
```

Backend API:

`http://localhost:8000`

API documentation:

`http://localhost:8000/docs`

### 3. Frontend Setup

Open another terminal:

```powershell
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend:

`http://localhost:5173`

### 4. Environment Configuration

Configure your environment using the provided `.env.example`.

The project supports local SQLite development and a PostgreSQL-compatible database configuration.

External communication integrations are designed to support mock or simulated modes for safe local development.

For complete environment variables and configuration instructions, see [SETUP.md](SETUP.md).

---

## 🧪 Testing

KiranaOS uses separate testing layers to validate application functionality.

### Backend

```powershell
cd backend

.\.venv\Scripts\python.exe -m pytest
```

### Frontend

```powershell
cd frontend

npm test
```

### What is tested?

- Backend API functionality.
- Database constraints and store isolation.
- Billing calculations and inventory transactions.
- MCP protocol communication.
- MCP tool discovery and execution.
- Structured error handling.
- Frontend rendering and interactions.
- Approval and confirmation UI states.

See [TESTING.md](TESTING.md) for the detailed testing strategy.

---

## 📊 Development Progress

KiranaOS is actively being developed in phases.

| Component | Status |
|---|---|
| React frontend | Implemented |
| FastAPI backend | Implemented |
| Database models and migrations | Implemented |
| Inventory MCP — 11 tools | Implemented |
| Billing MCP — 9 tools | Implemented |
| Customer MCP — 9 tools | Implemented |
| Supplier MCP — 9 tools | Implemented |
| Communication MCP — 9 tools | Implemented |
| Analytics MCP — 11 tools | In development |
| Central MCP client manager | In development |
| Local AI orchestrator | Planned |
| Natural-language agent workflows | Planned |

**Current MCP implementation: 47 / 58 tools.**

The repository's progress documents are being updated alongside development. The implementation status above reflects the latest development progress, not a claim that all planned functionality is production-ready.

---

## 🔮 Roadmap

- [x] Modular React frontend.
- [x] FastAPI backend and database integration.
- [x] Inventory MCP server.
- [x] Billing MCP server.
- [x] Customer MCP server.
- [x] Supplier MCP server.
- [x] Communication MCP server.
- [ ] Analytics MCP server.
- [ ] Central MCP client manager.
- [ ] Local AI orchestration with Ollama.
- [ ] Multilingual natural-language interaction.
- [ ] End-to-end agentic workflows.
- [ ] Complete real-world integration testing.

---

## 🎯 Vision

The long-term vision of KiranaOS is to make advanced business technology accessible to neighbourhood retailers.

Imagine a shop owner asking:

- "How much stock is left?"
- "Which products are running low?"
- "Show me Rahul's last order."
- "Create a bill for these products."
- "Which customers have pending payments?"
- "Prepare a reorder for my supplier."
- "How were my sales this month?"

The goal is to transform these everyday business requests into understandable, verifiable, and controlled workflows.

**KiranaOS aims to make running a neighbourhood store simpler, smarter, and more connected.**

---

## 👨‍💻 Developer

**Abhishek Kumar**

Computer Science & Engineering | AI, Software Development & Agentic Systems

- GitHub: [@Abh1ck](https://github.com/Abh1ck)
- Project: [KiranaOS](https://github.com/Abh1ck/KiranaOS)

---

## 🤝 Contributions

Contributions, suggestions, and discussions are welcome.

If you would like to contribute:

1. Fork the repository.
2. Create a feature branch.
3. Implement and test your changes.
4. Submit a pull request with a clear description.

---

## 📄 License

No open-source license has been specified yet. All rights are reserved by the repository owner unless a license is added.

---

<p align="center">

**KiranaOS — Your Entire Shop. One Intelligent Assistant.**

*Building the next generation of intelligent retail operations.*

</p>
