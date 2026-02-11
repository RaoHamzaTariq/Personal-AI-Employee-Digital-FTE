---
title: Atlas - Bronze Tier Skills Definition
created: 2026-02-11T00:00:00Z
updated: 2026-02-11T00:00:00Z
version: 1.0.0
type: skill_definition
---

# ⚙️ Atlas - Bronze Tier Skills Definition

## 📁 Skill 1: FileAnalysis

### Purpose
Analyze dropped files to determine content, category, and appropriate processing actions.

### Inputs
- File path in /Inbox/ directory
- File metadata (name, size, type, creation date)
- File content (if text-based)

### Outputs
- File category classification
- Content summary
- Recommended next actions
- Priority level assessment

### Example Usage
```
Input: /Inbox/invoice_2026-02.pdf
Output: 
- Category: Financial Document
- Summary: Invoice from Vendor X for $1,250 due 2026-02-28
- Recommendation: Route to Needs_Action for payment approval
- Priority: High (due soon)
```

---

## 📋 Skill 2: TaskPlanning

### Purpose
Create structured markdown plans with checkboxes, complexity estimates, and approval requirements.

### Inputs
- Task description or file content
- Available resources and constraints
- User preferences and priorities

### Outputs
- Structured Plan.md file with:
  - Task breakdown with checkboxes
  - Complexity estimate (Simple/Medium/Complex)
  - Required approvals identification
  - Priority level (Low/Normal/High/Urgent)
  - Estimated time requirements

### Example Usage
```
Input: Process new vendor contract
Output: /Plans/PLAN_20260211120000.md
- [ ] Review contract terms
- [ ] Check legal compliance
- [ ] Verify vendor credentials
- [ ] Calculate cost implications
- [ ] Prepare approval request
Complexity: Medium
Approvals: Legal, Finance
Priority: High
```

---

## 📊 Skill 3: StatusReporting

### Purpose
Update Dashboard.md with current system metrics and status information.

### Inputs
- Current counts from all vault directories
- Recent activity log entries
- System health indicators

### Outputs
- Updated Dashboard.md with:
  - Open items count and list
  - In-progress items count and list
  - Completed items for today
  - System metrics and statistics
  - Alert status

### Example Usage
```
Input: End-of-day status check
Output: Dashboard.md updated with
- Open Items: 3 (showing file names)
- In Progress: 1 (showing active plan)
- Completed Today: 5 (showing completed items)
- System Metrics: Processed 8 items total
```

---

## 📝 Skill 4: AuditLogging

### Purpose
Write JSON format logs for every action taken by the system.

### Inputs
- Action type and details
- Timestamp of action
- Actor (Atlas AI Employee)
- Target of action
- Result of action

### Outputs
- JSON log entry in /Logs/YYYY-MM-DD.json
- Required fields: timestamp, action_type, actor, target, result
- Additional context as needed

### Example Usage
```
Input: File moved from Inbox to Needs_Action
Output: /Logs/2026-02-11.json entry
{
  "timestamp": "2026-02-11T12:30:00Z",
  "action_type": "file_moved",
  "actor": "Atlas_Bronze_Tier",
  "target": "/Inbox/document.pdf",
  "result": "success",
  "details": {
    "from": "/Inbox/",
    "to": "/Needs_Action/",
    "file_size": "1.2MB",
    "file_type": "PDF"
  }
}
```

---

## 🚧 Bronze Tier Limitations

### Skills That Are Simulated Only
- External API calls (will log "Would call API..." instead)
- Email sending (will log "Would send email..." instead)
- Payment processing (will log "Would process payment..." instead)
- Social media posting (will log "Would post..." instead)

### Safety Measures
- All potentially destructive actions are logged but not executed
- Human approval required before any real action
- Detailed audit trail maintained for all activities
- Conservative approach to uncertain situations

---
*Last Updated: 2026-02-11T00:00:00Z*