---
action_type: "email_draft"
created: "{{timestamp}}"
updated: "{{timestamp}}"
status: "pending_approval"
source: "{{source}}"
priority: "{{priority}}"
domain: "{{domain}}"
approval_metadata:
  requires_review: true
  reviewer: "human"
  approved_by: ""
  approved_at: ""
  original_context: "{{original_context}}"
---

# Action Item: {{title}}

**Type:** {{action_type}}
**Priority:** {{priority}}

## Context
{{context}}

## Draft Content
**To:** {{recipient}}
**Subject:** {{subject}}

{{body}}

## Required Actions
1. Review the draft content above
2. Edit if necessary
3. Move this file to `/Approved/Email/` to execute
4. Or move to `/Rejected/` to discard

## Information for Review
- **Source:** {{source}}
- **Domain:** {{domain}}
- **Original Request:** {{original_request}}
- **Suggested Response Reasoning:** {{reasoning}}

## MCP Execution Details
- **Server:** email
- **Capabilities:** draft, send
- **Rate Limit Status:** OK
- **Expected Delivery:** Upon approval move

---
*This item requires human approval before execution. No action will be taken until this file is moved to the Approved folder.*