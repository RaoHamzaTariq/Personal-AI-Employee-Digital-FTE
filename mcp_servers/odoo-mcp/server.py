#!/usr/bin/env python3
"""
Odoo MCP Server – stdio transport for local Claude Desktop / Claude Code
Created: 2026-03-03
"""

import os
import json
import logging
from typing import Any, Optional, List, Dict
from datetime import datetime, timedelta

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# ─── Configuration ────────────────────────────────────────────────
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("odoo-mcp")

DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes", "on")

# Load your service credentials / endpoints
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "hamzai_odoo")
ODOO_USERNAME = os.getenv("ODOO_USERNAME", "admin")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD", "")
VAULT_PATH = os.getenv("VAULT_PATH", "AI_Employee_Vault")

logger.info(f"Odoo MCP Server starting...")
logger.info(f"DRY_RUN: {DRY_RUN}")
logger.info(f"ODOO_URL: {ODOO_URL}")

if not ODOO_PASSWORD:
    logger.warning("ODOO_PASSWORD must be set in .env")

# ─── MCP Server ───────────────────────────────────────────────────
mcp = FastMCP(
    name="Odoo ERP MCP",
    # description="Odoo 17/18/19 JSON-RPC 2.0 integration for accounting, invoicing, and business operations",
    json_response=True
)

# ─── Helper Functions ─────────────────────────────────────────────

class OdooJSONRPC:
    """Odoo JSON-RPC 2.0 client"""

    def __init__(self):
        import requests
        self._requests = requests
        self.uid = None

    def _call(self, service: str, method: str, args: list) -> Any:
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "id": int(datetime.now().timestamp()),
            "params": {
                "service": service,
                "method": method,
                "args": args
            }
        }
        resp = self._requests.post(f"{ODOO_URL}/jsonrpc", json=payload, timeout=30)
        resp.raise_for_status()
        result = resp.json()
        if "error" in result:
            raise Exception(f"Odoo error: {result['error'].get('message', str(result['error']))}")
        return result.get("result")

    def authenticate(self) -> int:
        if self.uid:
            return self.uid
        self.uid = self._call("common", "authenticate", [ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD, {}])
        if not self.uid:
            raise Exception("Odoo authentication failed")
        logger.info(f"Authenticated as UID {self.uid}")
        return self.uid

    def execute(self, model: str, method: str, domain: list = None, **kwargs) -> Any:
        uid = self.authenticate()
        if domain is None:
            domain = []
        return self._call("object", "execute_kw", [
            ODOO_DB, uid, ODOO_PASSWORD, model, method, [domain], kwargs
        ])

    def create(self, model: str, values: dict) -> int:
        uid = self.authenticate()
        return self._call("object", "execute_kw", [
            ODOO_DB, uid, ODOO_PASSWORD, model, "create", [values], {}
        ])

    def search_read(self, model: str, domain: list, fields: list = None, limit: int = 100) -> list:
        uid = self.authenticate()
        return self._call("object", "execute_kw", [
            ODOO_DB, uid, ODOO_PASSWORD, model, "search_read",
            [domain], {"fields": fields or [], "limit": limit}
        ])


# Global client instance
_odoo_client = None


def get_client() -> OdooJSONRPC:
    global _odoo_client
    if _odoo_client is None:
        _odoo_client = OdooJSONRPC()
    return _odoo_client


