# HITL Gatekeeper Skill

This skill provides comprehensive tools for implementing bulletproof Human-in-the-Loop safety systems that ensure no sensitive action executes without explicit, informed, and revocable human approval.

## Overview

The HITL Gatekeeper skill helps create approval workflows, risk assessment systems, and safety boundaries that prevent the Digital FTE from taking irreversible or high-impact actions without human consent. The skill emphasizes:

- File-based approval workflows with markdown templates
- Comprehensive risk assessment with multiple scoring factors
- Safety boundary enforcement with hard stops and circuit breakers
- Complete audit and compliance logging
- User-friendly approval interfaces and experiences

## Key Capabilities

1. **Approval Workflow Design** - File-based systems with expiration and revocation
2. **Risk Assessment Engine** - Static and dynamic scoring with context awareness
3. **Safety Boundary Enforcement** - Hard stops and override prevention
4. **Audit & Compliance** - Immutable logs and forensic reconstruction
5. **UX for Approval** - Clear presentation and easy action interfaces

## Approval State Machine

```
PENDING → APPROVED → EXECUTED → LOGGED
   ↓         ↓
 REJECTED  EXPIRED → LOGGED
```

## Risk Scoring Factors

The system evaluates multiple risk dimensions:
- Base risk by action type
- Recipient and content analysis
- Temporal and contextual factors
- Cumulative and pattern-based risks

## Usage Examples

### Creating an approval request:
```python
from hitl_manager import HITLManager

hitl_manager = HITLManager()

# Check if approval is needed for an action
result = await hitl_manager.check_approval_needed(
    action_type='payment',
    params={
        'to': 'vendor@example.com',
        'amount': 1500,
        'reference': 'Invoice #1234'
    }
)

if result['requires_approval']:
    print(f"Approval created: {result['approval_file']}")
```

### Monitoring pending approvals:
```python
# Get dashboard status
status = hitl_manager.get_dashboard_status()
print(f"Pending approvals: {status['pending_count']}")
```

## Configuration

The system uses a flexible YAML configuration in `Config/hitl_config.yaml` that allows customizing:
- Risk thresholds by level
- Approval requirements by action type
- Expiration times
- Circuit breaker rules

## Assets Included

- `approval_templates` - Predefined templates for different action types
- `hitl_manager.py` - Complete implementation of the approval system

## Integration

The HITL Gatekeeper integrates with:
- MCP servers to enforce approval requirements
- The orchestrator to pause execution until approval
- The vault system for approval file management
- Dashboard for status monitoring