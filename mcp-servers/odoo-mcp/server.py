import asyncio
import os
import json
import logging
import sys
import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("odoo-mcp")

# === Configuration ===
VAULT_PATH = os.getenv("VAULT_PATH", "./AI_Employee_Vault")
APPROVED_PATH = Path(f"{VAULT_PATH}/Approved/Accounting")
PENDING_PATH = Path(f"{VAULT_PATH}/Pending_Approval/Accounting")
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"

ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "hamzai_odoo")
ODOO_USERNAME = os.getenv("ODOO_USERNAME", "admin@hamzai.com")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD", "")  # Use admin password, not API key


class ToolResult:
    def __init__(self, content, is_error=False):
        self.content = content
        self.is_error = is_error


class OdooJSONRPCClient:
    """
    Lightweight Odoo JSON-RPC 2.0 client using the standard external API.
    Compatible with Odoo 17/18/19 Community.
    Reference: https://www.odoo.com/documentation/17.0/developer/reference/external_api.html
    """
    def __init__(self):
        self.url = ODOO_URL
        self.db = ODOO_DB
        self.uid = None
        self._import_requests()

    def _import_requests(self):
        try:
            import requests as req
            self._requests = req
        except ImportError:
            logger.error("requests library not found. Run: pip install requests")
            self._requests = None

    def _jsonrpc(self, service: str, method: str, args: list) -> Any:
        import time
        if not self._requests:
            raise RuntimeError("requests library not available")
        payload = {
            "jsonrpc": "2.0", "method": "call", "id": int(time.time()),
            "params": {"service": service, "method": method, "args": args}
        }
        resp = self._requests.post(f"{self.url}/jsonrpc", json=payload, timeout=15)
        resp.raise_for_status()
        result = resp.json()
        if "error" in result:
            raise Exception(f"Odoo error: {result['error'].get('message', result['error'])}")
        return result.get("result")

    def authenticate(self) -> int:
        if self.uid:
            return self.uid
        self.uid = self._jsonrpc("common", "authenticate", [self.db, ODOO_USERNAME, ODOO_PASSWORD, {}])
        if not self.uid:
            raise Exception("Odoo authentication failed — check ODOO_USERNAME and ODOO_PASSWORD in .env")
        logger.info(f"Authenticated with Odoo as UID {self.uid}")
        return self.uid

    def execute(self, model: str, method: str, domain_or_ids: list, **kwargs) -> Any:
        uid = self.authenticate()
        return self._jsonrpc("object", "execute_kw", [
            self.db, uid, ODOO_PASSWORD, model, method, [domain_or_ids], kwargs
        ])

    def search_read(self, model: str, domain: list, fields: list = None, limit: int = 100) -> list:
        uid = self.authenticate()
        return self._jsonrpc("object", "execute_kw", [
            self.db, uid, ODOO_PASSWORD, model, "search_read",
            [domain], {"fields": fields or [], "limit": limit}
        ])

    def create(self, model: str, values: dict) -> int:
        uid = self.authenticate()
        return self._jsonrpc("object", "execute_kw", [
            self.db, uid, ODOO_PASSWORD, model, "create", [values], {}
        ])


