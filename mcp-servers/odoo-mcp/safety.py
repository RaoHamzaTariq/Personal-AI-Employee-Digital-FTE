import os
import uuid
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Constants for project structure
VAULT_PATH = Path(os.getenv("VAULT_PATH", "AI_Employee_Vault"))
PENDING_PATH = VAULT_PATH / "Pending_Approval" / "Accounting"
APPROVED_PATH = VAULT_PATH / "Approved" / "Accounting"
LOGS_PATH = VAULT_PATH / "Logs"

class RiskAssessment(BaseModel):
    score: int
    level: str
    requires_approval: bool
    factors: List[str]

class HITLGatekeeper:
    """
    Manages safety boundaries and Human-in-the-Loop approvals for accounting actions.
    """
    def __init__(self):
        PENDING_PATH.mkdir(parents=True, exist_ok=True)
        APPROVED_PATH.mkdir(parents=True, exist_ok=True)
        
    def assess_risk(self, tool_name: str, params: Dict[str, Any]) -> RiskAssessment:
        """Calculate risk score and determining if approval is needed."""
        score = 0
        factors = []
        
        # Base risk by tool
        base_risks = {
            "create_invoice": 20,
            "record_payment": 60,
            "create_expense": 40,
            "get_financial_report": 10,
            "reconcile_bank_statement": 30
        }
        
        base = base_risks.get(tool_name, 50)
        score += base
        factors.append(f"Base tool risk ({tool_name}): {base}")
        
        # Amount-based risk
        amount = params.get("amount", params.get("total", 0))
        if amount > 1000:
            score += 40
            factors.append("Large transaction amount (>$1000): +40")
        elif amount > 100:
            score += 20
            factors.append("Medium transaction amount (>$100): +20")
            
        # Recursive check for payments
        if tool_name == "record_payment":
            if amount > 100:
                score = max(score, 75) # Ensure high risk for large payments
                factors.append("Mandatory HITL for payments >$100")
        
        # Auto-approve small recurring expenses (simulated check)
        is_recurring = params.get("is_recurring", False)
        if tool_name == "create_expense" and amount < 50 and is_recurring:
            score = 10
            factors.append("Auto-approved: Small recurring expense (<$50)")

        level = "low" if score < 30 else "medium" if score < 70 else "high"
        requires_approval = score >= 50
        
        return RiskAssessment(
            score=min(score, 100),
            level=level,
            requires_approval=requires_approval,
            factors=factors
        )

    def create_approval_request(self, tool_name: str, params: Dict[str, Any], risk: RiskAssessment) -> str:
        """Generate a markdown approval file in the vault."""
        approval_id = f"ACC_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        file_path = PENDING_PATH / f"{approval_id}.md"
        
        content = f"""---
type: approval_request
tool: {tool_name}
approval_id: {approval_id}
created: {datetime.now().isoformat()}
risk_score: {risk.score}
risk_level: {risk.level}
status: pending
---

# Accounting Approval Required: {tool_name.replace('_', ' ').title()}

## Risk Assessment
- **Score:** {risk.score}/100
- **Level:** {risk.level.upper()}
- **Factors:**
{chr(10).join([f"  - {f}" for f in risk.factors])}

## Transaction Details
```json
{json.dumps(params, indent=2)}
```

## Consequences
- **If Approved:** The action will be executed in Odoo.
- **If Rejected:** The action will be cancelled and logged.

## To Authorize
Move this file to: `{APPROVED_PATH.relative_to(VAULT_PATH.parent)}`

## To Decline
Move this file to: `AI_Employee_Vault/Rejected/Accounting/`
"""
        file_path.write_text(content)
        return approval_id

    def check_approval(self, approval_id: str) -> bool:
        """Check if an approval file has been moved to the Approved folder."""
        approved_file = APPROVED_PATH / f"{approval_id}.md"
        return approved_file.exists()

    def log_action(self, tool_name: str, params: Dict[str, Any], result: Any, status: str = "success"):
        """Append to the central audit log."""
        log_file = LOGS_PATH / f"accounting_audit_{datetime.now().strftime('%Y%m')}.jsonl"
        entry = {
            "timestamp": datetime.now().isoformat(),
            "tool": tool_name,
            "params": params,
            "result": result,
            "status": status
        }
        with open(log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")
import json
