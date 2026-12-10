# KiranaOS — Next Steps

## Next Milestone: Phase 3 — MCP Implementation

1. Add `mcp>=1.0.0` (official MCP Python SDK) to `backend/requirements.txt` and install in `.venv`.
2. Build 6 standalone MCP servers in `backend/app/mcp_servers/` reusing `app/services/`:
   - `inventory_server.py` (11 tools)
   - `billing_server.py` (9 tools)
   - `customer_server.py` (9 tools)
   - `supplier_server.py` (9 tools)
   - `communication_server.py` (9 tools)
   - `analytics_server.py` (11 tools)
3. Write Pytest MCP protocol integration tests invoking all 58 tools via `mcp.ClientSession` over `stdio`.
4. Implement `MCPClientManager` in `backend/app/mcp_client/manager.py` and expose live server/tool status on `GET /api/v1/mcp/status`.

## Subsequent Phases
- **Phase 4:** Start Ollama, pull `qwen3.5:4b`, and implement the central AI Orchestrator (`backend/app/ai/`) connected to `MCPClientManager`.
- **Phase 5:** Complete end-to-end email/Resend/mock outbox, APScheduler reminders, and payment sandbox verification flows.
- **Phase 6:** Multilingual voice STT/TTS adapters and simulated outbound calling workflows.
