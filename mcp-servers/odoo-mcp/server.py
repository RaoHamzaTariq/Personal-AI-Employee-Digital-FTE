import asyncio
import os
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from mcp.server import Server, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource

# Import our custom components
from client import OdooClient
from safety import HITLGatekeeper

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("odoo-mcp")

# --- Parameter Schemas ---

class CreateInvoiceParams(BaseModel):
    partner_id: int = Field(..., description="Odoo ID of the customer/partner")
    lines: List[Dict[str, Any]] = Field(..., description="Invoice lines: [{'product_id': id, 'quantity': q, 'price_unit': p}]")
    date_due: Optional[str] = Field(None, description="Due date (YYYY-MM-DD)")

class RecordPaymentParams(BaseModel):
    invoice_id: int = Field(..., description="Odoo ID of the invoice")
    amount: float = Field(..., description="Payment amount")
    journal_id: int = Field(..., description="Payment journal ID (e.g., Bank, Cash)")

class CreateExpenseParams(BaseModel):
    amount: float = Field(..., description="Expense amount")
    category: str = Field(..., description="Expense category name")
    receipt_path: Optional[str] = Field(None, description="Path to receipt image in vault")
    is_recurring: bool = Field(False, description="Whether this is a recurring expense")

class FinancialReportParams(BaseModel):
    report_type: str = Field(..., description="Type of report: 'profit_loss', 'balance_sheet', 'aged_receivable'")
    date_from: str = Field(..., description="Start date (YYYY-MM-DD)")
    date_to: str = Field(..., description="End date (YYYY-MM-DD)")

# --- Server Implementation ---

def create_server():
    server = Server("hamzai-odoo-mcp")
    
    # Initialize Odoo Client
    client = OdooClient(
        url=os.getenv("ODOO_URL", "http://localhost:8069"),
        db=os.getenv("ODOO_DB", "postgres"),
        username=os.getenv("ODOO_USERNAME", "odoo"),
        api_key=os.getenv("ODOO_API_KEY", "")
    )
    
    # Initialize Safety Gatekeeper
    gatekeeper = HITLGatekeeper()

    @server.list_tools()
    async def handle_list_tools() -> List[Tool]:
        return [
            Tool(
                name="create_invoice",
                description="Create a new draft invoice in Odoo",
                inputSchema=CreateInvoiceParams.schema()
            ),
            Tool(
                name="record_payment",
                description="Register a payment against an invoice (High Risk)",
                inputSchema=RecordPaymentParams.schema()
            ),
            Tool(
                name="create_expense",
                description="Submit a business expense",
                inputSchema=CreateExpenseParams.schema()
            ),
            Tool(
                name="get_financial_report",
                description="Fetch accounting reports and summaries",
                inputSchema=FinancialReportParams.schema()
            )
        ]

    @server.call_tool()
    async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        try:
            # 1. Safety Assessment
            risk = gatekeeper.assess_risk(name, arguments)
            
            # Check for Dry Run
            if os.getenv("DRY_RUN", "false").lower() == "true":
                return [TextContent(type="text", text=f"[DRY-RUN] Would execute {name} with risk level {risk.level.upper()}.\nFactors: {', '.join(risk.factors)}")]

            # 2. HITL Check
            if risk.requires_approval:
                # In a real MCP, we might pause here or return a special status.
                # For this implementation, we generate the request and return the ID.
                approval_id = gatekeeper.create_approval_request(name, arguments, risk)
                return [TextContent(type="text", text=f"APPROVAL REQUIRED: Action '{name}' is high risk ({risk.level}).\nApproval ID: {approval_id}\nPlease approve the file in AI_Employee_Vault/Pending_Approval/Accounting/ to proceed.")]

            # 3. Execution
            result = None
            if name == "create_invoice":
                # Implementation mapping to Odoo models
                invoice_vals = {
                    "partner_id": arguments["partner_id"],
                    "move_type": "out_invoice",
                    "invoice_date": arguments.get("date_due", ""),
                    "invoice_line_ids": [(0, 0, line) for line in arguments["lines"]]
                }
                result = client.create("account.move", invoice_vals)
            
            elif name == "get_financial_report":
                # Simulated report retrieval
                result = f"Financial Summary for {arguments['report_type']} from {arguments['date_from']} to {arguments['date_to']}: [Simulated Data]"

            else:
                result = f"Successfully called {name} (Simulation Mode for complex logic)"

            # 4. Audit Logging
            gatekeeper.log_action(name, arguments, result)
            
            return [TextContent(type="text", text=f"SUCCESS: {name} executed.\nResult ID/Summary: {result}")]

        except Exception as e:
            logger.error(f"Tool execution failed: {e}")
            return [TextContent(type="text", text=f"ERROR: {str(e)}")]

    return server

async def main():
    server = create_server()
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            NotificationOptions(),
        )

if __name__ == "__main__":
    asyncio.run(main())