class OdooMCPServer:
    def __init__(self):
        APPROVED_PATH.mkdir(parents=True, exist_ok=True)
        PENDING_PATH.mkdir(parents=True, exist_ok=True)
        self.client = OdooJSONRPCClient()
        self.tools = self._create_tools()

    def _create_tools(self):
        return {
            "get_financial_report": {
                "description": "Fetch a real Profit & Loss or revenue summary from Odoo accounting records.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "report_type": {"type": "string", "enum": ["profit_loss", "aged_receivable", "revenue_summary"]},
                        "date_from": {"type": "string", "description": "Start date YYYY-MM-DD"},
                        "date_to": {"type": "string", "description": "End date YYYY-MM-DD"}
                    },
                    "required": ["report_type", "date_from", "date_to"]
                },
                "handler": self._get_financial_report_handler
            },
            "create_invoice": {
                "description": "Create a draft invoice in Odoo for a customer. Creates approval file first.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "customer_name": {"type": "string"},
                        "amount": {"type": "number"},
                        "description": {"type": "string"},
                        "due_date": {"type": "string", "description": "YYYY-MM-DD"}
                    },
                    "required": ["customer_name", "amount", "description"]
                },
                "handler": self._create_invoice_handler
            },
            "record_payment": {
                "description": "Record a payment against an Odoo invoice (HIGH RISK - requires approval).",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "invoice_id": {"type": "integer"},
                        "amount": {"type": "number"},
                        "journal": {"type": "string", "enum": ["Bank", "Cash"]}
                    },
                    "required": ["invoice_id", "amount", "journal"]
                },
                "handler": self._record_payment_handler
            },
            "create_expense": {
                "description": "Submit a business expense to Odoo HR Expenses.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "amount": {"type": "number"},
                        "category": {"type": "string"},
                        "description": {"type": "string"}
                    },
                    "required": ["amount", "category", "description"]
                },
                "handler": self._create_expense_handler
            }
        }

    async def _get_financial_report_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Fetch real accounting data from Odoo via JSON-RPC."""
        if DRY_RUN:
            return ToolResult(content={
                "status": "dry_run",
                "message": f"[DRY-RUN] Would fetch {params['report_type']} from Odoo for {params['date_from']} to {params['date_to']}"
            })
        try:
            date_from = params["date_from"]
            date_to = params["date_to"]
            report_type = params["report_type"]

            if report_type in ("profit_loss", "revenue_summary"):
                # Fetch posted invoices (customer invoices = revenue)
                invoices = self.client.search_read(
                    "account.move",
                    [["move_type", "=", "out_invoice"], ["state", "=", "posted"],
                     ["invoice_date", ">=", date_from], ["invoice_date", "<=", date_to]],
                    fields=["name", "partner_id", "amount_total", "payment_state", "invoice_date"],
                    limit=200
                )
                # Fetch posted vendor bills (expenses)
                bills = self.client.search_read(
                    "account.move",
                    [["move_type", "=", "in_invoice"], ["state", "=", "posted"],
                     ["invoice_date", ">=", date_from], ["invoice_date", "<=", date_to]],
                    fields=["name", "partner_id", "amount_total", "invoice_date"],
                    limit=200
                )
                total_revenue = sum(inv["amount_total"] for inv in invoices)
                total_expenses = sum(bill["amount_total"] for bill in bills)
                overdue = [inv for inv in invoices if inv["payment_state"] not in ("paid", "in_payment")]

                return ToolResult(content={
                    "report_type": report_type,
                    "period": {"from": date_from, "to": date_to},
                    "total_revenue": total_revenue,
                    "total_expenses": total_expenses,
                    "net_profit": total_revenue - total_expenses,
                    "invoice_count": len(invoices),
                    "overdue_invoices": len(overdue),
                    "overdue_value": sum(inv["amount_total"] for inv in overdue)
                })

            elif report_type == "aged_receivable":
                receivables = self.client.search_read(
                    "account.move",
                    [["move_type", "=", "out_invoice"], ["payment_state", "not in", ["paid", "in_payment"]],
                     ["state", "=", "posted"]],
                    fields=["name", "partner_id", "amount_residual", "invoice_date_due"],
                    limit=100
                )
                return ToolResult(content={
                    "report_type": "aged_receivable",
                    "outstanding_invoices": len(receivables),
                    "total_outstanding": sum(r["amount_residual"] for r in receivables),
                    "details": receivables[:10]  # Top 10 for brevity
                })
        except Exception as e:
            logger.error(f"Odoo get_financial_report failed: {e}")
            return ToolResult(content={"error": str(e), "hint": "Check Odoo is running at ODOO_URL and credentials in .env"}, is_error=True)

    async def _create_invoice_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Create invoice approval file — requires human approval before creating in Odoo."""
        uid = hashlib.md5(f"{params['customer_name']}_{params['amount']}_{datetime.now().isoformat()}".encode()).hexdigest()[:8]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = PENDING_PATH / f"ACCOUNTING_create_invoice_{timestamp}_{uid}.md"

        content = f"""---
action_type: "create_odoo_invoice"
created: "{datetime.now().isoformat()}"
status: "pending_approval"
customer: "{params['customer_name']}"
amount: {params['amount']}
due_date: "{params.get('due_date', 'N/A')}"
---

# Odoo Invoice Approval Request

**Customer:** {params['customer_name']}
**Amount:** ${params['amount']:,.2f}
**Description:** {params['description']}
**Due Date:** {params.get('due_date', 'Immediate')}

## To Approve
Move this file to `AI_Employee_Vault/Approved/Accounting/`

The AI Employee will then create the actual invoice in Odoo.
"""
        filepath.write_text(content)
        return ToolResult(content={"status": "awaiting_approval", "message": f"Invoice approval request created at {filepath.name}"})

    async def _record_payment_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Check approval and record payment in Odoo."""
        if DRY_RUN:
            return ToolResult(content={"status": "dry_run", "message": f"[DRY-RUN] Would record ${params['amount']} payment for invoice #{params['invoice_id']}"})

        approved = list(APPROVED_PATH.glob("*record_payment*.md")) or list(APPROVED_PATH.glob(f"*invoice_{params['invoice_id']}*.md"))
        if not approved:
            uid = hashlib.md5(f"payment_{params['invoice_id']}_{params['amount']}".encode()).hexdigest()[:8]
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = PENDING_PATH / f"ACCOUNTING_record_payment_{timestamp}_{uid}.md"
            filepath.write_text(f"""---
