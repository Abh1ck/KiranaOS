# KiranaOS — Next Steps

## Exact Next Task: Phase 3, Step 5–6 (Billing MCP — 9 Tools)

1. Extend `backend/app/services/billing_service.py` with clean service helpers for:
   - `get_order` (by `order_id` or `order_number`), `get_invoice` (by `invoice_id`, `invoice_number`, or `order_id`), `get_payment_history`, and `get_outstanding_bills`.
2. Implement `backend/app/mcp_servers/billing_server.py` exposing all 9 tools from `MCP_TOOLS.md`:
   - `calculate_bill`, `create_order`, `get_order`, `update_order_status`, `generate_invoice`, `get_invoice`, `record_payment`, `get_payment_history`, `get_outstanding_bills`.
3. Write standalone `stdio` MCP protocol tests in `backend/tests/mcp/test_billing_mcp.py` verifying backend-only pricing, draft vs confirmed stock rules, idempotent order creation, 1:1 invoice uniqueness, payment balance transitions, and tenant isolation.

## Remaining Phase 3 Tasks
- **Steps 7–8:** Customer MCP (`customer_server.py`, 9 tools) + protocol tests.
- **Steps 9–10:** Supplier MCP (`supplier_server.py`, 9 tools) + protocol tests.
- **Steps 11–12:** Communication MCP (`communication_server.py`, 9 tools) + consent/approval tests.
- **Steps 13–14:** Analytics MCP (`analytics_server.py`, 11 tools) + forecast estimate tests.
- **Steps 15–17:** `MCPClientManager` + full regression & Git commit/push.

## Resume Commands (PowerShell)
```powershell
cd c:\KiranaOS\backend
.\.venv\Scripts\python.exe -m pytest -v
```
