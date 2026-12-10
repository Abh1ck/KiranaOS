# KiranaOS — Next Steps

## Exact Next Task: Phase 3, Steps 9–10 (Supplier MCP — 9 Tools)

1. Extend `backend/app/services/supplier_service.py` with `update_supplier`, `get_supplier_products`, and `draft_reorder_message`.
2. Implement `backend/app/mcp_servers/supplier_server.py` exposing all 9 tools from `MCP_TOOLS.md`.
3. Write standalone `stdio` MCP protocol tests in `backend/tests/mcp/test_supplier_mcp.py`.

## Remaining Phase 3 Tasks
- **Steps 11–12:** Communication MCP (`communication_server.py`, 9 tools) + consent/approval tests.
- **Steps 13–14:** Analytics MCP (`analytics_server.py`, 11 tools) + forecast estimate tests.
- **Steps 15–17:** `MCPClientManager` + full regression & Git commit/push.

## Resume Commands (PowerShell)
```powershell
cd c:\KiranaOS\backend
.\.venv\Scripts\python.exe -m pytest -v
```
