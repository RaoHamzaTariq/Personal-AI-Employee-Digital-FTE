# Dashboard Template Reference

This document provides templates and examples for creating effective dashboards for different tiers of the Digital FTE system.

## Bronze Tier Dashboard Template

```markdown
# Atlas Digital FTE Dashboard - Bronze Tier

**Status:** Active | **Last Updated:** YYYY-MM-DD HH:MM:SS | **Current Tier:** Bronze

## System Status
- File Watcher: [Operational] | Last Check: YYYY-MM-DD HH:MM:SS
- Task Processor: [Operational] | Queue: 0 items
- Log System: [Operational] | Last Entry: YYYY-MM-DD HH:MM:SS

## Current Tasks
### Needs Attention (0)
- None

### In Progress (0)
- None

### Completed Today (0)
- None

## System Statistics
- Total Actions Processed: 0
- Success Rate: 100%
- Active Watchers: 1 (File System)
- Average Processing Time: N/A

## Quick Actions
1. [Create New Task]
2. [View System Logs]
3. [Check Company Handbook]
4. [Update Skills]

## Notes
- Bronze tier: File system monitoring only
- No external actions performed
- All processing is simulated
```

## Silver Tier Dashboard Template

```markdown
# Atlas Digital FTE Dashboard - Silver Tier

**Status:** Active | **Last Updated:** 2026-02-18 14:30:00 | **Current Tier:** Silver

## Multi-Source Monitoring Status
- Gmail Watcher: [Operational] | Last Check: 2026-02-18 14:29:45 | Unread: 3 (2 important)
- WhatsApp Watcher: [Operational] | Last Check: 2026-02-18 14:28:30 | Keywords: 0 alerts
- LinkedIn Watcher: [Operational] | Last Check: 2026-02-18 14:27:15 | Messages: 2, Requests: 1
- File System Watcher: [Operational] | Last Check: 2026-02-18 14:30:00

## Action Pipeline
### Needs Attention (4)
- [EMAIL_20260218_120000_CLIENT_INQUIRY.md](../Needs_Action/Business/EMAIL_20260218_120000_CLIENT_INQUIRY.md) - Business - High Priority
- [LINKEDIN_20260218_113000_LEAD_MSG.md](../Needs_Action/Business/LINKEDIN_20260218_113000_LEAD_MSG.md) - Business - Normal Priority
- [FILE_20260218_100000_CONTRACT.md](../Needs_Action/Business/FILE_20260218_100000_CONTRACT.md) - Business - Normal Priority
- [WHATSAPP_20260218_090000_URGENT.md](../Needs_Action/Business/WHATSAPP_20260218_090000_URGENT.md) - Business - High Priority

### Pending Approval (2)
- [EMAIL_20260217_160000_REPLY.md](../Pending_Approval/Email/EMAIL_20260217_160000_REPLY.md) - Email Draft
- [LINKEDIN_20260217_153000_POST.md](../Pending_Approval/LinkedIn/LINKEDIN_20260217_153000_POST.md) - LinkedIn Post

### In Progress (1)
- [PLAN_20260218_130000_QUARTERLY.md](../In_Progress/PLAN_20260218_130000_QUARTERLY.md) - Quarterly Planning

### Completed Today (5)
- [TASK_20260218_080000_STATUS.md](../Done/TASK_20260218_080000_STATUS.md) - Daily Status Report
- [EMAIL_20260217_170000_FOLLOWUP.md](../Done/EMAIL_20260217_170000_FOLLOWUP.md) - Client Follow-up
- [TASK_20260217_163000_SKILL.md](../Done/TASK_20260217_163000_SKILL.md) - Skill Creation
- [FILE_20260217_150000_ANALYSIS.md](../Done/FILE_20260217_150000_ANALYSIS.md) - Document Analysis
- [TASK_20260217_140000_RESEARCH.md](../Done/TASK_20260217_140000_RESEARCH.md) - Market Research

## Domain Distribution
### Personal (1)
- Tasks: 1 | Completed: 0

### Business (6)
- Tasks: 6 | Completed: 4 | Pending: 2

## System Statistics
- Total Actions Processed: 127
- Success Rate: 98.4%
- External Actions: 3 (Emails sent)
- Active Watchers: 4 (Gmail, WhatsApp, LinkedIn, File)
- Approval Queue: 2 items
- Average Processing Time: 4.2 minutes

## Quick Actions
1. [Create New Task]
2. [Review Pending Approvals] - 2 items
3. [Generate LinkedIn Content]
4. [Check Company Handbook]
5. [Update Skills]
6. [View System Logs]

## Alerts
⚠️ High Priority Items: 2 items require immediate attention
🔔 New LinkedIn Connection Request: 1 pending
📧 Important Emails: 2 unread

## Performance Metrics
- Response Time: Average 15 minutes
- Accuracy: 96% (4 errors in 127 actions)
- Efficiency: 89% of tasks completed without human intervention
- Safety: 0 unauthorized actions taken

## Next Scheduled Tasks
- LinkedIn Content Generation: 2026-02-19 09:00:00
- Weekly Report: 2026-02-22 17:00:00
```

