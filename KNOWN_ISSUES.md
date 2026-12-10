# KiranaOS — Known Issues & Technical Notes

1. **Windows PATH Python 2.7 Conflict:** Bare `python` in PowerShell resolves to Python 2.7.11 (`MGLTools-1.5.7`). Always use `c:\KiranaOS\backend\.venv\Scripts\python.exe` (Python 3.13.7) for backend commands.
2. **Ollama Not Yet Started / Model Not Pulled:** `ollama` (`0.40.21`) is installed locally, but the daemon is stopped and `qwen3.5:4b` has not been pulled yet (needed starting in Phase 4).
3. **AI Assistant Chat Simulation:** `AssistantPage.tsx` confirmation approval currently triggers real `POST /api/v1/orders`, while conversational intent routing uses Phase 1 preview logic until Phase 3 (all 6 MCP servers + `MCPClientManager`) and Phase 4 (Ollama Orchestrator) are implemented.
4. **MCP Server Rollout:** Inventory MCP (`11` tools) and Billing MCP (`9` tools) are implemented and verified over `stdio`; Customer, Supplier, Communication, and Analytics MCP servers (`38` tools) remain to be implemented in subsequent Phase 3 steps.
5. **Report PDF Export:** Individual invoice PDFs (`GET /api/v1/invoices/{id}/pdf`) are live with ReportLab; full multi-tab Report PDF export (`ReportsPage.tsx`) is scheduled for Phase 5/7.
6. **Minor Test Warnings:** `pytest` emits a Starlette `TestClient`/`httpx` deprecation warning and an Alembic `path_separator` notice; neither affects runtime behavior.
