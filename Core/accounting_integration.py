"""
Accounting Integration for HamzAI
Handles business accounting, invoice processing, and financial tracking with Odoo ERP integration.
"""
import asyncio
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from Core.audit_logger import audit_logger
from Core.security_manager import security_manager, ActionType
from Core.config import Config
from Watchers.base_watcher import BaseWatcher


class AccountingIntegration:
    """Accounting integration module that handles financial operations and Odoo ERP integration."""

    def __init__(self):
        self.logger = logging.getLogger("HamzAI.Accounting")
        self.accounting_dir = Path("AI_Employee_Vault/Accounting")
        self.invoices_dir = self.accounting_dir / "Invoices"
        self.payments_dir = self.accounting_dir / "Payments"
        self.reports_dir = self.accounting_dir / "Reports"
        self.setup_directories()

    def setup_directories(self):
        """Setup required directories for accounting operations."""
        self.accounting_dir.mkdir(parents=True, exist_ok=True)
        self.invoices_dir.mkdir(parents=True, exist_ok=True)
        self.payments_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    async def process_invoice_request(self, partner_id: int, lines: List[Dict], reference: str = None):
        """Process an invoice request with approval workflow."""
        try:
            self.logger.info(f"Processing invoice request for partner {partner_id} with {len(lines)} lines")

            # Calculate total
            total_amount = sum(line["quantity"] * line["price"] for line in lines)

            # Create the invoice in the accounting system
            # In a real implementation, this would call the Odoo MCP server
            result = await self.create_invoice_draft(partner_id, lines, reference)

            self.logger.info(f"Invoice draft created: {result.get('invoice_id', 'Unknown')}")

            # Log the operation
            audit_logger.log_action(
                action_type="accounting_invoice_draft",
                actor="accounting_system",
                target="odoo_integration",
                parameters={"partner_id": partner_id, "total_amount": total_amount},
                approval_status="not_applicable",
                approved_by="system",
                result="success"
            )

            return result

        except Exception as e:
            error_msg = f"Failed to process invoice request: {str(e)}"
            self.logger.error(error_msg)

            audit_logger.log_action(
                action_type="accounting_error",
                actor="accounting_system",
                target="invoice_processing",
                parameters={"partner_id": partner_id, "error": str(e)},
                approval_status="not_applicable",
                approved_by="system",
                result="failed"
            )

            return {"success": False, "error": error_msg}

    async def create_invoice_draft(self, partner_id: int, lines: List[Dict], reference: str = None):
        """Create an invoice draft in the accounting system."""
        try:
            # Security check
            violation = security_manager.check_security_violation(
                ActionType.PAYMENT,
                {"is_payment": True, "operation": "invoice_creation"}
            )
            if violation:
                return {"success": False, "error": violation}

            # Check if approval is required
            total_amount = sum(line["quantity"] * line["price"] for line in lines)
            requires_approval = security_manager.requires_human_approval(
                ActionType.PAYMENT,
                {
                    "amount": total_amount,
                    "operation": "invoice_creation"
                }
            )

            if requires_approval:
                # Create approval request
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                approval_id = f"ACCOUNTING_INVOICE_{timestamp}"

                pending_dir = Path("AI_Employee_Vault/Pending_Approval/Accounting")
                pending_dir.mkdir(parents=True, exist_ok=True)

                approval_file = pending_dir / f"{approval_id}.md"

                approval_content = f"""---
action: accounting_invoice
status: pending_approval
type: invoice_creation
partner_id: {partner_id}
total_amount: {total_amount}
created: {datetime.now().isoformat()}
---

# Accounting Invoice Approval Request

## Invoice Details
- **Partner ID:** {partner_id}
- **Total Amount:** ${total_amount}
- **Lines:** {len(lines)} items
- **Reference:** {reference or 'No Reference'}

## Action Required
Please review this invoice before processing.

### To Approve
Move this file to the **/Approved/Accounting** folder.

### To Reject
Move this file to the **/Rejected/Accounting** folder.

---

**Generated by HamzAI Accounting System**
"""

                approval_file.write_text(approval_content)

                # Log the pending approval
                audit_logger.log_payment(
                    amount=total_amount,
                    recipient=f"Partner {partner_id}",
                    approval_status="pending",
                    approved_by="system",
                    result="approval_required"
                )

                return {
                    "success": True,
                    "message": f"Invoice approval request created: {approval_file.name}",
                    "approval_required": True,
                    "approval_file": str(approval_file)
                }
            else:
                # Process directly without approval
                # In a real implementation, this would call the Odoo MCP server
                # For now, we'll simulate the creation
                invoice_id = f"INV_{timestamp}"

                # Create local invoice record
                invoice_data = {
                    "invoice_id": invoice_id,
                    "partner_id": partner_id,
                    "lines": lines,
                    "total_amount": total_amount,
                    "reference": reference,
                    "status": "draft",
                    "created_at": datetime.now().isoformat()
                }

                invoice_file = self.invoices_dir / f"{invoice_id}.json"
                with open(invoice_file, 'w') as f:
                    json.dump(invoice_data, f, indent=2)

                # Log successful creation
                audit_logger.log_action(
                    action_type="accounting_invoice_created",
                    actor="accounting_system",
                    target="local_accounting",
                    parameters={"invoice_id": invoice_id, "partner_id": partner_id, "total_amount": total_amount},
                    approval_status="auto_approved",
                    approved_by="system",
                    result="success"
                )

                return {
                    "success": True,
                    "invoice_id": invoice_id,
                    "message": f"Invoice created successfully: {invoice_id}"
                }

        except Exception as e:
            error_msg = f"Failed to create invoice draft: {str(e)}"
            self.logger.error(error_msg)
            return {"success": False, "error": error_msg}

    async def process_payment(self, invoice_id: str, amount: float, payment_method: str = "bank_transfer"):
        """Process a payment for an invoice."""
        try:
            self.logger.info(f"Processing payment of ${amount} for invoice {invoice_id}")

            # Security check
            violation = security_manager.check_security_violation(
                ActionType.PAYMENT,
                {"is_payment": True, "amount": amount}
            )
            if violation:
                return {"success": False, "error": violation}

            # Check if approval is required
            requires_approval = security_manager.requires_human_approval(
                ActionType.PAYMENT,
                {
                    "amount": amount,
                    "operation": "payment_processing"
                }
            )

            if requires_approval:
                # Create approval request
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                approval_id = f"ACCOUNTING_PAYMENT_{timestamp}"

                pending_dir = Path("AI_Employee_Vault/Pending_Approval/Accounting")
                pending_dir.mkdir(parents=True, exist_ok=True)

                approval_file = pending_dir / f"{approval_id}.md"

                approval_content = f"""---
action: accounting_payment
status: pending_approval
type: payment_processing
invoice_id: {invoice_id}
amount: {amount}
payment_method: {payment_method}
created: {datetime.now().isoformat()}
---

# Accounting Payment Approval Request

## Payment Details
- **Invoice ID:** {invoice_id}
- **Amount:** ${amount}
- **Payment Method:** {payment_method}

## Action Required
Please review this payment before processing.

### To Approve
Move this file to the **/Approved/Accounting** folder.

### To Reject
Move this file to the **/Rejected/Accounting** folder.

---

**Generated by HamzAI Accounting System**
"""

                approval_file.write_text(approval_content)

                # Log the pending approval
                audit_logger.log_payment(
                    amount=amount,
                    recipient=f"Invoice {invoice_id}",
                    approval_status="pending",
                    approved_by="system",
                    result="approval_required"
                )

                return {
                    "success": True,
                    "message": f"Payment approval request created: {approval_file.name}",
                    "approval_required": True,
                    "approval_file": str(approval_file)
                }
            else:
                # Process payment directly
                # In a real implementation, this would call the Odoo MCP server
                payment_id = f"PMT_{timestamp}"

                # Update invoice status to paid if amount matches
                invoice_file = self.invoices_dir / f"{invoice_id}.json"
                if invoice_file.exists():
                    with open(invoice_file, 'r') as f:
                        invoice_data = json.load(f)

                    if amount >= invoice_data.get('total_amount', 0):
                        invoice_data['status'] = 'paid'
                        invoice_data['payment_id'] = payment_id
                        with open(invoice_file, 'w') as f:
                            json.dump(invoice_data, f, indent=2)

                # Create local payment record
                payment_data = {
                    "payment_id": payment_id,
                    "invoice_id": invoice_id,
                    "amount": amount,
                    "payment_method": payment_method,
                    "status": "completed",
                    "processed_at": datetime.now().isoformat()
                }

                payment_file = self.payments_dir / f"{payment_id}.json"
                with open(payment_file, 'w') as f:
                    json.dump(payment_data, f, indent=2)

                # Log successful payment
                audit_logger.log_payment(
                    amount=amount,
                    recipient=f"Invoice {invoice_id}",
                    approval_status="auto_approved",
                    approved_by="system",
                    result="success"
                )

                return {
                    "success": True,
                    "payment_id": payment_id,
                    "message": f"Payment processed successfully: {payment_id}"
                }

        except Exception as e:
            error_msg = f"Failed to process payment: {str(e)}"
            self.logger.error(error_msg)
            return {"success": False, "error": error_msg}

    async def generate_financial_report(self, period: str = "monthly"):
        """Generate financial reports."""
        try:
            self.logger.info(f"Generating {period} financial report")

            # Collect financial data
            invoices = self.get_invoices_for_period(period)
            payments = self.get_payments_for_period(period)

            # Calculate financial metrics
            total_revenue = sum(inv.get('total_amount', 0) for inv in invoices if inv.get('status') == 'paid')
            total_outstanding = sum(inv.get('total_amount', 0) for inv in invoices if inv.get('status') == 'draft')
            total_payments = sum(pmt.get('amount', 0) for pmt in payments)

            report_data = {
                "report_type": "financial_summary",
                "period": period,
                "generated_at": datetime.now().isoformat(),
                "metrics": {
                    "total_revenue": total_revenue,
                    "total_outstanding": total_outstanding,
                    "total_payments": total_payments,
                    "invoice_count": len(invoices),
                    "payment_count": len(payments)
                },
                "invoices": invoices,
                "payments": payments
            }

            # Create report file
            report_file = self.reports_dir / f"financial_report_{period}_{datetime.now().strftime('%Y%m%d')}.json"
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2)

            self.logger.info(f"Financial report generated: {report_file.name}")

            # Log the report generation
            audit_logger.log_action(
                action_type="accounting_report_generated",
                actor="accounting_system",
                target="financial_reporting",
                parameters={"report_type": "financial_summary", "period": period},
                approval_status="not_applicable",
                approved_by="system",
                result="success"
            )

            return {"success": True, "report_file": str(report_file)}

        except Exception as e:
            error_msg = f"Failed to generate financial report: {str(e)}"
            self.logger.error(error_msg)
            return {"success": False, "error": error_msg}

    def get_invoices_for_period(self, period: str) -> List[Dict]:
        """Get invoices for a specific period."""
        invoices = []
        for invoice_file in self.invoices_dir.glob("*.json"):
            with open(invoice_file, 'r') as f:
                invoice_data = json.load(f)
                invoices.append(invoice_data)
        return invoices

    def get_payments_for_period(self, period: str) -> List[Dict]:
        """Get payments for a specific period."""
        payments = []
        for payment_file in self.payments_dir.glob("*.json"):
            with open(payment_file, 'r') as f:
                payment_data = json.load(f)
                payments.append(payment_data)
        return payments

    async def reconcile_accounts(self):
        """Reconcile accounts and check for discrepancies."""
        try:
            self.logger.info("Starting account reconciliation")

            # Compare invoices and payments
            invoices = self.get_invoices_for_period("all")
            payments = self.get_payments_for_period("all")

            # Identify outstanding invoices
            outstanding_invoices = [inv for inv in invoices if inv.get('status') == 'draft' or inv.get('status') == 'sent']

            # Identify unallocated payments
            invoice_ids = [inv.get('invoice_id') for inv in invoices]
            payments_with_invoice = [pmt for pmt in payments if pmt.get('invoice_id') in invoice_ids]
            unallocated_payments = [pmt for pmt in payments if pmt.get('invoice_id') not in invoice_ids]

            reconciliation_report = {
                "generated_at": datetime.now().isoformat(),
                "outstanding_invoices": len(outstanding_invoices),
                "unallocated_payments": len(unallocated_payments),
                "total_outstanding_amount": sum(inv.get('total_amount', 0) for inv in outstanding_invoices),
                "total_unallocated_amount": sum(pmt.get('amount', 0) for pmt in unallocated_payments),
                "details": {
                    "outstanding_invoices": outstanding_invoices,
                    "unallocated_payments": unallocated_payments
                }
            }

            # Create reconciliation report
            report_file = self.reports_dir / f"reconciliation_report_{datetime.now().strftime('%Y%m%d')}.json"
            with open(report_file, 'w') as f:
                json.dump(reconciliation_report, f, indent=2)

            self.logger.info(f"Account reconciliation completed: {report_file.name}")

            # Log the reconciliation
            audit_logger.log_action(
                action_type="accounting_reconciliation",
                actor="accounting_system",
                target="financial_reconciliation",
                parameters={"outstanding_invoices": len(outstanding_invoices)},
                approval_status="not_applicable",
                approved_by="system",
                result="success"
            )

            return {"success": True, "report_file": str(report_file)}

        except Exception as e:
            error_msg = f"Failed to reconcile accounts: {str(e)}"
            self.logger.error(error_msg)
            return {"success": False, "error": error_msg}


# Global accounting integration instance
accounting_integration = AccountingIntegration()


async def main():
    """Main entry point for testing accounting integration."""
    print("Testing Accounting Integration...")

    # Example usage
    result = await accounting_integration.process_invoice_request(
        partner_id=1,
        lines=[
            {"product_id": 1, "quantity": 2, "price": 100.0},
            {"product_id": 2, "quantity": 1, "price": 50.0}
        ],
        reference="Test Invoice"
    )

    print(f"Invoice processing result: {result}")


if __name__ == "__main__":
    asyncio.run(main())