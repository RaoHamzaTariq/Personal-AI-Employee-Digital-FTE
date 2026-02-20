---
name: hitl-gatekeeper
description: Design and implement bulletproof Human-in-the-Loop safety systems that ensure no sensitive action executes without explicit, informed, and revocable human approval. Use when creating approval workflows, risk assessment systems, and safety boundaries to prevent the Digital FTE from taking irreversible or high-impact actions without human consent. Handles approval workflow design, risk assessment, safety boundary enforcement, audit & compliance, and approval UX.
---

# HITL Gatekeeper

Design and implement bulletproof Human-in-the-Loop safety systems that ensure no sensitive action executes without explicit, informed, and revocable human approval. Create approval workflows, risk assessment systems, and safety boundaries that prevent the Digital FTE from taking irreversible or high-impact actions without human consent.

## When to Use This Skill

Use this skill when you need to:
- Implement approval workflows before sensitive actions execute
- Design risk assessment systems for action categorization
- Create safety boundaries that prevent unauthorized operations
- Build audit and compliance systems for tracking approvals
- Design user-friendly approval interfaces and experiences

## Core Capabilities

### 1. Approval Workflow Design
- **File-Based Approval**: Markdown files moved between folders
- **Notification Systems**: Console, email, mobile push (future)
- **Expiry Mechanisms**: Time-bounded approvals (default 24h)
- **Revocation**: Ability to cancel pending approvals

### 2. Risk Assessment Engine
- **Static Analysis**: Check action type, recipient, amount, content
- **Dynamic Scoring**: Historical patterns, anomaly detection
- **Context Awareness**: Time of day, recent activity, business hours
- **Cumulative Risk**: Multiple small actions = higher risk

### 3. Safety Boundary Enforcement
- **Hard Stops**: Never bypass for certain action types (payments >$100)
- **Soft Checks**: Warnings for unusual but not dangerous actions
- **Automatic Escalation**: Uncertain cases go to human
- **Override Prevention**: Even "admin" can't disable critical safeties

### 4. Audit & Compliance
- **Immutable Logs**: Append-only approval records
- **Non-Repudiation**: Cryptographic signatures (future)
- **Compliance Reporting**: GDPR, SOX, HIPAA considerations
- **Forensic Reconstruction**: Complete history of any decision

### 5. UX for Approval
- **Clear Presentation**: What, why, when, consequences
- **Context Provision**: Full conversation history, related files
- **Easy Actions**: Single command or drag-drop to approve/reject
- **Batch Processing**: Approve multiple related items at once

## Approval State Machine

```
PENDING → APPROVED → EXECUTED → LOGGED
   ↓         ↓
 REJECTED  EXPIRED → LOGGED
```

Transitions:
- `create_approval()`: → PENDING
- `human_approves()`: PENDING → APPROVED
- `human_rejects()`: PENDING → REJECTED
- `timeout()`: PENDING → EXPIRED (after 24h)
- `execute()`: APPROVED → EXECUTED → LOGGED
- `log_rejection()`: REJECTED → LOGGED

## Risk Scoring Algorithm

### Python Implementation
```python
def calculate_risk(action_type, params, context):
    score = 0
    factors = []

    # Base risk by action type
    type_risk = {
        'email_send': 20,
        'email_draft': 5,
        'linkedin_post': 30,
        'linkedin_draft': 10,
        'payment': 80,
        'file_delete': 60,
        'file_move': 10,
        'command_execute': 75,
        'data_export': 70
    }
    score += type_risk.get(action_type, 50)
    factors.append(f"base_type: {type_risk.get(action_type, 50)}")

    # Recipient risk (for communications)
    if 'to' in params and params['to']:
        if is_new_recipient(params['to']):
            score += 25
            factors.append("new_recipient: 25")

        if is_external_domain(params['to']):
            score += 15
            factors.append("external_domain: 15")

    # Content risk
    content = params.get('content', '') + params.get('body', '') + params.get('subject', '')
    if contains_financial_terms(content):
        score += 20
        factors.append("financial_terms: 20")

    if contains_sensitive_data(content):
        score += 40
        factors.append("sensitive_data: 40")

    # Amount risk (for payments)
    amount = params.get('amount', 0)
    if amount > 1000:
        score += 30
        factors.append("large_amount: 30")
    elif amount > 100:
        score += 15
        factors.append("medium_amount: 15")

    # Context risk
    if is_outside_business_hours():
        score += 10
        factors.append("after_hours: 10")

    if context.get('recent_similar_actions', 0) > 5:
        score += 15
        factors.append("high_volume: 15")

    # Normalize to 0-100
    final_score = min(score, 100)

    return {
        'score': final_score,
        'level': 'low' if final_score < 30 else 'medium' if final_score < 70 else 'high',
        'factors': factors,
        'requires_approval': final_score > 20  # Configurable threshold
    }
```

## Approval File Templates