## YAML Frontmatter for Dashboard Files

### Dashboard Configuration Template
```yaml
---
id: DASHBOARD_YYYYMMDD_HHMMSS
type: dashboard
status: current
tier: silver
last_updated: "YYYY-MM-DDTHH:MM:SSZ"
refresh_interval: 300
auto_refresh: true
visibility: public
---
```

## Dashboard Component Templates

### Status Badge Template
```
[Operational] [Warning] [Error] [Offline]
```

### Quick Stats Panel
```
┌─────────────────────────────────────────┐
│  Total Tasks: 127        Success Rate:  │
│  Completed: 105             98.4%      │
│  Pending: 15              Errors: 2     │
└─────────────────────────────────────────┘
```

### Priority Indicator
```
🔴 Urgent (3) | 🟡 High (5) | 🟢 Normal (12) | ⚪ Low (8)
```

## Automated Dashboard Updates

The dashboard should be automatically updated whenever:

1. A new item enters a watch queue
2. A task status changes (pending → in progress → completed)
3. A new approval is requested
4. A scheduled report is generated
5. System status changes (service availability)

### Suggested Update Script
```bash
#!/bin/bash
# update_dashboard.sh
# Updates the dashboard with current system status

VAULT_PATH="./AI_Employee_Vault"
DASHBOARD_FILE="$VAULT_PATH/Dashboard.md"

# Count items in each folder
NEEDS_ACTION=$(find "$VAULT_PATH/01_Needs_Action" -name "*.md" -type f | wc -l)
IN_PROGRESS=$(find "$VAULT_PATH/02_In_Progress" -name "*.md" -type f | wc -l)
PENDING_APPROVAL=$(find "$VAULT_PATH/03_Pending_Approval" -name "*.md" -type f | wc -l)
COMPLETED_TODAY=$(find "$VAULT_PATH/05_Done" -name "*$(date +%Y%m%d)*" -name "*.md" -type f | wc -l)

# Update the dashboard with new counts
sed -i "s/### Needs Attention (.*)/### Needs Attention ($NEEDS_ACTION)/" "$DASHBOARD_FILE"
sed -i "s/### In Progress (.*)/### In Progress ($IN_PROGRESS)/" "$DASHBOARD_FILE"
sed -i "s/### Pending Approval (.*)/### Pending Approval ($PENDING_APPROVAL)/" "$DASHBOARD_FILE"
sed -i "s/### Completed Today (.*)/### Completed Today ($COMPLETED_TODAY)/" "$DASHBOARD_FILE"

# Update timestamp
sed -i "s/Last Updated: .*/Last Updated: $(date '+%Y-%m-%d %H:%M:%S')/" "$DASHBOARD_FILE"
```