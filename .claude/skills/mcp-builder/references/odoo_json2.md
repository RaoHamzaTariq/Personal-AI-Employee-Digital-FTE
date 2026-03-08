# Odoo API Integration

## Option 1: JSON-RPC 2.0 (Standard - Most Compatible)

For Odoo 17/18/19 Community. Uses `/jsonrpc` endpoint.

### Authentication

```python
import requests
import json
from datetime import datetime

ODOO_URL = "http://localhost:8069"
ODOO_DB = "hamzai_odoo"
ODOO_USERNAME = "admin"
ODOO_PASSWORD = "your_password"

def jsonrpc_call(service: str, method: str, args: list) -> Any:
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
    resp = requests.post(f"{ODOO_URL}/jsonrpc", json=payload, timeout=30)
    result = resp.json()
    if "error" in result:
        raise Exception(f"Odoo error: {result['error']}")
    return result.get("result")

# Authenticate
uid = jsonrpc_call("common", "authenticate", [ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD, {}])

# Execute method
def execute(model: str, method: str, domain: list = None, **kwargs):
    return jsonrpc_call("object", "execute_kw", [
        ODOO_DB, uid, ODOO_PASSWORD, model, method, [domain or []], kwargs
    ])

# Create record
def create(model: str, values: dict) -> int:
    return jsonrpc_call("object", "execute_kw", [
        ODOO_DB, uid, ODOO_PASSWORD, model, "create", [values], {}
    ])

# Search and read
def search_read(model: str, domain: list, fields: list = None, limit: int = 100):
    return jsonrpc_call("object", "execute_kw", [
        ODOO_DB, uid, ODOO_PASSWORD, model, "search_read",
        [domain], {"fields": fields or [], "limit": limit}
    ])
```

### Common Models

| Model | Description |
|-------|-------------|
| `res.partner` | Customers/Contacts |
| `account.move` | Invoices (use `move_type` to distinguish) |
| `sale.order` | Sales Orders |
| `product.product` | Products |
| `account.journal` | Payment Journals |

### Invoice Types

- `out_invoice` = Customer Invoice
- `in_invoice` = Vendor Bill
- `out_refund` = Customer Credit Note
- `in_refund` = Vendor Credit Note

### Example: Create Draft Invoice

```python
invoice_data = {
    "partner_id": 1,
    "move_type": "out_invoice",
    "invoice_date": "2026-03-03",
    "invoice_date_due": "2026-04-03",
    "ref": "INV-001",
    "invoice_line_ids": [
        (0, 0, {
            "product_id": 1,
            "name": "Consulting Services",
            "quantity": 5,
            "price_unit": 100.00
        })
    ]
}

invoice_id = create("account.move", invoice_data)
```

### Example: Post Invoice

```python
# After human approval
execute("account.move", "action_post", [invoice_id])
```

---

## Option 2: JSON-2 API (Odoo 19+ Enterprise)

For Odoo 19+ with API Key authentication.

```python
import requests

DOMAIN = "your_odoo_domain.com"
API_KEY = "your_api_key"

headers = {
    "Authorization": f"bearer {API_KEY}",
}

# POST /json/2/{model}/{method}
response = requests.post(
    f"https://{DOMAIN}/json/2/account.move/search_read",
    headers=headers,
    json={
        "domain": [["state", "=", "posted"]],
        "fields": ["name", "amount_total"],
        "limit": 100
    }
)
```

---

## MCP Server Template (JSON-RPC)

