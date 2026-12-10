# KiranaOS — Next Steps

## Exact Next Task: Phase 3, Steps 7–8 (Customer MCP — 9 Tools)

1. Extend `backend/app/services/customer_service.py` with clean helpers for `search_customer`, `get_customer_history`, `get_customer_preferences`, `get_customer_favourite_products`, and `get_outstanding_balance`.
2. Implement `backend/app/mcp_servers/customer_server.py` exposing all 9 tools from `MCP_TOOLS.md`.
3. Write standalone `stdio` MCP protocol tests in `backend/tests/mcp/test_customer_mcp.py` verifying persistent history, consent flags, no fabricated memories, and tenant isolation.

## Remaining Phase 3 Tasks
- **Steps 9–10:** Supplier MCP (`supplier_server.py`, 9 tools) + protocol tests.
- **Steps 11–12:** Communication MCP (`communication_server.py`, 9 tools) + consent/approval tests.
- **Steps 13–14:** Analytics MCP (`analytics_server.py`, 11 tools) + forecast estimate tests.
- **Steps 15–17:** `MCPClientManager` + full regression & Git commit/push.

## Resume Commands (PowerShell)
```powershell
cd c:\KiranaOS\backend
.\.venv\Scripts\python.exe -m pytest -v
```
