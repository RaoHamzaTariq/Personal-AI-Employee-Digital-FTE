# Odoo MCP Server

Autonomous accounting integration for HamzAI (Gold Tier).

## Features
- **Invoicing**: Create draft invoices in Odoo.
- **Payments**: Register payments (Bank/Cash).
- **Expenses**: Submit and track business expenses.
- **Reporting**: Fetch financial summaries and reports.

## Safety Controls (HITL Gatekeeper)
- **Mandatory Approval**: All payments >$100 require explicit human approval.
- **Auto-Approval**: Recurring expenses <$50 are automatically processed.
- **Risk Scoring**: Each action is assessed for risk (Score 0-100).
- **Dry-Run Mode**: Simulate actions without affecting the Odoo database.
- **Audit Logging**: All actions are recorded in `AI_Employee_Vault/Logs/accounting_audit_YYYYMM.jsonl`.

## Configuration
The server uses environment variables defined in `.env`:
- `ODOO_URL`: Odoo instance URL (default: http://localhost:8069)
- `ODOO_DB`: Database name
- `ODOO_USERNAME`: Your Odoo username
- `ODOO_API_KEY`: Secure API Key (generated in Odoo settings)

## Implementation Details
- **Language**: Python 3.10+
- **Transport**: Stdio
- **Library**: `mcp[stdio]`
- **Odoo API**: JSON-RPC 2.0
