---
skill_id: 3
name: StatusReporting
version: 1.0.0
tier: bronze
status: active
---

# Skill 3: StatusReporting

## Purpose
Update Dashboard.md with current system metrics and status information.

## When to Use
- End of processing cycle
- Periodic status updates (hourly/daily)
- When requested by user for current status
- After completing significant tasks or milestones
- At system startup/shutdown

## Inputs
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| vault_counts | object | Yes | Counts from all vault directories |
| recent_activity | array | No | Recent activity log entries |
| system_health | object | No | System health indicators |
| custom_updates | object | No | Custom status updates to include |

## Outputs
| Field | Type | Description |
|-------|------|-------------|
| dashboard_updated | boolean | Whether dashboard was successfully updated |
| metrics_snapshot | object | Current snapshot of system metrics |
| last_update_time | string | Timestamp of last update |
| alert_status | string | Current alert status (none, warning, critical) |

## Workflow Steps
1. Collect current counts from all vault directories (/Inbox/, /Needs_Action/, /Plans/, /Done/, /Logs/, /Rejected/)
2. Gather recent activity from log files
3. Assess system health indicators
4. Format metrics according to Dashboard.md structure
5. Update Dashboard.md with current information
6. Record timestamp of last update
7. Identify and report any alert conditions

## Example Usage
```yaml
# Example input
vault_counts:
  inbox: 2
  needs_action: 5
  plans: 3
  done: 12
  logs: 8
  rejected: 1
recent_activity:
  - "Processed invoice_abc.pdf"
  - "Created plan for contract_xyz.docx"
system_health: "Operational"

# Example output
dashboard_updated: true
metrics_snapshot:
  open_items: 5
  in_progress: 3
  completed_today: 2
  total_processed: 12
  active_plans: 3
last_update_time: "2026-02-11T14:30:00Z"
alert_status: "none"
```

## Error Handling
- Dashboard file not writable: Log error and retry with backup mechanism
- Directory access issues: Skip problematic directories, update others
- Invalid metric calculation: Use previous values and flag for review
- System health check failure: Mark as 'critical' alert status

## Bronze Limitations
- No real-time dashboard updates (periodic updates only)
- No external dashboard integration (only local Markdown file)
- No historical trend analysis
- No automated alert notifications to external systems
- No advanced visualization of metrics