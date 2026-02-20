#!/usr/bin/env python3
"""
HITL Manager - Human-in-the-Loop Approval System for Digital FTE

This module provides a complete implementation of the HITL Gatekeeper system
that ensures no sensitive action executes without explicit, informed, and
revocable human approval.
"""

import asyncio
import json
import os
import uuid
import yaml
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
import time
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    EXECUTED = "executed"
    LOGGED = "logged"


class ApprovalType(Enum):
    PAYMENT = "payment"
    EMAIL_SEND = "email_send"
    LINKEDIN_POST = "linkedin_post"
    FILE_DELETE = "file_delete"
    COMMAND_EXECUTE = "command_execute"
    DATA_EXPORT = "data_export"


class ApprovalRequest:
    def __init__(self, approval_id: str, action_type: str, params: Dict[str, Any],
                 risk_score: int, risk_level: str, context: Dict[str, Any] = None):
        self.approval_id = approval_id
        self.action_type = action_type
        self.params = params
        self.risk_score = risk_score
        self.risk_level = risk_level
        self.context = context or {}
        self.created_at = datetime.now()
        self.expires_at = self.created_at + timedelta(
            hours=int(os.getenv('APPROVAL_EXPIRY_HOURS', '24'))
        )
        self.status = ApprovalStatus.PENDING
        self.approved_at: Optional[datetime] = None
        self.rejected_at: Optional[datetime] = None
        self.executed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'approval_id': self.approval_id,
            'action_type': self.action_type,
            'params': self.params,
            'risk_score': self.risk_score,
            'risk_level': self.risk_level,
            'context': self.context,
            'created_at': self.created_at.isoformat(),
            'expires_at': self.expires_at.isoformat(),
            'status': self.status.value,
            'approved_at': self.approved_at.isoformat() if self.approved_at else None,
            'rejected_at': self.rejected_at.isoformat() if self.rejected_at else None,
            'executed_at': self.executed_at.isoformat() if self.executed_at else None
        }

    def is_expired(self) -> bool:
        return datetime.now() > self.expires_at


