# HITL Gatekeeper Implementation Patterns

## Approval Manager Module

### Python Implementation

```python
import asyncio
import json
import os
import uuid
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
import yaml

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
        config_path = self.vault_path / "Config" / "hitl_config.yaml"
        if config_path.exists():
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f).get('hitl_config', {})
        else:
            self.config = self._get_default_config()

        # Initialize audit logger
        self.audit_logger = AuditLogger(self.logs_dir)

        # Active approvals tracking
        self.active_approvals: Dict[str, ApprovalRequest] = {}

    def _get_default_config(self) -> Dict[str, Any]:
        return {
            'default_expiry_hours': 24,
            'max_pending_approvals': 50,
            'risk_levels': {
                'low': {'max_score': 30, 'requires_approval': False},
                'medium': {'max_score': 70, 'requires_approval': True, 'expiry_hours': 24},
                'high': {'max_score': 100, 'requires_approval': True, 'expiry_hours': 4}
            },
            'action_rules': {
                'payment': {'always_requires_approval': True},
                'email_send': {'new_recipient_requires_approval': True},
                'linkedin_post': {'always_requires_approval': True}
            }
        }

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
        # This would check against a contacts database/file
        contacts_file = self.vault_path / "Config" / "contacts.json"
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
        return any(path_obj.is_relative_to(Path(cp)) for cp in critical_paths)

    def is_outside_business_hours(self) -> bool:
        """Check if current time is outside business hours"""
        now = datetime.now()
        current_hour = now.hour

        # Default business hours: 8 AM to 6 PM
        business_start = 8
        business_end = 18

        return current_hour < business_start or current_hour >= business_end

    def create_approval(self, action_type: str, params: Dict[str, Any],
                       context: Dict[str, Any] = None) -> Optional[str]:
        """Create a new approval request"""
        context = context or {}

        # Calculate risk
        risk_result = self.calculate_risk(action_type, params, context)

        # Check if approval is required
        if not risk_result['requires_approval']:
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
                results.append(f"Error processing approved file {approved_file}: {e}")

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
                results.append(f"Error processing rejected file {rejected_file}: {e}")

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
            print(f"Error writing to audit log: {e}")

    def _sanitize_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive information from params before logging"""
        sanitized = params.copy()
        sensitive_keys = ['password', 'token', 'key', 'secret', 'authorization', 'api_key']

        for key in sensitive_keys:
            if key in sanitized:
                sanitized[key] = '[REDACTED]'

        return sanitized
```

## Risk Assessment Engine Implementation

### Advanced Risk Calculator

