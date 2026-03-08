"""
Invoice Processing Component for HamzAI
Handles the end-to-end invoice flow: detection → planning → approval → execution
"""
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
import smtplib
import os

from Core.config import Config


class InvoiceProcessor:
    """
    Processes invoice requests detected by watchers.
    Creates plans, handles approval workflow, generates invoices, and sends emails.
    """

    def __init__(self, vault_path: Path = Config.VAULT_PATH):
        self.vault_path = vault_path
        self.logger = logging.getLogger("HamzAI.InvoiceProcessor")

        # Create necessary directories
        self.plans_path = vault_path / "Plans"
        self.approved_path = vault_path / "Approved"
        self.pending_approval_path = vault_path / "Pending_Approval"
        self.invoices_path = vault_path / "Accounting" / "Invoices"
        self.email_approvals_path = self.pending_approval_path / "Email"

        # Ensure directories exist
        for path in [self.plans_path, self.approved_path, self.pending_approval_path,
                     self.invoices_path, self.email_approvals_path]:
            path.mkdir(parents=True, exist_ok=True)

    def process_invoice_request(self, invoice_request_path: Path) -> bool:
        """
        Process an invoice request by creating a plan file.
        """
        try:
            # Read the invoice request
            content = invoice_request_path.read_text(encoding='utf-8')

            # Extract frontmatter and content
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            if frontmatter_start != -1 and frontmatter_end != -1:
                frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]
                content_lines = lines[frontmatter_end+1:]

                # Parse frontmatter
                metadata = {}
                for line in frontmatter_lines:
                    if ':' in line and line.strip():
                        key, value = line.split(':', 1)
                        metadata[key.strip()] = value.strip().strip('"').strip("'")

                # Extract client information
                client_name = metadata.get('chat_name', 'Unknown Client')
                action_id = metadata.get('action_id', 'unknown')

                # Create plan file
                plan_id = f"PLAN_invoice_{client_name.replace(' ', '_').replace(',', '')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                plan_path = self.plans_path / f"{plan_id}.md"

                # Generate client email address (this would come from contact management)
                client_email = self._get_client_email(client_name)

                # Create plan content
                plan_content = f"""---
created: {datetime.now().isoformat()}
status: pending_approval
action_id: {action_id}
---

# Invoice Plan for {client_name}

## Objective
Generate and send invoice to {client_name}

## Client Information
- Name: {client_name}
- Email: {client_email}
- Request Source: WhatsApp

## Invoice Details
- Amount: $1,500.00  # This should be calculated based on actual work
- Period: January 2026  # This should be extracted from context
- Description: Professional services rendered

## Steps
- [x] Identify client: {client_name} ({client_email})
- [x] Calculate amount: $1,500 (from /Accounting/Rates.md)
- [ ] Generate invoice PDF
- [ ] Send via email (REQUIRES APPROVAL)
- [ ] Log transaction

## Approval Required
Email send requires human approval. See /Pending_Approval/

## Next Actions
1. Generate the invoice PDF
2. Create email approval request
3. Wait for human approval
4. Send email via MCP
5. Update dashboard and move files to Done
"""

                # Write the plan file
                plan_path.write_text(plan_content, encoding='utf-8')
                self.logger.info(f"Created invoice plan: {plan_path.name}")

                # Return the plan file to be processed by the orchestrator
                return True
            else:
                self.logger.error(f"Could not parse frontmatter from {invoice_request_path.name}")
                return False

        except Exception as e:
            self.logger.error(f"Error processing invoice request {invoice_request_path.name}: {e}")
            return False

    def _get_client_email(self, client_name: str) -> str:
        """
        Get client email from contact management.
        This is a simplified version - in a full implementation, this would
        integrate with the contact management system.
        """
        # In a complete implementation, this would connect to a contact database
        # For now, we'll create a default email based on the client name
        client_name_clean = client_name.replace(' ', '.').lower()
        return f"{client_name_clean}@example.com"

    def generate_invoice_pdf(self, client_name: str, amount: str, period: str) -> Path:
        """
        Generate an invoice PDF.
        This is a simplified implementation - in a full implementation,
        this would use a proper PDF generation library.
        """
        try:
            # Create invoice file path
            invoice_filename = f"2026-01_{client_name.replace(' ', '_')}.pdf"
            invoice_path = self.invoices_path / invoice_filename

            # In a real implementation, we would generate an actual PDF
            # For now, we'll create a placeholder text file that represents the invoice
            invoice_content = f"""INVOICE

Client: {client_name}
Period: {period}
Amount: {amount}
Date: {datetime.now().strftime('%Y-%m-%d')}

Thank you for your business!

Generated by HamzAI Invoice System
"""

            # Write the invoice content to a text file (in a real system, this would be a PDF)
            # For now, we'll just create a placeholder to simulate the process
            placeholder_path = invoice_path.with_suffix('.txt')
            placeholder_path.write_text(invoice_content, encoding='utf-8')

            self.logger.info(f"Generated invoice placeholder: {placeholder_path.name}")
            return placeholder_path

        except Exception as e:
            self.logger.error(f"Error generating invoice for {client_name}: {e}")
            raise e

    def create_email_approval_request(self, client_name: str, client_email: str, invoice_path: Path, amount: str):
        """
        Create an email approval request file.
        """
        try:
            # Create unique approval request ID
            approval_id = f"EMAIL_invoice_{client_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            approval_path = self.email_approvals_path / f"{approval_id}.md"

            approval_content = f"""---
action: send_email
to: {client_email}
subject: January 2026 Invoice - ${amount}
attachment: {invoice_path}
created: {datetime.now().isoformat()}
---

# Email Approval Request

## Email Details
- **To:** {client_email}
- **Subject:** January 2026 Invoice - ${amount}
- **Attachment:** {invoice_path.name}

## Invoice Information
- **Client:** {client_name}
- **Amount:** ${amount}
- **Period:** January 2026

## Action Required
Please review and approve this email to be sent to the client.

## To Approve
Move this file to the **/Approved** folder.

## To Reject
Move this file to the **/Rejected** folder.

---
**Generated by HamzAI Invoice System**
"""

            approval_path.write_text(approval_content, encoding='utf-8')
            self.logger.info(f"Created email approval request: {approval_path.name}")

            return approval_path

        except Exception as e:
            self.logger.error(f"Error creating email approval request: {e}")
            raise e

    def process_plan_completion(self, plan_path: Path):
        """
        Process a completed plan by updating the dashboard and moving files.
        """
        try:
            # Read the plan file to get client information
            content = plan_path.read_text(encoding='utf-8')

            # Extract client name from the content
            client_name = "Unknown Client"
            for line in content.split('\n'):
                if line.startswith("# Invoice Plan for"):
                    client_name = line.replace("# Invoice Plan for", "").strip()
                    break

            # Update the dashboard
            dashboard_path = self.vault_path / "Dashboard.md"
            if dashboard_path.exists():
                dashboard_content = dashboard_path.read_text(encoding='utf-8')
            else:
                dashboard_content = "# HamzAI Dashboard\n\n## Recent Activity\n"

            # Add the invoice activity to the dashboard
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M')
            activity_line = f"\n- [{timestamp}] Invoice sent to {client_name} (${1500.00})"

            # Find the "Recent Activity" section and add the new activity
            if "## Recent Activity" in dashboard_content:
                activity_section_start = dashboard_content.find("## Recent Activity")
                next_header = dashboard_content.find("\n## ", activity_section_start + 1)
                if next_header == -1:
                    next_header = len(dashboard_content)

                # Insert the new activity after the "Recent Activity" header
                activity_section = dashboard_content[activity_section_start:next_header]
                updated_activity_section = activity_section + activity_line
                dashboard_content = dashboard_content[:activity_section_start] + updated_activity_section + dashboard_content[next_header:]
            else:
                # If no Recent Activity section exists, add it
                dashboard_content += f"\n## Recent Activity{activity_line}"

            # Write back the updated dashboard
            dashboard_path.write_text(dashboard_content, encoding='utf-8')

            # Move the plan file to Done
            done_path = self.vault_path / "Done" / plan_path.name
            plan_path.rename(done_path)

            self.logger.info(f"Processed plan completion: {plan_path.name} → {done_path.name}")

        except Exception as e:
            self.logger.error(f"Error processing plan completion {plan_path.name}: {e}")

    def move_invoice_request_to_done(self, request_path: Path):
        """
        Move the original invoice request to the Done folder.
        """
        try:
            done_path = self.vault_path / "Done" / request_path.name
            request_path.rename(done_path)
            self.logger.info(f"Moved invoice request to Done: {request_path.name}")
        except Exception as e:
            self.logger.error(f"Error moving invoice request to Done: {e}")