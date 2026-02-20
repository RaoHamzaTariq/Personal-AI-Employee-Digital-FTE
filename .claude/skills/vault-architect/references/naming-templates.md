# Naming Conventions and Template Reference

## File Naming Conventions

### General Pattern
`TYPE_YYYYMMDD_HHMMSS_ID.md`

Where:
- TYPE: Semantic prefix indicating file purpose
- YYYYMMDD: Creation date (20260218)
- HHMMSS: Creation time (143022)
- ID: Unique identifier or descriptive name
- .md: Markdown extension

### Type Prefixes

| Prefix | Purpose | Example |
|--------|---------|---------|
| EMAIL_ | Email processing | `EMAIL_20260218_143022_REPLY_TO_CLIENT.md` |
| LINKEDIN_ | LinkedIn activity | `LINKEDIN_20260218_143533_POST_DRAFT.md` |
| WHATSAPP_ | WhatsApp monitoring | `WHATSAPP_20260218_144044_URGENT_ALERT.md` |
| PLAN_ | Planning documents | `PLAN_20260218_144555_QUARTERLY_GOALS.md` |
| LOG_ | Audit logs | `LOG_20260218_145006_ACTION_TRACE.md` |
| DRAFT_ | Draft content | `DRAFT_20260218_145517_EMAIL_REPLY.md` |
| APPROVAL_ | Pending approval | `APPROVAL_20260218_150028_EXTERNAL_ACTION.md` |
| TASK_ | General tasks | `TASK_20260218_150539_FOLLOW_UP.md` |
| SKILL_ | Skill definitions | `SKILL_20260218_151049_NEW_CAPABILITY.md` |

### Domain-Specific Prefixes

For files in domain-separated folders:
- Personal: `PER_EMAIL_`, `PER_MSG_`, `PER_FILE_`
- Business: `BUS_EMAIL_`, `BUS_LEAD_`, `BUS_CONTENT_`

## Timestamp Formats

### Standard Timestamp
`YYYYMMDD_HHMMSS` (e.g., `20260218_143022`)

### Alternative Formats
- Date only: `YYYYMMDD` (e.g., `20260218`) for daily summaries
- Versioned: `YYYYMMDD_v01` (e.g., `20260218_v01`) for versioned documents

## YAML Frontmatter Templates

### Generic Action Item Template
```yaml
---
id: ACTION_20260218_143022_001
type: task
status: pending
priority: normal
domain: business
created: "2026-02-18T14:30:22Z"
updated: "2026-02-18T14:30:22Z"
assigned_to: Atlas
tags:
  - email
  - client
  - follow-up
dependencies: []
related_to:
  - ACTION_20260217_100000_001
estimated_time: 30
actual_time: 0
approved_by: ""
---
```

### Email Processing Template
```yaml
---
id: EMAIL_20260218_143533_002
type: email
status: pending_approval
priority: high
domain: business
created: "2026-02-18T14:35:33Z"
from: "client@company.com"
to: "me@mycompany.com"
subject: "Urgent: Project Timeline Adjustment Needed"
action_required: "reply"
email_thread_id: "thread_12345"
original_file: "email_raw_20260218.eml"
---
## Summary
Client requesting timeline adjustment for ongoing project due to internal changes.

## Key Points
- Client has undergone organizational restructuring
- Original timeline no longer feasible with new team
- Requesting 2-week extension
- Open to alternative solutions

## Action Plan
1. Acknowledge receipt
2. Propose alternative timeline
3. Offer project review call
4. Confirm next steps

## Draft Response
[Draft response content here]

## Related Items
- Project Plan: PLAN_20260101_090000_PROJECT_X.md
- Previous Email: EMAIL_20260215_160000_CLIENT_MSG.md