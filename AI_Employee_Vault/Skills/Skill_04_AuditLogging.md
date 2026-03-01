---
skill_id: 4
name: AuditLogging
version: 1.0.0
tier: bronze
status: active
---

# Skill 4: AuditLogging

## Purpose
Write JSON format logs for every action taken by the system.

## When to Use
- Before executing any action that modifies system state
- When processing files or creating plans
- When updating dashboard or moving files between directories
- When encountering errors or exceptions
- During system startup and shutdown

## Inputs
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| action_type | string | Yes | Type of action being logged |
| timestamp | string | Yes | ISO8601 timestamp of the action |
| actor | string | Yes | Entity performing the action (Atlas, User, System) |
| target | string | Yes | Target of the action (file path, directory, etc.) |
| result | string | Yes | Result of the action (success, failure, pending) |
| details | object | No | Additional context about the action |

## Outputs
| Field | Type | Description |
|-------|------|-------------|
| log_entry_created | boolean | Whether log entry was successfully created |
| log_file_path | string | Path to the JSON log file |
| entry_id | string | Unique identifier for the log entry |
| success | boolean | Whether logging operation succeeded |

## Workflow Steps
1. Format the action details into the required JSON structure
2. Determine the appropriate log file based on current date
3. Read existing log entries from the file if it exists
4. Append the new log entry to the existing entries
5. Write the updated log entries back to the file
6. Verify successful write operation
7. Return success status and entry identifier

## Example Usage
```yaml
# Example input
action_type: "file_moved"
timestamp: "2026-02-11T12:30:00Z"
actor: "Atlas_Bronze_Tier"
target: "/Inbox/document.pdf"
result: "success"
details:
  from: "/Inbox/"
  to: "/Needs_Action/"
  file_size: "1.2MB"
  file_type: "PDF"

# Example output
log_entry_created: true
log_file_path: "/Logs/2026-02-11.json"
entry_id: "log_20260211_123000_abc123"
success: true
```

## Error Handling
- Log file not writable: Attempt to create backup log in alternative location
- Disk space insufficient: Log error and attempt to trim old entries
- Invalid JSON format: Validate before writing, rollback if invalid
- Concurrent access issues: Use file locking mechanisms to prevent corruption

## Bronze Limitations
- No centralized logging system (only local JSON files)
- No log rotation policies (manual maintenance required)
- No real-time log monitoring or alerting
- No encryption of sensitive log information
- No log aggregation across multiple systems