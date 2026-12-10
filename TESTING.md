# KiranaOS — Testing Strategy & Demo Verification Plan

## Test Pyramid

### 1. Frontend Tests (Vitest + React Testing Library)
- Located in `frontend/src/test/`.
- Covers:
  - Navigation shell & all 11 route views render cleanly without crashes.
  - Design system & formatting helpers (`₹` INR formatting, tabular numbers, status badges).
  - Billing & POS cart flow (search, add, quantity controls, confirm sale).
  - AI Assistant confirmation card approve/reject UI states and error/loading states.
  - Empty states and filter interactions on Inventory, Orders, Customers.
- Command: `cd c:\KiranaOS\frontend; npm test`

### 2. Backend & Database Tests (Pytest)
- Located in `backend/tests/`.
- Uses isolated temporary SQLite databases per test suite.
- Covers:
  - Relational constraints: prevent negative stock, unique invoice per order, unique SKUs, store-level isolation.
  - Deterministic billing math: totals, GST, discounts computed server-side.
  - Atomic order confirmation & cancellation stock reversal.
  - All REST endpoints + PDF generation + simulated email/call adapters.
- Command: `cd c:\KiranaOS\backend; .\.venv\Scripts\python.exe -m pytest`

### 3. MCP Protocol Tests (Pytest + Official MCP Client)
- Spawns each of the 6 MCP server scripts via `stdio_client`.
- Verifies `list_tools()` matches all 58 documented tools & schemas.
- Executes real tool calls (`call_tool`) and validates structured outputs & error handling.

### 4. AI Orchestrator & Multilingual Tests
- Tests language detection across English, Hindi, Hinglish, and Kannada inputs.
- Tests confirmation gate (order is NOT committed and stock is NOT deducted until approved).
- Tests ambiguous query clarification and offline Ollama fallback behavior.

---

## Mandatory Hackathon Demo Scenarios (7 End-to-End Checks)

| # | Scenario | Input / Action | Expected Verified Outcome |
|---|---|---|---|
| 1 | Hinglish Order | `"Bhaiya Rahul ko 2 Maggi aur ek litre doodh de dena."` | Resolves Rahul + products, checks stock, calculates backend total, requests approval, confirms order, deducts stock, generates PDF invoice, updates history |
| 2 | Customer Memory | `"Rahul ka last order kya tha?"` | Queries `Customer` + `Orders` via MCP, returns exact items, qty, and ₹ total |
| 3 | Low Stock | `"Kaunse products khatam hone wale hain?"` | Calls `get_low_stock_products`, lists items `<= min_stock_level` + reorder suggestions |
| 4 | Growth Intelligence | `"Last 2 months ka sales comparison batao aur next week kya stock rakhna chahiye?"` | Compares actual DB monthly figures, labels 7-day forecast as estimate, explains stock suggestions |
| 5 | Customer Bill Email | `"Rahul ko uska bill email kar do."` | Finds invoice, checks email & consent, asks approval, sends via configured adapter, reports real status |
| 6 | Payment Reminder Call | `"Rahul ko ₹450 pending payment ke liye call karna hai."` | Checks exact balance & `call_consent`, drafts Hindi script, asks approval, runs simulated call & logs transcript/outcome |
| 7 | Supplier Reorder | `"Amul milk ka stock kam hai. Supplier ko reorder message bana do."` | Checks stock, finds supplier, calculates qty, drafts reorder message, sends only after approval |
