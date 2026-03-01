---
skill_id: 5
name: EmailManagement
version: 1.0.0
tier: silver
status: active
dependencies:
  - mcp_server_smith
  - hitl_gatekeeper
---

# Skill 05: EmailManagement

## Purpose
Draft, send, and manage emails via MCP server with required human approval workflow.

## When to Use
- Reply request detected in Gmail
- New email creation needed based on action item
- Follow-up email generation
- Email organization and labeling
- Draft management in approval queue

## Inputs
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| action_type | string | Yes | Type of action (reply, new_email, followup, organize) |
| context | object | Yes | Original email/thread context |
| recipient | string | Yes | Email recipient (for new emails) |
| subject | string | Yes | Email subject line |
| body | string | Yes | Email body content |
| priority | string | No | Priority level (Normal, High, Urgent) |
| approval_required | boolean | Yes | Whether approval is required (always true in Silver) |

## Outputs
| Field | Type | Description |
|-------|------|-------------|
| draft_status | string | Status of draft creation (success, error) |
| draft_path | string | Path to saved draft in Pending_Approval/Email/ |
| approval_needed | boolean | Always true in Silver tier |
| mcp_response | object | Response from Email MCP server |
| audit_log | object | Audit trail entry |

## Workflow Steps
1. Analyze context and requirements for email
2. Draft email content following communication standards
3. Save draft to `/Pending_Approval/Email/DRAFT_<timestamp>.md`
4. Notify user of pending approval requirement
5. Wait for user to move draft to `/Approved/Email/` folder
6. Execute via Email MCP server when approved
7. Log execution and move original to `/Done/`

## MCP Server Integration
- Uses Email MCP server to handle actual email sending
- Follows approval workflow: Draft → Pending Approval → Execute
- Implements rate limiting (max 10 emails/hour)
- Maintains audit logs for all email actions

## Example Usage
```yaml
# Example input
action_type: "reply"
context:
  original_email_id: "EMAIL_1234567890"
  original_subject: "Project Update Request"
  original_body: "Can you provide an update on the project?"
  original_sender: "client@business.com"
recipient: "client@business.com"
subject: "Re: Project Update Request"
body: "Thank you for your inquiry. We're pleased to report that the project is progressing well and on schedule..."
priority: "High"
approval_required: true

# Example output
draft_status: "success"
draft_path: "/Pending_Approval/Email/DRAFT_20260218_120000.md"
approval_needed: true
mcp_response:
  draft_created: true
  awaiting_approval: true
audit_log:
  timestamp: "2026-02-18T12:00:00Z"
  action: "email_draft_created"
  details: "Draft reply created for client@business.com, awaiting approval"
```

## Error Handling
- MCP server unavailable: Queue email for later execution
- Invalid recipient: Log error, require human review
- Rate limit exceeded: Wait for available quota, notify user
- Approval timeout: Flag for human review
- Authentication failure: Pause service, alert user

## Silver Tier Limitations
- All emails require human approval (no auto-send)
- Rate limited to 10 emails/hour, 50 emails/day
- No email attachments in initial implementation
- Gmail-only support (other providers in Gold tier)