```python
import re
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import hashlib

class AdvancedRiskCalculator:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.risk_history = {}  # Track historical risk patterns

    def calculate_comprehensive_risk(self, action_type: str, params: Dict[str, Any],
                                   context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Calculate comprehensive risk with multiple factors"""
        context = context or {}

        # Initialize result
        result = {
            'base_score': 0,
            'dynamic_score': 0,
            'temporal_score': 0,
            'cumulative_score': 0,
            'total_score': 0,
            'level': 'low',
            'factors': [],
            'requires_approval': False,
            'circuit_breaker_triggered': False
        }

        # 1. Base risk calculation
        result['base_score'] = self._calculate_base_risk(action_type, params)
        result['factors'].append(f"base: {result['base_score']}")

        # 2. Dynamic risk calculation
        result['dynamic_score'] = self._calculate_dynamic_risk(action_type, params, context)
        result['factors'].append(f"dynamic: {result['dynamic_score']}")

        # 3. Temporal risk calculation
        result['temporal_score'] = self._calculate_temporal_risk(context)
        result['factors'].append(f"temporal: {result['temporal_score']}")

        # 4. Cumulative risk calculation
        result['cumulative_score'] = self._calculate_cumulative_risk(action_type, params)
        result['factors'].append(f"cumulative: {result['cumulative_score']}")

        # Calculate total score
        result['total_score'] = min(
            result['base_score'] +
            result['dynamic_score'] +
            result['temporal_score'] +
            result['cumulative_score'],
            100
        )

        # Determine risk level
        if result['total_score'] < 30:
            result['level'] = 'low'
        elif result['total_score'] < 70:
            result['level'] = 'medium'
        else:
            result['level'] = 'high'

        # Check for circuit breaker conditions
        result['circuit_breaker_triggered'] = self._check_circuit_breakers(action_type, params)

        # Determine if approval is required
        approval_threshold = self.config.get('risk_levels', {}).get(result['level'], {}).get('approval_threshold', 20)
        result['requires_approval'] = result['total_score'] >= approval_threshold

        # Apply action-specific overrides
        action_rules = self.config.get('action_rules', {}).get(action_type, {})
        if action_rules.get('always_requires_approval', False):
            result['requires_approval'] = True

        # Add to risk history for cumulative calculations
        self._update_risk_history(action_type, params, result['total_score'])

        return result

    def _calculate_base_risk(self, action_type: str, params: Dict[str, Any]) -> int:
        """Calculate base risk based on action type and parameters"""
        base_risk_map = {
            'payment': 80,
            'email_send': 20,
            'linkedin_post': 30,
            'file_delete': 60,
            'command_execute': 75,
            'data_export': 70,
            'system_config_change': 85,
            'user_account_modify': 65
        }

        base_risk = base_risk_map.get(action_type, 50)

        # Adjust for specific parameters
        if action_type == 'payment':
            amount = params.get('amount', 0)
            if amount > 10000:  # Very large payment
                base_risk += 30
            elif amount > 1000:  # Large payment
                base_risk += 20
            elif amount > 100:  # Medium payment
                base_risk += 10

        elif action_type == 'command_execute':
            command = params.get('command', '').lower()
            dangerous_keywords = ['rm', 'format', 'delete', 'destroy', 'kill', 'shutdown']
            if any(keyword in command for keyword in dangerous_keywords):
                base_risk += 25

        return min(base_risk, 100)

    def _calculate_dynamic_risk(self, action_type: str, params: Dict[str, Any],
                               context: Dict[str, Any]) -> int:
        """Calculate risk based on dynamic factors"""
        dynamic_risk = 0
        factors = []

        # Check for new/unusual recipients
        if action_type in ['email_send', 'payment']:
            recipient = params.get('to') or params.get('recipient')
            if recipient and self._is_unusual_recipient(recipient, context):
                dynamic_risk += 25
                factors.append("unusual_recipient: 25")

        # Check for sensitive content
        content = self._extract_content(params)
        if self._contains_sensitive_information(content):
            dynamic_risk += 30
            factors.append("sensitive_content: 30")

        # Check for unusual timing
        if self._is_unusual_timing(context):
            dynamic_risk += 15
            factors.append("unusual_timing: 15")

        # Check for urgency indicators
        if self._has_urgency_indicators(content):
            dynamic_risk += 10
            factors.append("urgency_indicators: 10")

        return dynamic_risk

    def _calculate_temporal_risk(self, context: Dict[str, Any]) -> int:
        """Calculate risk based on time-related factors"""
        temporal_risk = 0

        # Outside business hours
        if context.get('outside_business_hours', False):
            temporal_risk += 10

        # Weekend
        if context.get('is_weekend', False):
            temporal_risk += 5

        # Holiday period
        if context.get('is_holiday_period', False):
            temporal_risk += 15

        # After long inactivity period
        last_activity = context.get('last_activity', None)
        if last_activity:
            time_since = datetime.now() - datetime.fromisoformat(last_activity)
            if time_since > timedelta(hours=24):
                temporal_risk += 10

        return temporal_risk

    def _calculate_cumulative_risk(self, action_type: str, params: Dict[str, Any]) -> int:
        """Calculate risk based on cumulative patterns"""
        cumulative_risk = 0

        # Get recent actions of the same type
        recent_actions = self._get_recent_actions(action_type, hours=24)
        if len(recent_actions) > 5:  # High frequency
            cumulative_risk += min(len(recent_actions) - 5, 20)  # Max 20 points

        # Get recent actions with same parameters (e.g., same recipient)
        if action_type in ['email_send', 'payment']:
            recipient = params.get('to') or params.get('recipient')
            if recipient:
                similar_actions = self._get_recent_actions_with_param(
                    action_type, 'to', recipient, hours=24
                )
                if len(similar_actions) > 3:
                    cumulative_risk += 10

        # Total amount for payments
        if action_type == 'payment':
            total_amount = sum(
                action.get('amount', 0) for action in
                self._get_recent_actions(action_type, hours=24)
            )
            if total_amount > 5000:
                cumulative_risk += 25
            elif total_amount > 1000:
                cumulative_risk += 15

        return cumulative_risk

    def _check_circuit_breakers(self, action_type: str, params: Dict[str, Any]) -> bool:
        """Check if any circuit breakers should be triggered"""
        # Check for too many actions of same type recently
        recent_actions = self._get_recent_actions(action_type, hours=1)
        if len(recent_actions) >= 10:  # Configurable threshold
            return True

        # Check for repeated rejections
        recent_rejections = self._get_recent_rejections(action_type, hours=1)
        if len(recent_rejections) >= 3:  # Configurable threshold
            return True

        return False

    def _update_risk_history(self, action_type: str, params: Dict[str, Any], risk_score: int):
        """Update risk history for cumulative calculations"""
        # Implementation would store in a database or file system
        # This is a simplified in-memory version
        key = f"{action_type}_{datetime.now().strftime('%Y%m%d')}"
        if key not in self.risk_history:
            self.risk_history[key] = []
        self.risk_history[key].append({
            'params': params,
            'risk_score': risk_score,
            'timestamp': datetime.now().isoformat()
        })

    def _is_unusual_recipient(self, recipient: str, context: Dict[str, Any]) -> bool:
        """Check if recipient is unusual"""
        # Check against known contacts
        known_contacts = context.get('known_contacts', set())
        return recipient not in known_contacts

    def _contains_sensitive_information(self, content: str) -> bool:
        """Check if content contains sensitive information"""
        if not content:
            return False

        # Check for potential PII patterns
        patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b(?:\d{4}[-\s]?){3}\d{4}\b',  # Credit card
            r'\b\d{4}-\d{4}-\d{4}-\d{4}\b',  # Another CC format
        ]

        for pattern in patterns:
            if re.search(pattern, content):
                return True

        # Check for sensitive keywords
        sensitive_keywords = [
            'password', 'secret', 'confidential', 'private', 'sensitive',
            'social security', 'credit card', 'bank account', 'medical record'
        ]

        content_lower = content.lower()
        return any(keyword in content_lower for keyword in sensitive_keywords)

    def _is_unusual_timing(self, context: Dict[str, Any]) -> bool:
        """Check if action is at unusual time"""
        # Check if it's very late at night
        current_hour = context.get('current_hour', datetime.now().hour)
        if current_hour < 6 or current_hour > 22:
            return True

        return False

    def _has_urgency_indicators(self, content: str) -> bool:
        """Check for urgency indicators that might suggest social engineering"""
        if not content:
            return False

        urgency_indicators = [
            'urgent', 'asap', 'immediately', 'right now', 'today', 'by end of day',
            'act now', 'limited time', 'expire', 'deadline', 'final notice'
        ]

        content_lower = content.lower()
        return any(indicator in content_lower for indicator in urgency_indicators)

    def _extract_content(self, params: Dict[str, Any]) -> str:
        """Extract content from parameters"""
        content_fields = ['body', 'content', 'message', 'description', 'subject']
        content_parts = []

        for field in content_fields:
            if field in params and params[field]:
                content_parts.append(str(params[field]))

        return ' '.join(content_parts)

    def _get_recent_actions(self, action_type: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent actions of a specific type"""
        # Simplified - in real implementation, this would query a database
        key = f"{action_type}_{datetime.now().strftime('%Y%m%d')}"
        actions = self.risk_history.get(key, [])

        # Filter by time
        cutoff = datetime.now() - timedelta(hours=hours)
        recent = []
        for action in actions:
            action_time = datetime.fromisoformat(action['timestamp'])
            if action_time >= cutoff:
                recent.append(action)

        return recent

    def _get_recent_actions_with_param(self, action_type: str, param_name: str,
                                      param_value: str, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent actions with a specific parameter value"""
        # Simplified implementation
        all_actions = self._get_recent_actions(action_type, hours)
        return [
            action for action in all_actions
            if action['params'].get(param_name) == param_value
        ]

    def _get_recent_rejections(self, action_type: str, hours: int = 1) -> List[Dict[str, Any]]:
        """Get recently rejected actions"""
        # Simplified implementation
        # In a real system, this would track rejections separately
        return []
```

