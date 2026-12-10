# KiranaOS — Next Steps

## Exact Next Task: Phase 3, Steps 11–12 (Communication MCP — 9 Tools)

1. Extend `backend/app/services/communication_service.py` with any service helpers required by the existing communication and consent rules.
2. Implement `backend/app/mcp_servers/communication_server.py` exposing all 9 tools from `MCP_TOOLS.md`.
3. Write standalone `stdio` MCP protocol tests in `backend/tests/mcp/test_communication_mcp.py`.

## Remaining Phase 3 Tasks
- **Steps 13–14:** Analytics MCP (`analytics_server.py`, 11 tools) + forecast estimate tests.
- **Steps 15–17:** `MCPClientManager` + full regression & Git commit/push.

## Resume Commands (PowerShell)
```powershell
cd c:\KiranaOS\backend
.\.venv\Scripts\python.exe -m pytest -v
```
