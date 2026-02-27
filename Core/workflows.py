import logging
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

from Core.config import Config

logger = logging.getLogger("HamzAI.WorkflowManager")

class WorkflowManager:
    """
    Orchestrates complex multi-step workflows across different components.
    """
    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.workflow_dir = vault_path / "Config" / "Workflows"
        self.workflow_dir.mkdir(parents=True, exist_ok=True)

    def trigger_invoice_workflow(self, chat_name: str, message: str, customer_id: int):
        """
        Initiates the Invoice request workflow.
        WhatsApp -> Odoo -> Email
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        task_filename = f"WORKFLOW_Invoice_{timestamp}_{chat_name[:10]}.md"
        task_path = Config.NEEDS_ACTION / "Business" / task_filename
        
        content = f"""---
workflow: "invoice_lifecycle"
source: "whatsapp"
chat_name: "{chat_name}"
customer_id: {customer_id}
message: "{message}"
status: "pending"
---

# 🤖 Workflow: Invoice Lifecycle Request
**Request from:** {chat_name}
**Initial Message:** {message}

## Execution Steps
1. [ ] Parse invoice items from message.
2. [ ] Call Odoo `create_invoice` for partner_id: {customer_id}.
3. [ ] If approved, send confirmation email via Gmail.
4. [ ] Notify {chat_name} on WhatsApp with Invoice ID.

## Context
Linked to verified business partner.
"""
        task_path.write_text(content, encoding='utf-8')
        logger.info(f"Triggered Invoice Workflow for {chat_name}")

    def trigger_expense_workflow(self, filename: str, full_path: str):
        """
        Initiates the Expense processing workflow.
        File Drop -> Odoo -> Log
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        task_filename = f"WORKFLOW_Expense_{timestamp}_{filename[:10]}.md"
        task_path = Config.NEEDS_ACTION / "Business" / task_filename
        
        content = f"""---
workflow: "expense_processing"
source: "file_watcher"
receipt_path: "{full_path}"
status: "pending"
---

# 🤖 Workflow: Expense Receipt Processing
**Receipt File:** {filename}

## Execution Steps
1. [ ] Extract Merchant, Date, and Amount from {filename}.
2. [ ] Call Odoo `create_expense` with extracted data.
3. [ ] Move file to `AI_Employee_Vault/Processed/Receipts/`.
4. [ ] Verify audit log entry.
"""
        task_path.write_text(content, encoding='utf-8')
        logger.info(f"Triggered Expense Workflow for {filename}")