def create_approval_file(action_type: str, content: str, filename_prefix: str = "ODOO") -> str:
    """Create a Pending_Approval file for HITL workflow"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{VAULT_PATH}/Pending_Approval/Odoo/{filename_prefix}_{timestamp}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    logger.info(f"Created approval file: {filename}")
    return filename


# ─── Tools ────────────────────────────────────────────────────────

@mcp.tool()
def odoo_search_read(
    model: str,
    domain: Optional[List] = None,
    fields: Optional[List] = None,
    limit: int = 100
) -> str:
    """
    Search and read records from Odoo.

    Args:
        model: Odoo model name (e.g., 'res.partner', 'account.move')
        domain: Search domain as list of tuples
        fields: Fields to return
        limit: Maximum number of records

    Returns:
        JSON string of matching records
    """
    logger.info(f"odoo_search_read: model={model}, domain={domain}, fields={fields}")

    if DRY_RUN:
        return json.dumps({"dry_run": True, "model": model, "domain": domain})

    try:
        client = get_client()
        result = client.search_read(model, domain or [], fields, limit)
        logger.info(f"odoo_search_read: returned {len(result)} records")
        return json.dumps(result, default=str)
    except Exception as e:
        logger.error(f"odoo_search_read error: {e}")
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_create_draft_invoice(
    partner_id: int,
    invoice_lines: List[Dict],
    reference: str = "",
    due_date: str = ""
) -> str:
    """
    Create a draft invoice in Odoo.
    INTERNAL: Creates in draft state only - never posts automatically.

    Args:
        partner_id: Customer/Partner ID
        invoice_lines: List of {'product_id', 'name', 'quantity', 'price_unit'}
        reference: Invoice reference/name
        due_date: Due date (YYYY-MM-DD), defaults to 30 days

    Returns:
        JSON with invoice_id and approval_file_path
    """
    logger.info(f"odoo_create_draft_invoice: partner={partner_id}, lines={len(invoice_lines)}")

    # Calculate due date if not provided
    if not due_date:
        due_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

    # Build invoice line data
    line_data = []
    for idx, line in enumerate(invoice_lines):
        line_data.append((0, 0, {
            "product_id": line.get("product_id", 1),
            "name": line.get("name", f"Service {idx + 1}"),
            "quantity": line.get("quantity", 1),
            "price_unit": line.get("price_unit", 0),
        }))

    invoice_data = {
        "partner_id": partner_id,
        "move_type": "out_invoice",
        "invoice_date": datetime.now().strftime("%Y-%m-%d"),
        "invoice_date_due": due_date,
        "ref": reference,
        "invoice_line_ids": line_data
    }

    if DRY_RUN:
        return json.dumps({
            "dry_run": True,
            "message": "Would create draft invoice",
            "invoice_data": invoice_data
        })

    try:
        client = get_client()
        invoice_id = client.create("account.move", invoice_data)

        # Create approval file for HITL
        total = sum(line['quantity'] * line['price_unit'] for line in invoice_lines)
        approval_content = f"""---
action: odoo_invoice_post
status: pending_approval
invoice_id: {invoice_id}
partner_id: {partner_id}
created: {datetime.now().isoformat()}
---

# Odoo Invoice Approval

## Invoice Details
- **Invoice ID**: {invoice_id}
- **Partner ID**: {partner_id}
- **Reference**: {reference}
- **Due Date**: {due_date}

## Line Items
{chr(10).join([f"- {line['quantity']}x {line['name']} @ ${line['price_unit']}" for line in invoice_lines])}

## Total
**${total:.2f}**

## Action Required

### To Approve (Post Invoice)
Move this file to: `/Approved/Odoo/`

### To Reject
Move this file to: `/Rejected/Odoo/`