## Safety Configuration Implementation

```python
import yaml
from pathlib import Path
from typing import Dict, Any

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
            },

            'notifications': {
                'enabled': True,
                'methods': ['dashboard', 'email', 'console'],
                'urgency_levels': {
                    'high': 'immediate',
                    'medium': 'daily_summary',
                    'low': 'weekly_summary'
                }
            }
        }

    def get_risk_threshold(self, risk_level: str) -> int:
        """Get the risk threshold for a specific level"""
        level_config = self.config['risk_levels'].get(risk_level, {})
        return level_config.get('max_score', 30) if risk_level != 'low' else 30

    def get_expiry_hours(self, risk_level: str) -> int:
        """Get expiry hours for a specific risk level"""
        level_config = self.config['risk_levels'].get(risk_level, {})
        return level_config.get('expiry_hours', 24)

    def action_requires_approval(self, action_type: str, risk_score: int) -> bool:
        """Determine if an action requires approval"""
        # First check action-specific rules
        action_rules = self.config['action_rules'].get(action_type, {})
        if action_rules.get('always_requires_approval', False):
            return True

        # Then use risk-based approach
        if risk_score > 20:  # Default threshold
            return True

        return False
```

## Integration Implementation

### Orchestrator Integration

```python
class HITLIntegration:
    def __init__(self, approval_manager: ApprovalManager, config: SafetyConfigManager):
        self.approval_manager = approval_manager
        self.config = config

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

    async def wait_for_approval(self, approval_id: str, timeout: int = 3600) -> str:
        """Wait for approval decision with timeout"""
        import time

        start_time = time.time()

        while time.time() - start_time < timeout:
            # Check approval status
            approval = self.approval_manager.active_approvals.get(approval_id)
            if not approval:
                # Approval not found or already processed
                return 'not_found'

            if approval.status == ApprovalStatus.APPROVED:
                return 'approved'
            elif approval.status in [ApprovalStatus.REJECTED, ApprovalStatus.EXPIRED]:
                return approval.status.value

            # Check for human actions
            self.approval_manager.monitor_approvals()

            # Wait a bit before checking again (avoid busy waiting)
            await asyncio.sleep(5)

        # Timeout - approval expires
        return 'timeout'
```

These implementation patterns provide a comprehensive foundation for building robust HITL safety systems that ensure no sensitive action executes without proper human oversight.