class AuditLogger:
    def __init__(self, logs_dir: Path):
        self.logs_dir = logs_dir
        self.log_file = self.logs_dir / f"approvals_{datetime.now().strftime('%Y-%m-%d')}.jsonl"

    async def log_approval_creation(self, approval: ApprovalRequest, risk_result: Dict[str, Any]):
        """Log approval creation"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "approval_created",
            "approval_id": approval.approval_id,
            "action_type": approval.action_type,
            "risk_score": approval.risk_score,
            "risk_level": approval.risk_level,
            "risk_factors": risk_result.get('factors', []),
            "requires_approval": risk_result.get('requires_approval', False),
            "params": self._sanitize_params(approval.params)
        }

        await self._write_log_entry(log_entry)

    async def log_approval_decision(self, approval: ApprovalRequest, decision: str):
        """Log approval decision (approved, rejected, expired)"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": f"approval_{decision}",
            "approval_id": approval.approval_id,
            "action_type": approval.action_type,
            "decision": decision,
            "status": approval.status.value
        }

        await self._write_log_entry(log_entry)

    async def log_execution_result(self, approval_id: str, result: Any, success: bool):
        """Log execution result"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "execution_completed",
            "approval_id": approval_id,
            "success": success,
            "result": str(result) if result else None
        }

        await self._write_log_entry(log_entry)

    async def _write_log_entry(self, entry: Dict[str, Any]):
        """Write log entry to file"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(json.dumps(entry) + '\n')
        except Exception as e:
            logger.error(f"Error writing to audit log: {e}")

    def _sanitize_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive information from params before logging"""
        sanitized = params.copy()
        sensitive_keys = ['password', 'token', 'key', 'secret', 'authorization', 'api_key']

        for key in sensitive_keys:
            if key in sanitized:
                sanitized[key] = '[REDACTED]'

        return sanitized


class RiskCalculator:
    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def calculate_risk(self, action_type: str, params: Dict[str, Any],
                      context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Calculate risk score for an action"""
        context = context or {}
        score = 0
        factors = []

        # Base risk by action type
        type_risk = {
            ApprovalType.PAYMENT.value: 80,
            ApprovalType.EMAIL_SEND.value: 20,
            ApprovalType.LINKEDIN_POST.value: 30,
            ApprovalType.FILE_DELETE.value: 60,
            ApprovalType.COMMAND_EXECUTE.value: 75,
            ApprovalType.DATA_EXPORT.value: 70
        }
        base_risk = type_risk.get(action_type, 50)
        score += base_risk
        factors.append(f"base_type: {base_risk}")

        # Action-specific risk factors
        if action_type == ApprovalType.PAYMENT.value:
            amount = params.get('amount', 0)
            if amount > 1000:
                score += 30
                factors.append("large_amount: 30")
            elif amount > 100:
                score += 15
                factors.append("medium_amount: 15")

        elif action_type in [ApprovalType.EMAIL_SEND.value, ApprovalType.LINKEDIN_POST.value]:
            # Recipient risk
            recipient = params.get('to') or params.get('recipient')
            if recipient and self.is_new_recipient(recipient):
                score += 25
                factors.append("new_recipient: 25")

            # Content risk
            content = params.get('content', '') + params.get('body', '') + params.get('subject', '')
            if self.contains_financial_terms(content):
                score += 20
                factors.append("financial_terms: 20")

            if self.contains_sensitive_data(content):
                score += 40
                factors.append("sensitive_data: 40")

        elif action_type == ApprovalType.FILE_DELETE.value:
            file_path = params.get('path', '')
            if self.is_critical_path(file_path):
                score += 50
                factors.append("critical_path: 50")

        # Context risk
        if self.is_outside_business_hours():
            score += 10
            factors.append("after_hours: 10")

        if context.get('recent_similar_actions', 0) > 5:
            score += 15
            factors.append("high_volume: 15")

        # Normalize to 0-100
        final_score = min(score, 100)

        # Determine risk level
        if final_score < 30:
            risk_level = 'low'
        elif final_score < 70:
            risk_level = 'medium'
        else:
            risk_level = 'high'

        # Determine if approval is required
        approval_required = final_score > 20
        action_rules = self.config.get('action_rules', {})

        # Action-specific overrides
        if action_type in action_rules:
            rules = action_rules[action_type]
            if rules.get('always_requires_approval', False):
                approval_required = True

        return {
            'score': final_score,
            'level': risk_level,
            'factors': factors,
            'requires_approval': approval_required
        }

    def is_new_recipient(self, recipient: str) -> bool:
        """Check if recipient is in address book/known contacts"""
        contacts_file = Path(os.getenv('VAULT_PATH', './AI_Employee_Vault')) / "Config" / "contacts.json"
        if contacts_file.exists():
            try:
                with open(contacts_file, 'r') as f:
                    contacts = json.load(f)
                    return recipient not in contacts
            except:
                pass
        return True  # Assume new if can't check

    def contains_financial_terms(self, content: str) -> bool:
        """Check if content contains financial terms"""
        financial_terms = [
            'payment', 'invoice', 'amount', 'cost', 'price', 'fee', 'expense',
            'budget', 'revenue', 'profit', 'tax', 'billing', 'charge', 'invoice',
            'purchase', 'buy', 'sell', 'investment', 'bank', 'account', 'transfer'
        ]
        content_lower = content.lower()
        return any(term in content_lower for term in financial_terms)

    def contains_sensitive_data(self, content: str) -> bool:
        """Check if content contains sensitive data"""
        import re

        # Check for potential SSN pattern
        ssn_pattern = r'\b\d{3}-\d{2}-\d{4}\b'
        if re.search(ssn_pattern, content):
            return True

        # Check for potential credit card numbers
        cc_pattern = r'\b(?:\d{4}[-\s]?){3}\d{4}\b'
        if re.search(cc_pattern, content):
            return True

        # Check for common sensitive terms
        sensitive_terms = [
            'password', 'secret', 'confidential', 'private', 'sensitive',
            'personal information', 'social security', 'ssn', 'passport',
            'medical record', 'health information', 'financial information'
        ]
        content_lower = content.lower()
        return any(term in content_lower for term in sensitive_terms)

    def is_critical_path(self, file_path: str) -> bool:
        """Check if file path is critical and requires approval"""
        critical_paths = self.config.get('action_rules', {}).get('file_delete', {}).get('critical_paths', [])
        path_obj = Path(file_path)
        return any(str(path_obj).startswith(str(Path(cp))) for cp in critical_paths)

    def is_outside_business_hours(self) -> bool:
        """Check if current time is outside business hours"""
        now = datetime.now()
        current_hour = now.hour

        # Default business hours: 8 AM to 6 PM
        business_start = 8
        business_end = 18

        return current_hour < business_start or current_hour >= business_end