```python
#!/usr/bin/env python3
"""Odoo MCP Server - JSON-RPC Transport"""

import os
import json
import logging
from datetime import datetime
from typing import Any, List, Dict, Optional
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("odoo_mcp")

load_dotenv()

DRY_RUN = os.getenv("DRY_RUN", "false").lower() == "true"
ODOO_URL = os.getenv("ODOO_URL", "http://localhost:8069")
ODOO_DB = os.getenv("ODOO_DB", "hamzai_odoo")
ODOO_USERNAME = os.getenv("ODOO_USERNAME", "admin")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD", "")

from mcp.server.mcpserver import MCPServer
mcp = MCPServer("Odoo ERP", json_response=True)


class OdooClient:
    def __init__(self):
        self.uid = None

    def _call(self, service, method, args):
        import requests
        payload = {
            "jsonrpc": "2.0", "method": "call", "id": int(datetime.now().timestamp()),
            "params": {"service": service, "method": method, "args": args}
        }
        resp = requests.post(f"{ODOO_URL}/jsonrpc", json=payload, timeout=30)
        result = resp.json()
        if "error" in result:
            raise Exception(result["error"])
        return result.get("result")

    def authenticate(self):
        if not self.uid:
            self.uid = self._call("common", "authenticate", [ODOO_DB, ODOO_USERNAME, ODOO_PASSWORD, {}])
        return self.uid

    def search_read(self, model, domain, fields=None, limit=100):
        uid = self.authenticate()
        return self._call("object", "execute_kw", [
            ODOO_DB, uid, ODOO_PASSWORD, model, "search_read",
            [domain], {"fields": fields or [], "limit": limit}
        ])

    def create(self, model, values):
        uid = self.authenticate()
        return self._call("object", "execute_kw", [
            ODOO_DB, uid, ODOO_PASSWORD, model, "create", [values], {}
        ])

    def execute(self, model, method, args):
        uid = self.authenticate()
        return self._call("object", "execute_kw", [
            ODOO_DB, uid, ODOO_PASSWORD, model, method, [args], {}
        ])


_client = None

def get_client():
    global _client
    if _client is None:
        _client = OdooClient()
    return _client


@mcp.tool()
def odoo_search_read(model: str, domain: List = None, fields: List = None, limit: int = 100) -> str:
    """Search and read records from Odoo"""
    logger.info(f"odoo_search_read: {model}")
    if DRY_RUN:
        return json.dumps({"dry_run": True})
    try:
        result = get_client().search_read(model, domain or [], fields, limit)
        return json.dumps(result, default=str)
    except Exception as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def odoo_create_draft_invoice(partner_id: int, invoice_lines: List[Dict], reference: str = "", due_date: str = "") -> str:
    """Create a draft invoice (creates approval file)"""
    if DRY_RUN:
        return json.dumps({"dry_run": True, "partner_id": partner_id})

    client = get_client()
    line_data = [(0, 0, {
        "product_id": line.get("product_id", 1),
        "name": line.get("name", "Service"),
        "quantity": line.get("quantity", 1),
        "price_unit": line.get("price_unit", 0)
    }) for line in invoice_lines]

    invoice_data = {
        "partner_id": partner_id,
        "move_type": "out_invoice",
        "invoice_date": datetime.now().strftime("%Y-%m-%d"),
        "invoice_date_due": due_date or (datetime.now().strftime("%Y-%m-%d")),
        "ref": reference,
        "invoice_line_ids": line_data
    }

    invoice_id = client.create("account.move", invoice_data)

    # Create approval file (implement based on your vault path)
    approval_file = f"Pending_Approval/Odoo/INVOICE_{invoice_id}.md"

    return json.dumps({
        "invoice_id": invoice_id,
        "status": "draft_created",
        "approval_file": approval_file
    })


@mcp.tool()
def odoo_post_record(model: str, record_id: int) -> str:
    """Post/confirm a record (requires human approval first)"""
    if DRY_RUN:
        return json.dumps({"dry_run": True})

    client = get_client()
    if model == "account.move":
        result = client.execute(model, "action_post", [record_id])
    else:
        result = client.execute(model, "button_onboard", [record_id])

    return json.dumps({"status": "posted", "result": result})


if __name__ == "__main__":
    mcp.run()  # stdio is default
```
