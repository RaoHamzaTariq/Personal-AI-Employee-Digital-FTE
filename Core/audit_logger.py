"""
Enhanced Audit Logger for HamzAI
Follows the required log format from the COMPLETE_HACKATHON.md guide:
{
  "timestamp": "2026-01-07T10:30:00Z",
  "action_type": "email_send",
  "actor": "claude_code",
  "target": "client@example.com",
  "parameters": {"subject": "Invoice #123"},
  "approval_status": "approved",
  "approved_by": "human",
  "result": "success"
}
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from .config import Config


class AuditLogger:
    """
    Enhanced audit logging system that follows the required format from the hackathon guide.
    Stores logs in /Vault/Logs/YYYY-MM-DD.json and retains for a minimum 90 days.
    """

    def __init__(self, vault_path: Path = Config.VAULT_PATH):
        self.vault_path = vault_path
        self.logs_dir = vault_path / "Logs"
        self.logger = logging.getLogger("HamzAI.AuditLogger")

        # Ensure logs directory exists
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def log_action(
        self,
        action_type: str,
        actor: str,
        target: str,
        parameters: Dict[str, Any],
        approval_status: str = "not_applicable",
        approved_by: str = "system",
        result: str = "success",
        error_message: Optional[str] = None
    ) -> bool:
        """
        Log an action following the required format from the hackathon guide.

        Args:
            action_type: Type of action (e.g., "email_send", "linkedin_post", "payment")
            actor: Who performed the action (e.g., "claude_code", "email_mcp", "orchestrator")
            target: Target of the action (e.g., email address, user ID, URL)
            parameters: Additional parameters for the action
            approval_status: Approval status ("approved", "pending", "rejected", "not_applicable")
            approved_by: Who approved the action ("human", "system", etc.)
            result: Result of the action ("success", "failed", "timeout")
            error_message: Optional error message if result is "failed"
        """
        try:
            # Create log entry following the required format
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "action_type": action_type,
                "actor": actor,
                "target": target,
                "parameters": parameters,
                "approval_status": approval_status,
                "approved_by": approved_by,
                "result": result
            }

            # Add error message if present
            if error_message:
                log_entry["error_message"] = error_message

            # Determine the log file name based on current date
            date_str = datetime.now().strftime('%Y-%m-%d')
            log_file = self.logs_dir / f"{date_str}.json"

            # Read existing logs if file exists
            if log_file.exists():
                try:
                    with log_file.open('r', encoding='utf-8') as f:
                        logs = json.load(f)
                except json.JSONDecodeError:
                    logs = []
            else:
                logs = []

            # Append new log entry
            logs.append(log_entry)

            # Write back to file
            with log_file.open('w', encoding='utf-8') as f:
                json.dump(logs, f, indent=2)

            # Also write to system logger for debugging
            self.logger.info(f"AUDIT: {action_type} -> {target} [{result}]")

            return True

        except Exception as e:
            self.logger.error(f"Failed to write audit log: {e}")
            return False

    def log_email_send(
        self,
        to: str,
        subject: str,
        approval_status: str = "not_applicable",
        approved_by: str = "system",
        result: str = "success",
        error_message: Optional[str] = None
    ) -> bool:
        """Convenience method to log email sending actions."""
        return self.log_action(
            action_type="email_send",
            actor="email_mcp",
            target=to,
            parameters={"subject": subject},
            approval_status=approval_status,
            approved_by=approved_by,
            result=result,
            error_message=error_message
        )

    def log_linkedin_post(
        self,
        post_content: str,
        approval_status: str = "not_applicable",
        approved_by: str = "system",
        result: str = "success",
        error_message: Optional[str] = None
    ) -> bool:
        """Convenience method to log LinkedIn posting actions."""
        return self.log_action(
            action_type="linkedin_post",
            actor="linkedin_mcp",
            target="linkedin",
            parameters={"content_length": len(post_content)},
            approval_status=approval_status,
            approved_by=approved_by,
            result=result,
            error_message=error_message
        )

    def log_facebook_post(
        self,
        post_content: str,
        approval_status: str = "not_applicable",
        approved_by: str = "system",
        result: str = "success",
        error_message: Optional[str] = None
    ) -> bool:
        """Convenience method to log Facebook posting actions."""
        return self.log_action(
            action_type="facebook_post",
            actor="facebook_mcp",
            target="facebook",
            parameters={"content_length": len(post_content)},
            approval_status=approval_status,
            approved_by=approved_by,
            result=result,
            error_message=error_message
        )

    def log_x_post(
        self,
        post_content: str,
        approval_status: str = "not_applicable",
        approved_by: str = "system",
        result: str = "success",
        error_message: Optional[str] = None
    ) -> bool:
        """Convenience method to log X posting actions."""
        return self.log_action(
            action_type="x_post",
            actor="x_mcp",
            target="x",
            parameters={"content_length": len(post_content)},
            approval_status=approval_status,
            approved_by=approved_by,
            result=result,
            error_message=error_message
        )

    def log_payment(
        self,
        amount: float,
        recipient: str,
        approval_status: str = "not_applicable",
        approved_by: str = "system",
        result: str = "success",
        error_message: Optional[str] = None
    ) -> bool:
        """Convenience method to log payment actions."""
        return self.log_action(
            action_type="payment",
            actor="payment_mcp",
            target=recipient,
            parameters={"amount": amount},
            approval_status=approval_status,
            approved_by=approved_by,
            result=result,
            error_message=error_message
        )

    def log_invoice_generation(
        self,
        client: str,
        amount: float,
        approval_status: str = "not_applicable",
        approved_by: str = "system",
        result: str = "success",
        error_message: Optional[str] = None
    ) -> bool:
        """Convenience method to log invoice generation actions."""
        return self.log_action(
            action_type="invoice_generation",
            actor="invoice_processor",
            target=client,
            parameters={"amount": amount},
            approval_status=approval_status,
            approved_by=approved_by,
            result=result,
            error_message=error_message
        )

    def get_logs_for_date(self, date_str: str) -> list:
        """Retrieve logs for a specific date in YYYY-MM-DD format."""
        log_file = self.logs_dir / f"{date_str}.json"
        if log_file.exists():
            try:
                with log_file.open('r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []

    def get_logs_for_period(self, start_date: str, end_date: str) -> list:
        """Retrieve logs for a date range. Format: YYYY-MM-DD."""
        import datetime
        from datetime import timedelta

        start = datetime.datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.datetime.strptime(end_date, '%Y-%m-%d')

        all_logs = []
        current_date = start
        while current_date <= end:
            date_str = current_date.strftime('%Y-%m-%d')
            logs = self.get_logs_for_date(date_str)
            all_logs.extend(logs)
            current_date += timedelta(days=1)

        return all_logs


# Global instance for easy access
audit_logger = AuditLogger()