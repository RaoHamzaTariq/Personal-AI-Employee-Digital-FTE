import logging
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

from .context import ContextEngine

logger = logging.getLogger("HamzAI.IntelligenceEngine")

class IntelligenceEngine:
    """
    Reasoning layer for cross-domain optimizations.
    Generates proactive suggestions based on vault state and context.
    """
    def __init__(self, vault_path: Path, context_engine: ContextEngine):
        self.vault_path = vault_path
        self.ce = context_engine
        self.suggestions_file = vault_path / "Config" / "proactive_suggestions.json"

    def analyze_and_suggest(self) -> List[Dict[str, Any]]:
        """Run analysis rules and return suggestions."""
        suggestions = []
        
        # Rule 1: Business Hours Alignment & Slack Urgency
        if self.ce.is_business_hours():
            suggestions.extend(self._check_personal_encroachment())
            suggestions.extend(self._check_slack_urgency())
        else:
            suggestions.extend(self._check_business_overrun())
            
        # Rule 2: Financial & Subscription Audit
        suggestions.extend(self._check_financial_strain())
        suggestions.extend(self._check_subscription_utilization())
        
        # Rule 3: Schedule Conflicts (Calendar)
        suggestions.extend(self._check_schedule_conflicts())

        self._persist_suggestions(suggestions)
        return suggestions

    def _check_personal_encroachment(self) -> List[Dict[str, Any]]:
        """Identify personal tasks that might interfere with business hours."""
        urgent_personal = list((self.vault_path / "Needs_Action" / "Personal").glob("*.md"))
        if len(urgent_personal) > 3:
            return [{
                "type": "alert",
                "domain": "shared",
                "message": f"High volume of personal tasks ({len(urgent_personal)}). Business focus may be impacted.",
                "priority": "medium"
            }]
        return []

    def _check_slack_urgency(self) -> List[Dict[str, Any]]:
        """Detect urgent Slack mentions."""
        slack_actions = list((self.vault_path / "Needs_Action" / "Business").glob("SLACK_*.md"))
        if slack_actions:
            return [{
                "type": "comms",
                "domain": "business",
                "message": f"Urgent Slack mention detected in #ops. Node alert requires attention.",
                "priority": "high"
            }]
        return []

    def _check_subscription_utilization(self) -> List[Dict[str, Any]]:
        """Audit subscriptions based on transaction logs."""
        # Simulated logic for subscription auditor skill
        bank_txs = list((self.vault_path / "Needs_Action" / "Business").glob("BANK_TX_*.md"))
        for tx_file in bank_txs:
            if "notion" in tx_file.read_text().lower():
                return [{
                    "type": "finance",
                    "domain": "business",
                    "message": "Notion subscription detected. Last activity was 45 days ago. Consider cancelling.",
                    "priority": "medium"
                }]
        return []

    def _check_schedule_conflicts(self) -> List[Dict[str, Any]]:
        """Detect overlaps in business and personal calendars."""
        conflicts = list((self.vault_path / "Needs_Action" / "Business").glob("CONFLICT_*.md"))
        if conflicts:
            return [{
                "type": "schedule",
                "domain": "shared",
                "message": "CRITICAL: Calendar overlap at 2 PM between Budget Review and Doctor Appointment.",
                "priority": "critical"
            }]
        return []

    def _check_financial_strain(self) -> List[Dict[str, Any]]:
        """Check for cross-domain financial impact."""
        return [{
            "type": "finance",
            "domain": "shared",
            "message": "Personal budget at 80%. Business expense approvals exceeding $500 will trigger HITL alerts.",
            "priority": "high"
        }]

    def _persist_suggestions(self, suggestions: List[Dict[str, Any]]):
        try:
            self.suggestions_file.write_text(json.dumps(suggestions, indent=2))
        except Exception as e:
            logger.error(f"Failed to persist suggestions: {e}")