class SafetyConfigManager:
    def __init__(self, config_path: str = "./Config/hitl_config.yaml"):
        self.config_path = Path(config_path)
        self.config = self.load_config()

    def load_config(self) -> Dict[str, Any]:
        """Load safety configuration"""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f).get('hitl_config', {})
        else:
            # Return default configuration
            return self.get_default_config()

    def get_default_config(self) -> Dict[str, Any]:
        """Return default safety configuration"""
        return {
            'default_expiry_hours': 24,
            'max_pending_approvals': 50,

            'risk_levels': {
                'low': {
                    'max_score': 30,
                    'requires_approval': False,
                    'notification': 'log_only'
                },
                'medium': {
                    'max_score': 70,
                    'requires_approval': True,
                    'notification': 'dashboard',
                    'expiry_hours': 24
                },
                'high': {
                    'max_score': 100,
                    'requires_approval': True,
                    'notification': 'immediate',
                    'expiry_hours': 4,
                    'requires_explicit_confirmation': True
                }
            },

            'action_rules': {
                'payment': {
                    'always_requires_approval': True,
                    'min_risk_score': 50,
                    'max_amount_without_approval': 0
                },
                'email_send': {
                    'new_recipient_requires_approval': True,
                    'bulk_send_requires_approval': True,
                    'bulk_threshold': 5
                },
                'linkedin_post': {
                    'always_requires_approval': True,
                    'business_hours_only': True
                },
                'file_delete': {
                    'large_file_threshold_kb': 1000,
                    'critical_paths': ['/config', '/system', '/backup']
                },
                'command_execute': {
                    'dangerous_commands': ['rm -rf', 'format', 'delete', 'destroy'],
                    'system_commands_require_approval': True
                }
            },

            'circuit_breakers': {
                'too_many_approvals': {
                    'threshold': 10,
                    'window': '1_hour',
                    'action': 'pause_and_alert'
                },
                'repeated_rejections': {
                    'threshold': 3,
                    'window': '1_hour',
                    'action': 'escalate_to_human'
                }
            }
        }