action_type: "record_odoo_payment"
invoice_id: {params['invoice_id']}
amount: {params['amount']}
journal: "{params['journal']}"
status: "pending_approval"
---
# Payment Approval Required
Record **${params['amount']:,.2f}** payment via **{params['journal']}** against Invoice ID **{params['invoice_id']}** in Odoo.
Move this file to `Approved/Accounting/` to confirm.
""")
            return ToolResult(content={"status": "awaiting_approval", "message": "Payment approval request created. Review in Pending_Approval/Accounting/"})

        try:
            journals = self.client.search_read("account.journal", [["name", "=", params["journal"]], ["type", "in", ["bank", "cash"]]], fields=["id"], limit=1)
            if not journals:
                return ToolResult(content={"error": f"Journal '{params['journal']}' not found in Odoo"}, is_error=True)
            journal_id = journals[0]["id"]

            payment_vals = {
                "payment_type": "inbound",
                "partner_type": "customer",
                "amount": params["amount"],
                "journal_id": journal_id,
                "date": datetime.now().strftime("%Y-%m-%d")
            }
            payment_id = self.client.create("account.payment", payment_vals)
            for f in approved:
                f.unlink()
            return ToolResult(content={"status": "posted", "odoo_payment_id": payment_id})
        except Exception as e:
            return ToolResult(content={"error": str(e)}, is_error=True)

    async def _create_expense_handler(self, params: Dict[str, Any]) -> ToolResult:
        if DRY_RUN:
            return ToolResult(content={"status": "dry_run", "message": f"[DRY-RUN] Would submit expense: ${params['amount']} for {params['category']}"})
        try:
            # Find expense product/category
            products = self.client.search_read("product.product", [["name", "ilike", params["category"]], ["can_be_expensed", "=", True]], fields=["id", "name"], limit=1)
            product_id = products[0]["id"] if products else 1  # Fallback

            expense_vals = {
                "name": params["description"],
                "total_amount": params["amount"],
                "product_id": product_id,
                "date": datetime.now().strftime("%Y-%m-%d")
            }
            expense_id = self.client.create("hr.expense", expense_vals)
            return ToolResult(content={"status": "created", "odoo_expense_id": expense_id})
        except Exception as e:
            return ToolResult(content={"error": str(e)}, is_error=True)

    async def run_server(self):
        logger.info("Odoo MCP Server ready (JSON-RPC mode)...")
        logger.info(f"Connecting to Odoo at {ODOO_URL} | DB: {ODOO_DB} | DRY_RUN: {DRY_RUN}")
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                request = json.loads(line.strip())

                if request.get("method") == "tool_call":
                    tool_name = request.get("tool_name")
                    params = request.get("params", {})
                    if tool_name in self.tools:
                        result = await self.tools[tool_name]["handler"](params)
                        print(json.dumps({"result": {"content": result.content, "is_error": result.is_error}}), flush=True)
                    else:
                        print(json.dumps({"result": {"content": {"error": f"Unknown tool: {tool_name}"}, "is_error": True}}), flush=True)
                elif request.get("method") == "get_capabilities":
                    caps = {"tools": [{"name": k, "description": v["description"], "input_schema": v["input_schema"]} for k, v in self.tools.items()]}
                    print(json.dumps({"capabilities": caps}), flush=True)
                else:
                    print(json.dumps({"result": {"content": {"error": "Unknown method"}, "is_error": True}}), flush=True)
            except Exception as e:
                print(json.dumps({"result": {"content": {"error": str(e)}, "is_error": True}}), flush=True)


async def main():
    server = OdooMCPServer()
    await server.run_server()

if __name__ == "__main__":
    asyncio.run(main())