### High-Risk Approval Template (Payments)
```markdown
---
type: approval_request
action_type: payment
approval_id: PAY_YYYYMMDD_HHMMSS_xxxxxx
created: YYYY-MM-DDTHH:MM:SSZ
expires: YYYY-MM-DDTHH:MM:SSZ
status: pending
risk_score: 85
risk_level: high
---

# ⚠️ HIGH RISK: Payment Authorization Required

## Action Summary
**Type:** Outgoing Payment
**Amount:** $1,500.00
**To:** Client A (Bank: XXXX1234)
**Reference:** Invoice #1234
**Reason:** January 2026 services

## Risk Assessment
- **Score:** 85/100 (HIGH)
- **Factors:**
  - Large amount (>$1000): +30
  - New payee (first payment): +25
  - After business hours: +10

## Verification Checklist
- [ ] I recognize this payee
- [ ] The amount matches my records
- [ ] This payment was expected
- [ ] The invoice number is valid

## Consequences
- **If Approved:** Funds transferred immediately, irreversible
- **If Rejected:** Payment cancelled, vendor notified of delay

## To Proceed
1. Verify details above
2. Check all boxes in verification checklist
3. Move this file to `/Approved/Payment/`

## To Decline
Move this file to `/Rejected/Payment/` and add reason below.

## Notes
[Space for your notes]
```

### Medium-Risk Approval Template (Email to New Contact)
```markdown
---
type: approval_request
action_type: email_send
approval_id: EMAIL_YYYYMMDD_HHMMSS_xxxxxx
created: YYYY-MM-DDTHH:MM:SSZ
expires: YYYY-MM-DDTHH:MM:SSZ
status: pending
risk_score: 45
risk_level: medium
---

# Email Send Approval

## Draft Preview
**To:** new.client@example.com
**Subject:** Proposal for Q1 Project
**From:** Atlas AI on behalf of [Your Name]

---
Dear [Name],

Thank you for your interest in our services. Attached is the proposal for Q1...
---

## Context
- **Trigger:** Inquiry via website contact form
- **Drafted by:** Atlas based on Business_Goals.md
- **Similar emails sent:** 3 this week

## Risk Factors
- New recipient (not in address book)
- Contains business proposal (commitment implication)
- Attachment included

## To Approve
Move to `/Approved/Email/`

## To Edit
1. Move to `/Pending_Approval/Email/EDITED_`
2. Make changes
3. Move to `/Approved/Email/`

## To Reject
Move to `/Rejected/Email/`
```

## Safety Configuration Schema

### hitl_config.yaml
```yaml
hitl_config:
  # Global settings
  default_expiry_hours: 24
  max_pending_approvals: 50  # Pause if overwhelmed

  # Risk thresholds
  risk_levels:
    low:
      max_score: 30
      requires_approval: false
      notification: log_only

    medium:
      max_score: 70
      requires_approval: true
      notification: dashboard
      expiry_hours: 24

    high:
      max_score: 100
      requires_approval: true
      notification: immediate
      expiry_hours: 4  # Shorter for high risk
      requires_explicit_confirmation: true  # Check all boxes

  # Action-specific overrides
  action_rules:
    payment:
      always_requires_approval: true
      min_risk_score: 50  # Floor at medium
      max_amount_without_approval: 0  # Always approve

    email_send:
      new_recipient_requires_approval: true
      bulk_send_requires_approval: true  # >5 recipients

    linkedin_post:
      always_requires_approval: true  # Public visibility
      business_hours_only: true

    file_delete:
      large_file_threshold_kb: 1000  # Large files require approval
      critical_paths: ["/config", "/system", "/backup"]

    command_execute:
      dangerous_commands: ["rm -rf", "format", "delete", "destroy"]
      system_commands: ["sudo", "systemctl", "service"]

  # Emergency stops
  circuit_breakers:
    too_many_approvals:
      threshold: 10
      window: 1_hour
      action: pause_and_alert

    repeated_rejections:
      threshold: 3
      window: 1_hour
      action: escalate_to_human

  # Notification settings
  notifications:
    enabled: true
    methods:
      - dashboard
      - email
      - console
    urgency_levels:
      high: immediate
      medium: daily_summary
      low: weekly_summary
```

## Integration Points

- **Orchestrator**: Calls approval_manager.create_approval() before MCP execution
- **MCP Servers**: Check SAFETY_MANIFEST.json for approval requirements
- **Dashboard**: Shows pending approvals count and urgency
- **Logs**: All approval state changes logged to /Logs/approvals_YYYY-MM-DD.jsonl

## Emergency Procedures

### Mass Rejection Scenario
If human rejects 3+ similar approvals in 1 hour:
1. Pause all similar actions
2. Alert: "Pattern detected: Multiple rejections"
3. Suggest rule adjustment or retraining

### Timeout Handling
For expired approvals:
1. Mark as EXPIRED in audit log
2. Notify human of expired approval
3. Allow re-submission if still relevant

## Best Practices

### Security First
- Never bypass approvals for high-risk operations
- Implement defense in depth with multiple safety layers
- Log all actions for audit and compliance
- Encrypt sensitive approval data at rest

### User Experience
- Provide clear context for approval decisions
- Make approval/rejection actions simple and intuitive
- Show consequences of each decision
- Allow batch processing for efficiency

### Reliability
- Implement proper timeout and expiry handling
- Ensure approval system doesn't become a single point of failure
- Provide fallback mechanisms for unavailable approval systems
- Monitor approval queue to prevent bottlenecks

## Validation Checklist

When implementing HITL systems, verify:
- [ ] All high-risk operations require approval
- [ ] Risk scoring algorithm is properly calibrated
- [ ] Approval state machine handles all transitions
- [ ] Expiration and timeout mechanisms work correctly
- [ ] Audit logging captures all relevant information
- [ ] Safety boundaries cannot be bypassed
- [ ] User interface is clear and intuitive
- [ ] Emergency procedures are in place
- [ ] Circuit breakers prevent system overwhelm
- [ ] Integration with MCP servers is complete