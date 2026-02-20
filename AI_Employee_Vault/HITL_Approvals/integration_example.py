"""
Integration Example for Human-in-the-Loop System
Shows how the orchestrator calls approval check before MCP execution
"""

import json
from datetime import datetime
from typing import Dict, Any
from .approval_manager import ApprovalManager, ApprovalStatus
from .risk_engine import RiskEngine
from .emergency_procedures import EmergencyProcedures

class HITLIntegration:
    def __init__(self, vault_path: str = "./AI_Employee_Vault"):
        self.approval_manager = ApprovalManager(vault_path)
        self.risk_engine = RiskEngine()
        self.emergency_procedures = EmergencyProcedures(vault_path)

    def request_approval(self, action_type: str, content: Dict[str, Any], context: Dict[str, Any] = None) -> str:
        """
        Request approval for an action through the HITL system
        """
        # Calculate risk for the action
        risk_result = self.risk_engine.calculate_risk(action_type, content, context or {})
        risk_score = risk_result['risk_score']

        # Check for bypass attempts
        if self.emergency_procedures.check_bypass_attempt(content):
            self.emergency_procedures.activate_emergency_procedure(
                'bypass_attempt',
                {'content': str(content)}
            )
            raise Exception("Bypass attempt detected - action blocked")

        # Check if system is operational
        if not self.emergency_procedures.is_system_operational():
            raise Exception(f"System in emergency state: {self.emergency_procedures.get_emergency_status()['pause_reason']}")

        # Create approval request
        approval_id = self.approval_manager.create_approval(
            action_type=action_type,
            content=content,
            risk_score=risk_score,
            metadata={
                'risk_assessment': risk_result,
                'context': context or {},
                'requested_at': datetime.now().isoformat()
            }
        )

        # Update risk impact for cumulative tracking
        self.risk_engine.record_risk_impact(risk_score)

        # Log the approval request
        print(f"Approval requested: {approval_id} for {action_type} (risk: {risk_score})")

        return approval_id

    def check_approval_status(self, approval_id: str) -> ApprovalStatus:
        """
        Check the status of an approval request
        """
        return self.approval_manager.check_approval(approval_id)

    def execute_if_approved(self, approval_id: str) -> bool:
        """
        Execute an action if it has been approved
        """
        status = self.check_approval_status(approval_id)

        if status == ApprovalStatus.APPROVED:
            # Execute the approved action
            success = self.approval_manager.execute_approved(approval_id)
            if success:
                print(f"Action {approval_id} executed successfully")
            return success
        elif status == ApprovalStatus.REJECTED:
            print(f"Action {approval_id} was rejected")
            return False
        elif status == ApprovalStatus.EXPIRED:
            print(f"Action {approval_id} has expired")
            return False
        else:
            print(f"Action {approval_id} is still pending approval")
            return False

    def get_pending_approvals_summary(self) -> Dict[str, Any]:
        """
        Get summary of pending approvals for dashboard
        """
        pending_approvals = self.approval_manager.get_pending_approvals()

        summary = {
            'total_pending': len(pending_approvals),
            'by_risk_level': {'low': 0, 'medium': 0, 'high': 0},
            'by_action_type': {},
            'expiring_soon': 0,  # Approvals expiring in next 2 hours
        }

        current_time = datetime.now()
        for approval in pending_approvals:
            # Count by risk level
            risk_level = self._get_risk_level(approval.risk_score)
            summary['by_risk_level'][risk_level] += 1

            # Count by action type
            action_type = approval.action_type
            summary['by_action_type'][action_type] = summary['by_action_type'].get(action_type, 0) + 1

            # Count expiring soon (within 2 hours)
            if (approval.expires_at - current_time).total_seconds() <= 7200:  # 2 hours
                summary['expiring_soon'] += 1

        return summary

    def _get_risk_level(self, risk_score: float) -> str:
        """
        Get risk level based on score
        """
        if risk_score < 30:
            return 'low'
        elif risk_score < 70:
            return 'medium'
        else:
            return 'high'

    def get_emergency_status(self) -> Dict[str, Any]:
        """
        Get current emergency status of the system
        """
        return self.emergency_procedures.get_emergency_status()

    def get_admin_alerts(self) -> list:
        """
        Get alerts that should be sent to administrators
        """
        return self.emergency_procedures.get_alerts_for_admin()


# Example usage for an orchestrator
if __name__ == "__main__":
    # Example of how the orchestrator would integrate with the HITL system
    hitl = HITLIntegration()

    # Example 1: Request approval for an email send
    print("=== Example 1: Email Send Approval ===")
    email_content = {
        'to': 'client@example.com',
        'subject': 'Project Update',
        'body': 'Here is the latest update on our project...'
    }

    # Context information (time-based, volume-based, etc.)
    context = {
        'is_after_hours': False,
        'request_frequency': 'normal',
        'sender_role': 'business'
    }

    approval_id = hitl.request_approval('email_send', email_content, context)
    print(f"Requested approval with ID: {approval_id}")

    # Check status
    status = hitl.check_approval_status(approval_id)
    print(f"Approval status: {status}")

    # Example 2: Request approval for LinkedIn post
    print("\n=== Example 2: LinkedIn Post Approval ===")
    post_content = {
        'content': 'Exciting news about our latest AI project!',
        'hashtags': ['AI', 'Innovation', 'Tech'],
        'scheduled_time': '2023-12-25T10:00:00Z'
    }

    approval_id2 = hitl.request_approval('linkedin_post_schedule', post_content, context)
    print(f"Requested approval with ID: {approval_id2}")

    # Get summary for dashboard
    print("\n=== Pending Approvals Summary ===")
    summary = hitl.get_pending_approvals_summary()
    print(json.dumps(summary, indent=2, default=str))

    # Check emergency status
    print("\n=== Emergency Status ===")
    emergency_status = hitl.get_emergency_status()
    print(json.dumps(emergency_status, indent=2, default=str))

    # Check admin alerts
    print("\n=== Admin Alerts ===")
    alerts = hitl.get_admin_alerts()
    print(f"Number of alerts: {len(alerts)}")
    for alert in alerts:
        print(f"- {alert.get('type')}: {alert.get('description')}")