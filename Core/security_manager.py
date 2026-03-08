"""
Security Manager for HamzAI
Implements dry-run functionality and security boundaries following the hackathon guidelines.
"""
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from enum import Enum


class ActionType(Enum):
    """Types of actions that require security boundaries."""
    EMAIL_REPLY = "email_reply"
    PAYMENT = "payment"
    SOCIAL_MEDIA = "social_media"
    FILE_OPERATION = "file_operation"


class SecurityBoundaryManager:
    """
    Implements security boundaries and approval workflows based on the hackathon guidelines:

    Action Category          | Auto-Approve Threshold    | Always Require Approval
    Email replies            | To known contacts         | New contacts, bulk sends
    Payments                 | < $50 recurring           | All new payees, > $100
    Social media             | Scheduled posts           | Replies, DMs
    File operations          | Create, read              | Delete, move outside vault
    """

    def __init__(self):
        self.logger = logging.getLogger("HamzAI.SecurityBoundaryManager")
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'

        # Define security policies based on hackathon guidelines
        self.policies = {
            ActionType.EMAIL_REPLY: {
                "auto_approve_known_contacts": True,
                "require_approval_for": ["new_contact", "bulk_send"]
            },
            ActionType.PAYMENT: {
                "auto_approve_threshold": 50.0,  # $50
                "auto_approve_recurring": True,
                "require_approval_for": ["new_payee", "amount_over_100"]
            },
            ActionType.SOCIAL_MEDIA: {
                "auto_approve_scheduled": True,
                "require_approval_for": ["replies", "dms", "live_posts"]
            },
            ActionType.FILE_OPERATION: {
                "auto_approve": ["create", "read"],
                "require_approval_for": ["delete", "move_outside_vault"]
            }
        }

    def should_auto_approve(self, action_type: ActionType, context: Dict[str, Any]) -> bool:
        """
        Determine if an action should be auto-approved based on security policies.

        Args:
            action_type: Type of action being performed
            context: Contextual information about the action

        Returns:
            True if action should be auto-approved, False if requires approval
        """
        try:
            if self.dry_run:
                self.logger.info(f"[DRY RUN] Action {action_type.value} would be evaluated for auto-approval")
                return False  # In dry run, always require approval to see the flow

            policy = self.policies.get(action_type)
            if not policy:
                self.logger.warning(f"No security policy defined for action type: {action_type}")
                return False  # Default to requiring approval if no policy is found

            # Evaluate based on action type
            if action_type == ActionType.EMAIL_REPLY:
                is_known_contact = context.get('is_known_contact', False)
                is_bulk_send = context.get('is_bulk_send', False)

                if not is_known_contact:
                    return False
                if is_bulk_send:
                    return False
                return True

            elif action_type == ActionType.PAYMENT:
                amount = float(context.get('amount', 0))
                is_recurring = context.get('is_recurring', False)
                is_new_payee = context.get('is_new_payee', False)

                if is_new_payee:
                    return False
                if amount > 100:  # Override auto-approve for high amounts
                    return False
                if is_recurring and amount <= 50:
                    return True
                return amount <= 50  # Auto-approve small amounts

            elif action_type == ActionType.SOCIAL_MEDIA:
                post_type = context.get('post_type', 'scheduled')

                if post_type == 'scheduled':
                    return True
                return False  # Replies, DMs require approval

            elif action_type == ActionType.FILE_OPERATION:
                operation = context.get('operation', 'read')

                if operation in policy['auto_approve']:
                    return True
                return False

            # Default to requiring approval if we can't determine
            return False

        except Exception as e:
            self.logger.error(f"Error evaluating auto-approval for {action_type}: {e}")
            return False

    def requires_human_approval(self, action_type: ActionType, context: Dict[str, Any]) -> bool:
        """
        Explicitly check if action requires human approval.

        Args:
            action_type: Type of action being performed
            context: Contextual information about the action

        Returns:
            True if requires human approval, False otherwise
        """
        return not self.should_auto_approve(action_type, context)

    def check_security_violation(self, action_type: ActionType, context: Dict[str, Any]) -> Optional[str]:
        """
        Check if an action violates security policies.

        Args:
            action_type: Type of action being performed
            context: Contextual information about the action

        Returns:
            Error message if security violation detected, None otherwise
        """
        try:
            if action_type == ActionType.FILE_OPERATION:
                operation = context.get('operation', '')
                target_path = context.get('target_path', '')
                vault_path = context.get('vault_path', '')

                if operation == 'delete':
                    return "File deletion requires explicit approval"

                if operation == 'move' and vault_path not in target_path:
                    return "Moving files outside vault is restricted"

            return None  # No violation detected

        except Exception as e:
            self.logger.error(f"Error checking security violation: {e}")
            return f"Security check error: {str(e)}"

    def get_approval_required_message(self, action_type: ActionType, context: Dict[str, Any]) -> str:
        """
        Generate message explaining why approval is required.

        Args:
            action_type: Type of action being performed
            context: Contextual information about the action

        Returns:
            Human-readable explanation
        """
        if action_type == ActionType.EMAIL_REPLY:
            if not context.get('is_known_contact', True):
                return "Email reply to new contact requires approval"
            if context.get('is_bulk_send', False):
                return "Bulk email sending requires approval"

        elif action_type == ActionType.PAYMENT:
            amount = context.get('amount', 0)
            if context.get('is_new_payee', False):
                return "Payment to new payee requires approval"
            if amount > 100:
                return "Payment over $100 requires approval"
            if amount > 50:
                return "Payment over auto-approve threshold requires approval"

        elif action_type == ActionType.SOCIAL_MEDIA:
            post_type = context.get('post_type', 'scheduled')
            if post_type in ['replies', 'dms', 'live']:
                return "Social media replies/DMs require approval"

        return f"Action '{action_type.value}' requires approval based on security policies"


# Global instance for easy access
security_manager = SecurityBoundaryManager()