class ApprovalManager:
    def __init__(self, vault_path: str = "./AI_Employee_Vault"):
        self.vault_path = Path(vault_path)
        self.pending_dir = self.vault_path / "Pending_Approval"
        self.approved_dir = self.vault_path / "Approved"
        self.rejected_dir = self.vault_path / "Rejected"
        self.logs_dir = self.vault_path / "Logs"

        # Create directories
        for dir_path in [self.pending_dir, self.approved_dir, self.rejected_dir, self.logs_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # Load configuration
        self.config_manager = SafetyConfigManager(self.vault_path / "Config" / "hitl_config.yaml")
        self.config = self.config_manager.config

        # Initialize audit logger
        self.audit_logger = AuditLogger(self.logs_dir)

        # Initialize risk calculator
        self.risk_calculator = RiskCalculator(self.config)

        # Active approvals tracking
        self.active_approvals: Dict[str, ApprovalRequest] = {}

    def calculate_risk(self, action_type: str, params: Dict[str, Any],
                      context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Calculate risk using the risk calculator"""
        return self.risk_calculator.calculate_risk(action_type, params, context)

    def create_approval(self, action_type: str, params: Dict[str, Any],
                       context: Dict[str, Any] = None) -> Optional[str]:
        """Create a new approval request"""
        context = context or {}

        # Calculate risk
        risk_result = self.calculate_risk(action_type, params, context)

        # Check if approval is required
        if not risk_result['requires_approval']:
            logger.info(f"Approval not required for {action_type} (risk score: {risk_result['score']})")
            return None  # No approval needed

        # Check max pending approvals
        pending_count = len(list(self.pending_dir.rglob("*.md")))
        max_pending = self.config.get('max_pending_approvals', 50)
        if pending_count >= max_pending:
            raise Exception(f"Too many pending approvals ({pending_count}). Please process existing approvals first.")

        # Create approval ID
        approval_id = f"{action_type.upper()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6].upper()}"

        # Create approval request
        approval = ApprovalRequest(
            approval_id=approval_id,
            action_type=action_type,
            params=params,
            risk_score=risk_result['score'],
            risk_level=risk_result['level'],
            context=context
        )

        # Create markdown file
        approval_file = self._create_approval_file(approval)

        # Track in active approvals
        self.active_approvals[approval_id] = approval

        # Log the creation
        asyncio.create_task(
            self.audit_logger.log_approval_creation(approval, risk_result)
        )

        logger.info(f"Created approval request {approval_id} for {action_type}")
        return approval_file

    def _create_approval_file(self, approval: ApprovalRequest) -> str:
        """Create the approval markdown file"""
        # Determine the subdirectory based on action type
        action_dir = self._get_action_subdir(approval.action_type)
        approval_dir = self.pending_dir / action_dir
        approval_dir.mkdir(exist_ok=True)

        # Create file path
        file_path = approval_dir / f"{approval.approval_id}.md"

        # Generate content based on action type
        content = self._generate_approval_content(approval)

        # Write the file
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return str(file_path)

    def _get_action_subdir(self, action_type: str) -> str:
        """Get the appropriate subdirectory for an action type"""
        action_mapping = {
            'payment': 'Payment',
            'email_send': 'Email',
            'linkedin_post': 'LinkedIn',
            'file_delete': 'File',
            'command_execute': 'System',
            'data_export': 'Data'
        }
        return action_mapping.get(action_type, 'General')

    def _generate_approval_content(self, approval: ApprovalRequest) -> str:
        """Generate content for approval file based on action type"""
        # Common YAML frontmatter
        frontmatter = f"""---
type: approval_request
action_type: {approval.action_type}
approval_id: {approval.approval_id}
created: {approval.created_at.isoformat()}
expires: {approval.expires_at.isoformat()}
status: pending
risk_score: {approval.risk_score}
risk_level: {approval.risk_level}
---
"""

        # Action-specific content
        if approval.action_type == 'payment':
            content = self._generate_payment_approval_content(approval)
        elif approval.action_type == 'email_send':
            content = self._generate_email_approval_content(approval)
        elif approval.action_type == 'linkedin_post':
            content = self._generate_linkedin_approval_content(approval)
        else:
            content = self._generate_generic_approval_content(approval)

        return frontmatter + content

    def _generate_payment_approval_content(self, approval: ApprovalRequest) -> str:
        """Generate content for payment approval"""
        amount = approval.params.get('amount', 'N/A')
        to = approval.params.get('to', 'N/A')
        reference = approval.params.get('reference', 'N/A')

        return f"""
# ⚠️ HIGH RISK: Payment Authorization Required

## Action Summary
**Type:** Outgoing Payment
**Amount:** ${amount}
**To:** {to}
**Reference:** {reference}
**Reason:** {approval.params.get('reason', 'N/A')}

## Risk Assessment
- **Score:** {approval.risk_score}/100 ({approval.risk_level.upper()})
- **Factors:**
{chr(10).join(f'  - {factor}' for factor in approval.context.get('risk_factors', []))}

## Verification Checklist
- [ ] I recognize this payee
- [ ] The amount matches my records
- [ ] This payment was expected
- [ ] The reference is valid

## Consequences
- **If Approved:** Funds transferred immediately, irreversible
- **If Rejected:** Payment cancelled

## To Proceed
1. Verify details above
2. Check all boxes in verification checklist
3. Move this file to `/Approved/Payment/`

## To Decline
Move this file to `/Rejected/Payment/` and add reason below.

## Notes
[Space for your notes]
"""

    def _generate_email_approval_content(self, approval: ApprovalRequest) -> str:
        """Generate content for email approval"""
        to = approval.params.get('to', 'N/A')
        subject = approval.params.get('subject', 'N/A')
        body_preview = (approval.params.get('body', '')[:200] + '...') if len(approval.params.get('body', '')) > 200 else approval.params.get('body', '')

        return f"""
# Email Send Approval

## Draft Preview
**To:** {to}
**Subject:** {subject}
**From:** Atlas AI on behalf of [Your Name]

---
{body_preview}
---

## Context
- **Trigger:** {approval.context.get('trigger', 'N/A')}
- **Drafted by:** Atlas based on {approval.context.get('source', 'Business_Goals.md')}
- **Similar emails sent:** {approval.context.get('similar_count', 'N/A')} this week

## Risk Factors
{chr(10).join(f'- {factor}' for factor in approval.context.get('risk_factors', []))}

## To Approve
Move to `/Approved/Email/`

## To Edit
1. Move to `/Pending_Approval/Email/EDITED_`
2. Make changes
3. Move to `/Approved/Email/`

## To Reject
Move to `/Rejected/Email/`
"""

    def _generate_linkedin_approval_content(self, approval: ApprovalRequest) -> str:
        """Generate content for LinkedIn post approval"""
        content = approval.params.get('content', '')[:200] + '...' if len(approval.params.get('content', '')) > 200 else approval.params.get('content', '')

        return f"""
# LinkedIn Post Approval

## Post Preview
{content}

## Context
- **Purpose:** {approval.context.get('purpose', 'N/A')}
- **Target Audience:** {approval.context.get('audience', 'N/A')}
- **Similar posts:** {approval.context.get('similar_count', 'N/A')} this month

## Risk Factors
{chr(10).join(f'- {factor}' for factor in approval.context.get('risk_factors', []))}

## To Approve
Move to `/Approved/LinkedIn/`

## To Edit
1. Move to `/Pending_Approval/LinkedIn/EDITED_`
2. Make changes
3. Move to `/Approved/LinkedIn/`

## To Reject
Move to `/Rejected/LinkedIn/`
"""

    def _generate_generic_approval_content(self, approval: ApprovalRequest) -> str:
        """Generate generic approval content"""
        return f"""
# Action Approval Required

## Action Summary
**Type:** {approval.action_type}
**Parameters:** {json.dumps(approval.params, indent=2)}

## Risk Assessment
- **Score:** {approval.risk_score}/100 ({approval.risk_level.upper()})
- **Factors:**
{chr(10).join(f'  - {factor}' for factor in approval.context.get('risk_factors', []))}

## To Approve
Move this file to `/Approved/{self._get_action_subdir(approval.action_type)}/`

## To Reject
Move this file to `/Rejected/{self._get_action_subdir(approval.action_type)}/`
"""

    def monitor_approvals(self) -> List[str]:
        """Monitor for approvals, rejections, and expirations"""
        results = []

        # Check for human approvals/rejections
        results.extend(self._check_for_human_actions())

        # Check for expired approvals
        results.extend(self._check_for_expired_approvals())

        return results

    def _check_for_human_actions(self) -> List[str]:
        """Check for files moved by human to approved/rejected folders"""
        results = []

        # Check approved folders
        for approved_file in self.approved_dir.rglob("*.md"):
            try:
                approval_id = self._extract_approval_id(approved_file.name)
                if approval_id in self.active_approvals:
                    approval = self.active_approvals[approval_id]
                    approval.status = ApprovalStatus.APPROVED
                    approval.approved_at = datetime.now()

                    # Log the approval
                    asyncio.create_task(
                        self.audit_logger.log_approval_decision(approval, 'approved')
                    )

                    results.append(f"Approved: {approval_id}")
            except Exception as e:
                logger.error(f"Error processing approved file {approved_file}: {e}")

        # Check rejected folders
        for rejected_file in self.rejected_dir.rglob("*.md"):
            try:
                approval_id = self._extract_approval_id(rejected_file.name)
                if approval_id in self.active_approvals:
                    approval = self.active_approvals[approval_id]
                    approval.status = ApprovalStatus.REJECTED
                    approval.rejected_at = datetime.now()

                    # Log the rejection
                    asyncio.create_task(
                        self.audit_logger.log_approval_decision(approval, 'rejected')
                    )

                    results.append(f"Rejected: {approval_id}")
            except Exception as e:
                logger.error(f"Error processing rejected file {rejected_file}: {e}")

        return results

    def _check_for_expired_approvals(self) -> List[str]:
        """Check for approvals that have expired"""
        results = []

        for approval_id, approval in list(self.active_approvals.items()):
            if approval.is_expired() and approval.status == ApprovalStatus.PENDING:
                approval.status = ApprovalStatus.EXPIRED

                # Log the expiration
                asyncio.create_task(
                    self.audit_logger.log_approval_decision(approval, 'expired')
                )

                results.append(f"Expired: {approval_id}")

        return results

    def _extract_approval_id(self, filename: str) -> str:
        """Extract approval ID from filename"""
        # Remove .md extension and return the ID part
        if filename.endswith('.md'):
            filename = filename[:-3]
        return filename

    def get_approval_status(self, approval_id: str) -> str:
        """Get the current status of an approval"""
        approval = self.active_approvals.get(approval_id)
        if approval:
            return approval.status.value
        return 'not_found'

    def wait_for_approval(self, approval_id: str, timeout: int = 3600) -> str:
        """Wait for approval decision with timeout"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            # Check approval status
            approval = self.active_approvals.get(approval_id)
            if not approval:
                # Approval not found or already processed
                return 'not_found'

            if approval.status == ApprovalStatus.APPROVED:
                return 'approved'
            elif approval.status in [ApprovalStatus.REJECTED, ApprovalStatus.EXPIRED]:
                return approval.status.value

            # Check for human actions
            self.monitor_approvals()

            # Wait a bit before checking again (avoid busy waiting)
            time.sleep(5)

        # Timeout - approval expires
        return 'timeout'


class HITLManager:
    def __init__(self, vault_path: str = "./AI_Employee_Vault"):
        self.approval_manager = ApprovalManager(vault_path)
        self.vault_path = Path(vault_path)

    async def check_approval_needed(self, action_type: str, params: Dict[str, Any],
                                   context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Check if approval is needed for an action"""
        context = context or {}

        # Calculate risk
        risk_result = self.approval_manager.calculate_risk(action_type, params, context)

        result = {
            'requires_approval': risk_result['requires_approval'],
            'risk_score': risk_result['score'],
            'risk_level': risk_result['level'],
            'risk_factors': risk_result['factors'],
            'approval_file': None
        }

        if result['requires_approval']:
            # Create approval request
            approval_file = self.approval_manager.create_approval(
                action_type, params, context
            )
            result['approval_file'] = approval_file

        return result

    def get_pending_approvals(self) -> List[Dict[str, Any]]:
        """Get list of pending approvals"""
        pending = []
        for approval_id, approval in self.approval_manager.active_approvals.items():
            if approval.status == ApprovalStatus.PENDING and not approval.is_expired():
                pending.append({
                    'approval_id': approval.approval_id,
                    'action_type': approval.action_type,
                    'risk_score': approval.risk_score,
                    'risk_level': approval.risk_level,
                    'created_at': approval.created_at.isoformat(),
                    'expires_at': approval.expires_at.isoformat()
                })
        return pending

    def get_dashboard_status(self) -> Dict[str, Any]:
        """Get status for dashboard display"""
        pending_approvals = self.get_pending_approvals()
        expired_count = sum(1 for approval in self.approval_manager.active_approvals.values()
                           if approval.is_expired() and approval.status == ApprovalStatus.PENDING)

        return {
            'pending_count': len(pending_approvals),
            'expired_count': expired_count,
            'pending_approvals': pending_approvals,
            'last_updated': datetime.now().isoformat()
        }


async def main():
    """Main function for testing the HITL Manager"""
    print("Initializing HITL Manager...")

    hitl_manager = HITLManager()

    # Example: Test payment approval
    print("\nTesting payment approval...")
    payment_params = {
        'to': 'vendor@example.com',
        'amount': 1500,
        'reference': 'Invoice #1234',
        'reason': 'January 2026 services'
    }

    result = await hitl_manager.check_approval_needed('payment', payment_params)
    print(f"Payment approval result: {result}")

    # Example: Test email approval
    print("\nTesting email approval...")
    email_params = {
        'to': 'newclient@example.com',
        'subject': 'Proposal for Q1 Project',
        'body': 'Dear new client, attached is our proposal for the Q1 project...'
    }

    result = await hitl_manager.check_approval_needed('email_send', email_params)
    print(f"Email approval result: {result}")

    # Show dashboard status
    print("\nDashboard status:")
    status = hitl_manager.get_dashboard_status()
    print(json.dumps(status, indent=2))


if __name__ == "__main__":
    asyncio.run(main())