---
*Generated by AI Employee | Approved by Rao Hamza*
"""

        approval_file = create_approval_file("invoice_post", approval_content, f"INVOICE_{invoice_id}")

        result = {
            "invoice_id": invoice_id,
            "status": "draft_created",
            "approval_file": approval_file,
            "message": "Draft invoice created. Post requires human approval."
        }

        logger.info(f"Draft invoice {invoice_id} created, approval file: {approval_file}")
        return json.dumps(result, default=str)

    except Exception as e:
        logger.error(f"odoo_create_draft_invoice error: {e}")
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_post_record(model: str, record_id: int) -> str:
    """
    Post/confirm a record in Odoo (e.g., confirm an invoice).
    CRITICAL: This should only be called AFTER human approval.

    Args:
        model: Odoo model name (e.g., 'account.move')
        record_id: ID of record to post

    Returns:
        JSON result
    """
    logger.info(f"odoo_post_record: model={model}, id={record_id}")

    if DRY_RUN:
        return json.dumps({"dry_run": True, "message": f"Would post {model} {record_id}"})

    try:
        client = get_client()
        # For invoices, use action_post
        if model == "account.move":
            result = client.execute(model, "action_post", [record_id])
        else:
            result = client.execute(model, "button_onboard", [record_id])

        logger.info(f"Posted {model} {record_id}")
        return json.dumps({"status": "posted", "result": result}, default=str)

    except Exception as e:
        logger.error(f"odoo_post_record error: {e}")
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_get_revenue_summary(month_start: str = "", month_end: str = "") -> str:
    """
    Get revenue summary for a date range (for CEO Briefing).

    Args:
        month_start: Start date (YYYY-MM-DD), defaults to first of current month
        month_end: End date (YYYY-MM-DD), defaults to today

    Returns:
        JSON with total revenue, invoice count, average invoice value
    """
    logger.info(f"odoo_get_revenue_summary: {month_start} to {month_end}")

    # Default to current month
    if not month_start:
        month_start = datetime.now().replace(day=1).strftime("%Y-%m-%d")
    if not month_end:
        month_end = datetime.now().strftime("%Y-%m-%d")

    if DRY_RUN:
        return json.dumps({
            "dry_run": True,
            "period_start": month_start,
            "period_end": month_end,
            "total_revenue": 0,
            "invoice_count": 0
        })

    try:
        client = get_client()

        # Search for posted invoices
        domain = [
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("invoice_date", ">=", month_start),
            ("invoice_date", "<=", month_end)
        ]

        invoices = client.search_read(
            "account.move", domain,
            ["id", "name", "partner_id", "invoice_date", "amount_total"],
            1000
        )

        # Calculate summary
        total_revenue = sum(inv.get("amount_total", 0) for inv in invoices)
        invoice_count = len(invoices)
        avg_value = total_revenue / invoice_count if invoice_count > 0 else 0

        result = {
            "period_start": month_start,
            "period_end": month_end,
            "total_revenue": total_revenue,
            "invoice_count": invoice_count,
            "average_invoice_value": avg_value,
            "currency": "USD"
        }

        logger.info(f"Revenue summary: ${total_revenue:.2f} from {invoice_count} invoices")
        return json.dumps(result, default=str)

    except Exception as e:
        logger.error(f"odoo_get_revenue_summary error: {e}")
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_find_overdue_invoices(days: int = 30) -> str:
    """
    Find overdue invoices (for CEO Briefing / Collections).

    Args:
        days: Days overdue threshold (default 30)

    Returns:
        JSON list of overdue invoices
    """
    logger.info(f"odoo_find_overdue_invoices: days={days}")

    cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")

    if DRY_RUN:
        return json.dumps({
            "dry_run": True,
            "count": 0,
            "total_overdue_amount": 0
        })

    try:
        client = get_client()

        domain = [
            ("move_type", "=", "out_invoice"),
            ("state", "=", "posted"),
            ("payment_state", "not in", ["paid", "in_payment"]),
            ("invoice_date_due", "<", cutoff_date)
        ]

        invoices = client.search_read(
            "account.move", domain,
            ["id", "name", "partner_id", "invoice_date_due", "amount_residual"],
            100
        )

        total_overdue = sum(inv.get("amount_residual", 0) for inv in invoices)

        result = {
            "count": len(invoices),
            "total_overdue_amount": total_overdue,
            "days_threshold": days,
            "invoices": [
                {
                    "id": inv.get("id"),
                    "name": inv.get("name"),
                    "partner": inv.get("partner_id", [0, "Unknown"])[1] if inv.get("partner_id") else "Unknown",
                    "due_date": inv.get("invoice_date_due"),
                    "amount": inv.get("amount_residual", 0)
                }
                for inv in invoices
            ]
        }

        logger.info(f"Found {len(invoices)} overdue invoices totaling ${total_overdue:.2f}")
        return json.dumps(result, default=str)

    except Exception as e:
        logger.error(f"odoo_find_overdue_invoices error: {e}")
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_find_unused_subscriptions() -> str:
    """
    Find unused/expired subscriptions (for CEO Briefing).

    Returns:
        JSON list of subscriptions with no activity in 60+ days
    """
    logger.info("odoo_find_unused_subscriptions")

    cutoff_date = (datetime.now() - timedelta(days=60)).strftime("%Y-%m-%d")

    if DRY_RUN:
        return json.dumps({
            "dry_run": True,
            "unused_count": 0,
            "total_recurring_at_risk": 0
        })

    try:
        client = get_client()

        domain = [("state", "in", ["sale", "done"])]

        subscriptions = client.search_read(
            "sale.order", domain,
            ["id", "name", "partner_id", "date_order", "amount_total"],
            200
        )

        # Filter for unused
        unused = []
        for sub in subscriptions:
            last_date = sub.get("date_order", "")
            if last_date and last_date < cutoff_date:
                unused.append({
                    "id": sub.get("id"),
                    "name": sub.get("name"),
                    "partner": sub.get("partner_id", [0, "Unknown"])[1] if sub.get("partner_id") else "Unknown",
                    "last_activity": last_date,
                    "amount": sub.get("amount_total", 0)
                })

        result = {
            "unused_count": len(unused),
            "total_recurring_at_risk": sum(u.get("amount", 0) for u in unused),
            "subscriptions": unused[:20]
        }

        logger.info(f"Found {len(unused)} unused subscriptions")
        return json.dumps(result, default=str)

    except Exception as e:
        logger.error(f"odoo_find_unused_subscriptions error: {e}")
        return json.dumps({"error": str(e)})


# ─── Resources (optional) ─────────────────────────────────────────

# @mcp.resource("resource://{something}/{id}")
# def get_something(id: str) -> dict:
#     ...

# ─── Main ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    logger.info(f"Starting {mcp.name} – DRY_RUN = {DRY_RUN}")
    try:
        mcp.run()           # ← stdio is the default transport
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    except Exception as e:
        logger.exception("Fatal error in MCP server")
        raise
