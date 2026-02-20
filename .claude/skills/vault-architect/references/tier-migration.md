# Vault Tier Migration Reference

This document provides detailed guidance for migrating between different tiers of the Digital FTE vault structure.

## Bronze Tier Structure

```
AI_Employee_Vault/
├── COMPANY_CONTEXT_BRONZE.md      # Bronze tier context
├── Dashboard.md                   # Basic dashboard
├── Company_Handbook.md            # Basic rules
├── SKILL_INDEX.md                 # Available skills
├── /00_Inbox/                     # File drop zone
├── /01_Needs_Action/              # Unprocessed items
├── /02_In_Progress/               # Currently processing
├── /03_Done/                      # Completed items
├── /04_Logs/                      # Basic logs
└── /05_Scripts/                   # Basic scripts
```

### Bronze Tier Capabilities
- File system monitoring only
- Basic task processing
- Simple workflow (Needs_Action → Done)
- No external actions (simulated only)

## Silver Tier Structure

```
AI_Employee_Vault/
├── COMPANY_CONTEXT_SILVER.md      # This file - Silver scope
├── Dashboard.md                   # Enhanced multi-source dashboard
├── Company_Handbook.md            # Updated with Silver rules
├── SKILL_INDEX.md                 # Master skills index (updated)
├── /00_Inbox/                     # File drops (existing)
├── /01_Needs_Action/              # Now auto-sorted by domain
│   ├── /Personal/
│   └── /Business/
├── /02_In_Progress/               # Enhanced planning
├── /03_Pending_Approval/          # NEW - Drafts awaiting approval
│   ├── /Email/
│   └── /LinkedIn/
├── /04_Approved/                  # NEW - Ready for MCP execution
├── /05_Done/
├── /06_Rejected/
├── /07_Logs/
├── /08_Config/                    # NEW - Configuration files
│   ├── mcp.json                   # MCP server configuration
│   ├── watchers.yaml              # Watcher settings
│   └── credentials.env.example    # Template (never commit real)
├── /09_Skills/                    # Individual skill files
├── /10_Scripts/                   # NEW - Helper scripts
│   ├── start_watchers.sh
│   ├── stop_watchers.sh
│   └── test_mcp.sh
└── /11_Backups/                   # Backup files
```

### Silver Tier Capabilities
- Multi-watcher (Gmail + WhatsApp + LinkedIn)
- First MCP server (email)
- LinkedIn automation
- Enhanced planning with execution capability
- Domain separation (Personal vs Business)
- HITL approval for external actions

## Gold Tier Structure (Planned)

```
AI_Employee_Vault/
├── COMPANY_CONTEXT_GOLD.md        # Gold tier context
├── Dashboard.md                   # Advanced dashboard
├── Company_Handbook.md            # Updated with Gold rules
├── SKILL_INDEX.md                 # Master skills index (Gold)
├── /00_Inbox/                     # Multiple source inboxes
├── /01_Needs_Action/
│   ├── /Personal/
│   └── /Business/
├── /02_In_Progress/
│   └── /Atlas/                    # Agent claim folders
├── /03_Pending_Approval/
│   ├── /Email/
│   ├── /LinkedIn/
│   ├── /WhatsApp/                 # NEW - WhatsApp replies
│   └── /Financial/                # NEW - Payment processing
├── /04_Approved/
├── /05_Done/
├── /06_Rejected/
├── /07_Logs/
├── /08_Config/
│   ├── mcp.json
│   ├── watchers.yaml
│   ├── odoo_integration.json      # NEW - ERP integration
│   └── credentials.env
├── /09_Skills/
├── /10_Scripts/
├── /11_Backups/
└── /12_AI_Models/                 # NEW - Local AI models
```

### Gold Tier Capabilities
- Full WhatsApp automation (replies)
- Financial actions and payment handling
- Odoo ERP integration
- Advanced AI model integration
- Monday Morning CEO Briefing

## Migration Scripts

### Bronze to Silver Migration

```bash
#!/bin/bash
# bronze_to_silver_migration.sh
# Migration script from Bronze to Silver tier

VAULT_PATH="$1"
if [ -z "$VAULT_PATH" ]; then
    echo "Usage: $0 <vault_path>"
    exit 1
fi

echo "Starting Bronze to Silver migration..."

# Create new Silver tier folders
mkdir -p "$VAULT_PATH/01_Needs_Action/Personal"
mkdir -p "$VAULT_PATH/01_Needs_Action/Business"
mkdir -p "$VAULT_PATH/03_Pending_Approval/Email"
mkdir -p "$VAULT_PATH/03_Pending_Approval/LinkedIn"
mkdir -p "$VAULT_PATH/04_Approved"
mkdir -p "$VAULT_PATH/06_Rejected"
mkdir -p "$VAULT_PATH/08_Config"
mkdir -p "$VAULT_PATH/09_Skills"
mkdir -p "$VAULT_PATH/10_Scripts"
mkdir -p "$VAULT_PATH/11_Backups"

# Move existing files to appropriate new locations
# (This is a simplified example - actual logic would be more complex)
find "$VAULT_PATH/01_Needs_Action/" -name "*.md" -exec mv {} "$VAULT_PATH/01_Needs_Action/Business/" \;

# Create new configuration files
cat > "$VAULT_PATH/08_Config/mcp.json" << 'EOF'
{
  "servers": [
    {
      "name": "email",
      "command": "node",
      "args": ["/path/to/email-mcp/dist/index.js"],
      "env": {
        "GMAIL_CREDENTIALS": "${VAULT_PATH}/Config/gmail_credentials.json",
        "SENDGRID_API_KEY": "${SENDGRID_API_KEY}",
        "DRY_RUN": "${DEV_MODE}"
      },
      "capabilities": ["draft", "send", "search", "label"]
    }
  ],
  "global_settings": {
    "dev_mode": true,
    "require_approval": true,
    "log_all_actions": true
  }
}
EOF

# Update main context file
mv "$VAULT_PATH/COMPANY_CONTEXT_BRONZE.md" "$VAULT_PATH/COMPANY_CONTEXT_SILVER.md"

echo "Bronze to Silver migration completed!"
```

## YAML Frontmatter Templates

### Base Action Template
```yaml
---
id: ACTION_YYYYMMDD_HHMMSS
type: email|linkedin|task|file
status: pending|in_progress|pending_approval|approved|completed|rejected
priority: urgent|high|normal|low
domain: personal|business|general
created: YYYY-MM-DDTHH:MM:SSZ
updated: YYYY-MM-DDTHH:MM:SSZ
assigned_to: Atlas|Human
tags: [tag1, tag2, tag3]
dependencies: []
related_to: []
estimated_time: 0
actual_time: 0
---
```

### Email Action Template
```yaml
---
id: EMAIL_YYYYMMDD_HHMMSS
type: email
status: pending_approval
priority: high
domain: business
created: YYYY-MM-DDTHH:MM:SSZ
from: sender@example.com
to: recipient@example.com
subject: Email subject
action_required: reply|forward|schedule_call
---
## Summary
Brief summary of email content and context

## Key Points
- Point 1
- Point 2
- Point 3

## Action Plan
1. Step 1
2. Step 2
3. Step 3

## Draft Response
[Draft response content here]