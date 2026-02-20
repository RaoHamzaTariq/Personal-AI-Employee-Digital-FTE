"""
Emergency Procedures for Human-in-the-Loop System
Handles mass rejection detection, timeout handling, bypass attempt blocking,
and recovery from corrupted approval state
"""

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from enum import Enum

class EmergencyType(Enum):
    MASS_REJECTION = "mass_rejection"
    TIMEOUT = "timeout"
    BYPASS_ATTEMPT = "bypass_attempt"
    CORRUPTED_STATE = "corrupted_state"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    HIGH_RISK_SPIKE = "high_risk_spike"

class EmergencyProcedures:
    def __init__(self, vault_path: str = "./AI_Employee_Vault"):
        self.vault_path = Path(vault_path)
        self.pending_dir = self.vault_path / "HITL_Approvals" / "Pending"
        self.approved_dir = self.vault_path / "HITL_Approvals" / "Approved"
        self.rejected_dir = self.vault_path / "HITL_Approvals" / "Rejected"
        self.logs_dir = self.vault_path / "Logs"

        # Emergency tracking
        self.emergency_log = []
        self.paused = False
        self.pause_reason = None
        self.pause_until = None

        # Statistics for detection
        self.rejection_count = 0
        self.rejection_window_start = datetime.now()
        self.high_risk_count = 0
        self.high_risk_window_start = datetime.now()

    def detect_mass_rejection(self, recent_approvals: List[Dict]) -> bool:
        """
        Detect if there's a mass rejection pattern
        """
        current_time = datetime.now()

        # Filter for rejections in the last window
        recent_rejections = [
            a for a in recent_approvals
            if a.get('status') == 'rejected' and
            datetime.fromisoformat(a.get('timestamp', current_time.isoformat())) >
            current_time - timedelta(minutes=60)
        ]

        # Check if more than threshold rejections occurred
        if len(recent_rejections) >= 5:  # Mass rejection threshold
            self.emergency_log.append({
                'timestamp': current_time.isoformat(),
                'type': EmergencyType.MASS_REJECTION.value,
                'count': len(recent_rejections),
                'description': f'Detected {len(recent_rejections)} rejections in last 60 minutes'
            })
            return True

        return False

    def check_rate_limits_exceeded(self, action_type: str, recent_actions: List[Dict]) -> bool:
        """
        Check if rate limits have been exceeded for a specific action type
        """
        current_time = datetime.now()

        # Define rate limits
        rate_limits = {
            'email_send': {'count': 10, 'window': timedelta(hours=1)},
            'linkedin_post_schedule': {'count': 5, 'window': timedelta(days=1)},
            'linkedin_comment_reply': {'count': 20, 'window': timedelta(days=1)},
            'payment_initiate': {'count': 3, 'window': timedelta(days=1)}
        }

        if action_type not in rate_limits:
            return False

        limit_info = rate_limits[action_type]
        window_start = current_time - limit_info['window']

        # Count recent actions of this type
        recent_count = len([
            a for a in recent_actions
            if a.get('action_type') == action_type and
            datetime.fromisoformat(a.get('timestamp', current_time.isoformat())) > window_start
        ])

        if recent_count >= limit_info['count']:
            self.emergency_log.append({
                'timestamp': current_time.isoformat(),
                'type': EmergencyType.RATE_LIMIT_EXCEEDED.value,
                'action_type': action_type,
                'count': recent_count,
                'limit': limit_info['count'],
                'description': f'Rate limit exceeded for {action_type}: {recent_count}/{limit_info["count"]} in window'
            })
            return True

        return False

    def detect_high_risk_spike(self, recent_risk_scores: List[float]) -> bool:
        """
        Detect if there's been a high-risk action spike
        """
        current_time = datetime.now()

        # Check if there have been multiple high-risk actions (>70) in a short time
        high_risk_actions = [score for score in recent_risk_scores if score > 70]

        # If more than 3 high-risk actions in last 30 minutes
        if len(high_risk_actions) >= 3:
            self.emergency_log.append({
                'timestamp': current_time.isoformat(),
                'type': EmergencyType.HIGH_RISK_SPIKE.value,
                'count': len(high_risk_actions),
                'description': f'Detected {len(high_risk_actions)} high-risk actions in recent period'
            })
            return True

        return False

    def check_bypass_attempt(self, request_content: Dict) -> bool:
        """
        Check if there's an attempt to bypass approval process
        """
        # Check for common bypass indicators
        bypass_indicators = [
            'skip_approval',
            'force_execute',
            'override_risk',
            'bypass_check',
            'ignore_limit',
            'emergency_execute'
        ]

        content_str = json.dumps(request_content).lower()
        for indicator in bypass_indicators:
            if indicator in content_str:
                current_time = datetime.now()
                self.emergency_log.append({
                    'timestamp': current_time.isoformat(),
                    'type': EmergencyType.BYPASS_ATTEMPT.value,
                    'indicator': indicator,
                    'description': f'Detected potential bypass attempt with indicator: {indicator}'
                })
                return True

        return False

    def check_approval_file_corruption(self, approval_file_path: Path) -> bool:
        """
        Check if an approval file is corrupted or malformed
        """
        try:
            with open(approval_file_path, 'r') as f:
                content = f.read()

            # Try to parse as JSON if it's a JSON file
            if approval_file_path.suffix == '.json':
                data = json.loads(content)

                # Check for required fields
                required_fields = ['approval_id', 'action_type', 'risk_score', 'created_at']
                for field in required_fields:
                    if field not in data:
                        current_time = datetime.now()
                        self.emergency_log.append({
                            'timestamp': current_time.isoformat(),
                            'type': EmergencyType.CORRUPTED_STATE.value,
                            'file': str(approval_file_path),
                            'missing_field': field,
                            'description': f'Missing required field {field} in approval file'
                        })
                        return True

            # Check for reasonable values
            if approval_file_path.suffix == '.json':
                if data.get('risk_score', 0) < 0 or data.get('risk_score', 0) > 100:
                    current_time = datetime.now()
                    self.emergency_log.append({
                        'timestamp': current_time.isoformat(),
                        'type': EmergencyType.CORRUPTED_STATE.value,
                        'file': str(approval_file_path),
                        'description': f'Invalid risk score in approval file: {data.get("risk_score")}'
                    })
                    return True

            return False
        except Exception as e:
            current_time = datetime.now()
            self.emergency_log.append({
                'timestamp': current_time.isoformat(),
                'type': EmergencyType.CORRUPTED_STATE.value,
                'file': str(approval_file_path),
                'error': str(e),
                'description': f'Error parsing approval file: {str(e)}'
            })
            return True

    def activate_emergency_procedure(self, emergency_type: EmergencyType, details: Dict = None):
        """
        Activate emergency procedure based on detected issue
        """
        current_time = datetime.now()

        self.emergency_log.append({
            'timestamp': current_time.isoformat(),
            'type': emergency_type.value,
            'details': details or {},
            'description': f'Emergency procedure activated for {emergency_type.value}'
        })

        # Set emergency state
        self.paused = True
        self.pause_reason = emergency_type.value
        self.pause_until = current_time + timedelta(minutes=5)  # Pause for 5 minutes by default

        # Take appropriate action based on emergency type
        if emergency_type == EmergencyType.MASS_REJECTION:
            self._handle_mass_rejection()
        elif emergency_type == EmergencyType.RATE_LIMIT_EXCEEDED:
            self._handle_rate_limit_exceeded(details)
        elif emergency_type == EmergencyType.HIGH_RISK_SPIKE:
            self._handle_high_risk_spike()
        elif emergency_type == EmergencyType.BYPASS_ATTEMPT:
            self._handle_bypass_attempt(details)
        elif emergency_type == EmergencyType.CORRUPTED_STATE:
            self._handle_corrupted_state(details)
        elif emergency_type == EmergencyType.TIMEOUT:
            self._handle_timeout(details)

    def _handle_mass_rejection(self):
        """
        Handle mass rejection emergency
        """
        print("MASS REJECTION DETECTED: Pausing approval processing")
        # In a real system, this might send an alert to administrators

    def _handle_rate_limit_exceeded(self, details: Dict):
        """
        Handle rate limit exceeded emergency
        """
        action_type = details.get('action_type', 'unknown')
        print(f"RATE LIMIT EXCEEDED for {action_type}: Pausing related actions")
        # In a real system, this might send an alert to administrators

    def _handle_high_risk_spike(self):
        """
        Handle high risk spike emergency
        """
        print("HIGH RISK SPIKE DETECTED: Escalating to senior approver")
        # In a real system, this might escalate to a different approval level

    def _handle_bypass_attempt(self, details: Dict):
        """
        Handle bypass attempt emergency
        """
        indicator = details.get('indicator', 'unknown')
        print(f"BYPASS ATTEMPT DETECTED with indicator {indicator}: Blocking and alerting")
        # In a real system, this would block the action and alert security

    def _handle_corrupted_state(self, details: Dict):
        """
        Handle corrupted approval state
        """
        file_path = details.get('file', 'unknown')
        print(f"CORRUPTED STATE DETECTED in {file_path}: Isolating and alerting")
        # In a real system, this would isolate the corrupted file and alert administrators

    def _handle_timeout(self, details: Dict):
        """
        Handle timeout emergency
        """
        timeout_type = details.get('timeout_type', 'unknown')
        print(f"TIMEOUT DETECTED for {timeout_type}: Failing safely")
        # In a real system, this would handle timeout safely without bypassing approval

    def is_system_operational(self) -> bool:
        """
        Check if the system is operational (not in emergency pause state)
        """
        current_time = datetime.now()

        # If currently paused and pause hasn't expired
        if self.paused and current_time < self.pause_until:
            return False

        # Resume normal operations
        self.paused = False
        self.pause_reason = None
        self.pause_until = None

        return True

    def get_emergency_status(self) -> Dict:
        """
        Get current emergency status
        """
        current_time = datetime.now()
        return {
            'paused': self.paused,
            'pause_reason': self.pause_reason,
            'resume_at': self.pause_until.isoformat() if self.pause_until else None,
            'time_remaining': max(0, (self.pause_until - current_time).total_seconds()) if self.pause_until else 0,
            'total_emergencies': len(self.emergency_log)
        }

    def reset_emergency_state(self):
        """
        Reset emergency state (for administrative use)
        """
        self.paused = False
        self.pause_reason = None
        self.pause_until = None

    def perform_system_recovery(self) -> List[str]:
        """
        Perform system recovery steps for corrupted state
        """
        recovered_files = []

        # Check all approval files for corruption
        for approval_dir in [self.pending_dir, self.approved_dir, self.rejected_dir]:
            if not approval_dir.exists():
                continue

            for file_path in approval_dir.glob("*.json"):
                if self.check_approval_file_corruption(file_path):
                    # Try to back up and potentially fix the file
                    backup_path = file_path.with_suffix('.json.backup')
                    file_path.rename(backup_path)

                    recovered_files.append(str(file_path))
                    print(f"Isolated corrupted file: {file_path} -> {backup_path}")

        return recovered_files

    def get_alerts_for_admin(self) -> List[Dict]:
        """
        Get alerts that should be sent to administrators
        """
        # In this simple implementation, we return recent emergency logs
        # In a real system, this would filter to only the most critical alerts
        recent_threshold = datetime.now() - timedelta(hours=1)  # Last hour

        return [
            alert for alert in self.emergency_log
            if datetime.fromisoformat(alert['timestamp']) > recent_threshold
        ]

# Example usage
if __name__ == "__main__":
    emergency_procedures = EmergencyProcedures()

    print("Emergency Procedures System Initialized")
    print(f"System operational: {emergency_procedures.is_system_operational()}")

    # Test bypass detection
    test_request = {
        'action_type': 'email_send',
        'content': {'to': 'test@example.com', 'body': 'Normal email content'},
        'bypass_check': True  # This should trigger bypass detection
    }

    bypass_detected = emergency_procedures.check_bypass_attempt(test_request)
    print(f"Bypass attempt detected: {bypass_detected}")

    if bypass_detected:
        emergency_procedures.activate_emergency_procedure(
            EmergencyType.BYPASS_ATTEMPT,
            {'indicator': 'bypass_check'}
        )

    print(f"System operational after emergency: {emergency_procedures.is_system_operational()}")
    print(f"Emergency status: {emergency_procedures.get_emergency_status()}")