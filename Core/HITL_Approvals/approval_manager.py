"""
Approval Manager Core for Human-in-the-Loop System
Implements state machine: PENDING → APPROVED/REJECTED/EXPIRED → LOGGED
"""
import json
import uuid
import time
import os
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Dict, Any, Optional, List
import yaml
from dataclasses import dataclass, asdict
from threading import Lock

class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    LOGGED = "logged"

@dataclass
class ApprovalRequest:
    approval_id: str
    action_type: str
    content: Dict[str, Any]
    risk_score: float
    created_at: datetime
    expires_at: datetime
    metadata: Dict[str, Any]
    status: ApprovalStatus = ApprovalStatus.PENDING

class ApprovalManager:
    def __init__(self, vault_path: str = "./AI_Employee_Vault"):
        self.vault_path = Path(vault_path)
        self.pending_dir = self.vault_path / "HITL_Approvals" / "Pending"
        self.approved_dir = self.vault_path / "HITL_Approvals" / "Approved"
        self.rejected_dir = self.vault_path / "HITL_Approvals" / "Rejected"
        self.logs_dir = self.vault_path / "Logs"

        # Create directories if they don't exist
        self.pending_dir.mkdir(parents=True, exist_ok=True)
        self.approved_dir.mkdir(parents=True, exist_ok=True)
        self.rejected_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        self.lock = Lock()

        # Default expiry times
        self.default_expiry = timedelta(hours=24)
        self.high_risk_expiry = timedelta(hours=4)

    def create_approval(self, action_type: str, content: Dict[str, Any], risk_score: float,
                       metadata: Dict[str, Any] = None) -> str:
        """
        Create a new approval request with state machine initialization
        """
        with self.lock:
            approval_id = str(uuid.uuid4())

            # Determine expiry based on risk score
            if risk_score >= 70:  # High risk
                expiry_time = datetime.now() + self.high_risk_expiry
            else:
                expiry_time = datetime.now() + self.default_expiry

            approval_request = ApprovalRequest(
                approval_id=approval_id,
                action_type=action_type,
                content=content,
                risk_score=risk_score,
                created_at=datetime.now(),
                expires_at=expiry_time,
                metadata=metadata or {}
            )

            # Save to pending directory
            file_path = self.pending_dir / f"{approval_id}.json"
            with open(file_path, 'w') as f:
                json.dump({
                    'approval_id': approval_request.approval_id,
                    'action_type': approval_request.action_type,
                    'content': approval_request.content,
                    'risk_score': approval_request.risk_score,
                    'created_at': approval_request.created_at.isoformat(),
                    'expires_at': approval_request.expires_at.isoformat(),
                    'metadata': approval_request.metadata,
                    'status': approval_request.status.value
                }, f, indent=2)

            # Log audit event
            self._log_audit_event(approval_id, "CREATED", action_type, risk_score, "Approval request created")

            return approval_id

    def check_approval(self, approval_id: str) -> ApprovalStatus:
        """
        Check the current status of an approval request
        """
        # First check if it's expired
        status = self._check_expiry(approval_id)
        if status == ApprovalStatus.EXPIRED:
            return status

        # Check in pending directory
        pending_file = self.pending_dir / f"{approval_id}.json"
        if pending_file.exists():
            return ApprovalStatus.PENDING

        # Check in approved directory
        approved_file = self.approved_dir / f"{approval_id}.json"
        if approved_file.exists():
            return ApprovalStatus.APPROVED

        # Check in rejected directory
        rejected_file = self.rejected_dir / f"{approval_id}.json"
        if rejected_file.exists():
            return ApprovalStatus.REJECTED

        # If not found anywhere, consider it logged/processed
        return ApprovalStatus.LOGGED

    def approve(self, approval_id: str, approver: str = None) -> bool:
        """
        Approve an approval request
        """
        with self.lock:
            pending_file = self.pending_dir / f"{approval_id}.json"
            if not pending_file.exists():
                return False

            # Move from pending to approved
            content = json.loads(pending_file.read_text())
            content['status'] = ApprovalStatus.APPROVED.value
            if approver:
                content['approved_by'] = approver
                content['approved_at'] = datetime.now().isoformat()

            approved_file = self.approved_dir / f"{approval_id}.json"
            with open(approved_file, 'w') as f:
                json.dump(content, f, indent=2)

            # Remove from pending
            pending_file.unlink()

            # Log audit event
            risk_score = content.get('risk_score', 0)
            action_type = content.get('action_type', 'unknown')
            self._log_audit_event(approval_id, "APPROVED", action_type, risk_score, f"Approved by {approver or 'unknown'}")

            return True

    def reject(self, approval_id: str, reason: str = None, approver: str = None) -> bool:
        """
        Reject an approval request
        """
        with self.lock:
            pending_file = self.pending_dir / f"{approval_id}.json"
            if not pending_file.exists():
                return False

            # Move from pending to rejected
            content = json.loads(pending_file.read_text())
            content['status'] = ApprovalStatus.REJECTED.value
            if reason:
                content['rejection_reason'] = reason
            if approver:
                content['rejected_by'] = approver
                content['rejected_at'] = datetime.now().isoformat()

            rejected_file = self.rejected_dir / f"{approval_id}.json"
            with open(rejected_file, 'w') as f:
                json.dump(content, f, indent=2)

            # Remove from pending
            pending_file.unlink()

            # Log audit event
            risk_score = content.get('risk_score', 0)
            action_type = content.get('action_type', 'unknown')
            self._log_audit_event(approval_id, "REJECTED", action_type, risk_score,
                                f"Rejected by {approver or 'unknown'}: {reason or 'no reason'}")

            return True

    def revoke(self, approval_id: str, reason: str = None) -> bool:
        """
        Revoke an already approved request
        """
        with self.lock:
            # Check if it's in approved state
            approved_file = self.approved_dir / f"{approval_id}.json"
            if not approved_file.exists():
                return False

            # Move back to pending
            content = json.loads(approved_file.read_text())
            content['status'] = ApprovalStatus.PENDING.value
            content['revoked'] = True
            if reason:
                content['revocation_reason'] = reason
            content['revoked_at'] = datetime.now().isoformat()

            pending_file = self.pending_dir / f"{approval_id}.json"
            with open(pending_file, 'w') as f:
                json.dump(content, f, indent=2)

            # Remove from approved
            approved_file.unlink()

            # Log audit event
            risk_score = content.get('risk_score', 0)
            action_type = content.get('action_type', 'unknown')
            self._log_audit_event(approval_id, "REVOKED", action_type, risk_score,
                                f"Revoked: {reason or 'no reason'}")

            return True

    def execute_approved(self, approval_id: str) -> bool:
        """
        Execute an approved action and mark it as logged
        """
        with self.lock:
            approved_file = self.approved_dir / f"{approval_id}.json"
            if not approved_file.exists():
                return False

            # Read the content
            content = json.loads(approved_file.read_text())

            # Move to a processed state by renaming with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            logged_file = self.approved_dir / f"{approval_id}_executed_{timestamp}.json"
            with open(logged_file, 'w') as f:
                content['status'] = ApprovalStatus.LOGGED.value
                content['executed_at'] = datetime.now().isoformat()
                json.dump(content, f, indent=2)

            # Remove from approved
            approved_file.unlink()

            # Log audit event
            risk_score = content.get('risk_score', 0)
            action_type = content.get('action_type', 'unknown')
            self._log_audit_event(approval_id, "EXECUTED", action_type, risk_score,
                                "Action executed successfully")

            return True

    def _check_expiry(self, approval_id: str) -> ApprovalStatus:
        """
        Check if an approval request has expired
        """
        pending_file = self.pending_dir / f"{approval_id}.json"
        if not pending_file.exists():
            return ApprovalStatus.LOGGED  # Not pending anymore

        content = json.loads(pending_file.read_text())
        expires_at = datetime.fromisoformat(content['expires_at'])

        if datetime.now() > expires_at:
            # Move expired request to pending folder with expired status
            with self.lock:
                content['status'] = ApprovalStatus.EXPIRED.value
                content['expired_at'] = datetime.now().isoformat()

                # Move to rejected since expired requests are effectively rejected
                expired_file = self.rejected_dir / f"{approval_id}_expired.json"
                with open(expired_file, 'w') as f:
                    json.dump(content, f, indent=2)

                # Remove from pending
                pending_file.unlink()

                # Log audit event
                risk_score = content.get('risk_score', 0)
                action_type = content.get('action_type', 'unknown')
                self._log_audit_event(approval_id, "EXPIRED", action_type, risk_score,
                                    "Approval request expired")

            return ApprovalStatus.EXPIRED

        return ApprovalStatus.PENDING

    def _log_audit_event(self, approval_id: str, event_type: str, action_type: str,
                        risk_score: float, message: str):
        """
        Log audit event in immutable JSONL format
        """
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'approval_id': approval_id,
            'event_type': event_type,
            'action_type': action_type,
            'risk_score': risk_score,
            'message': message
        }

        log_file = self.logs_dir / f"approvals_{datetime.now().strftime('%Y-%m-%d')}.jsonl"
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry) + '\n')

    def get_pending_approvals(self) -> List[ApprovalRequest]:
        """
        Get all pending approval requests
        """
        pending_approvals = []

        for file_path in self.pending_dir.glob("*.json"):
            try:
                content = json.loads(file_path.read_text())

                # Check if expired
                expires_at = datetime.fromisoformat(content['expires_at'])
                if datetime.now() > expires_at:
                    continue  # Skip expired ones (they should have been moved)

                approval_request = ApprovalRequest(
                    approval_id=content['approval_id'],
                    action_type=content['action_type'],
                    content=content['content'],
                    risk_score=content['risk_score'],
                    created_at=datetime.fromisoformat(content['created_at']),
                    expires_at=datetime.fromisoformat(content['expires_at']),
                    metadata=content.get('metadata', {}),
                    status=ApprovalStatus(content.get('status', 'pending'))
                )

                pending_approvals.append(approval_request)
            except Exception:
                continue  # Skip malformed files

        return pending_approvals

    def cleanup_expired(self) -> int:
        """
        Clean up expired approval requests
        """
        count = 0
        for file_path in self.pending_dir.glob("*.json"):
            approval_id = file_path.stem
            if self._check_expiry(approval_id) == ApprovalStatus.EXPIRED:
                count += 1
        return count

# Example usage:
if __name__ == "__main__":
    # Example of creating an approval manager and testing its functionality
    manager = ApprovalManager()

    # Create a test approval
    approval_id = manager.create_approval(
        action_type="email_send",
        content={"to": "user@example.com", "subject": "Test email", "body": "This is a test"},
        risk_score=45,
        metadata={"priority": "high", "source": "user_request"}
    )

    print(f"Created approval with ID: {approval_id}")
    print(f"Status: {manager.check_approval(approval_id)}")

    # Approve the approval
    manager.approve(approval_id, approver="human_operator")
    print(f"Status after approval: {manager.check_approval(approval_id)}")

    # Execute the approved action
    manager.execute_approved(approval_id)
    print(f"Status after execution: {manager.check_approval(approval_id)}")