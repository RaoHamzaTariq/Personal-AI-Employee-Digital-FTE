"""
Silver Tier Setup Script
Automates the complete setup of Silver tier functionality
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime


def setup_silver_tier():
    """Setup complete Silver tier environment."""
    print("🚀 Setting up Silver Tier for Atlas Digital FTE...")

    # Define vault path
    vault_path = Path("./AI_Employee_Vault")

    # Create required directories
    directories = [
        vault_path / "Needs_Action" / "Personal",
        vault_path / "Needs_Action" / "Business",
        vault_path / "Needs_Action" / "General",
        vault_path / "Pending_Approval" / "Email",
        vault_path / "Pending_Approval" / "LinkedIn",
        vault_path / "Approved" / "Email",
        vault_path / "Approved" / "LinkedIn",
        vault_path / "HITL_Approvals" / "Pending",
        vault_path / "HITL_Approvals" / "Approved",
        vault_path / "HITL_Approvals" / "Rejected",
        vault_path / "HITL_Approvals" / "Templates",
        vault_path / "Logs",
        vault_path / "Config",
        vault_path / "Skills",
        vault_path / "Plans",
        vault_path / "Done",
        vault_path / "Rejected",
        vault_path / "Inbox"
    ]

    print("📁 Creating directory structure...")
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"  ✓ Created: {directory}")

    # Create updated config file
    config_file = vault_path / "config.json"
    config_content = {
        "vault_path": "./AI_Employee_Vault",
        "check_interval": 60,
        "dev_mode": True,
        "log_level": "INFO",
        "tier": "silver",
        "bronze_tier": {
            "max_items_per_cycle": 5,
            "auto_execute": False,
            "require_approval": True
        },
        "silver_tier": {
            "max_items_per_cycle": 10,
            "auto_execute": False,
            "require_approval": True,
            "enable_domain_classification": True,
            "enable_mcp_integration": True,
            "enable_multi_source_monitoring": True,
            "enable_priority_scoring": True,
            "enable_enhanced_planning": True,
            "enable_event_publishing": True
        },
        "mcp_servers": {
            "email": {
                "enabled": True,
                "host": "localhost",
                "port": 8080
            },
            "linkedin": {
                "enabled": True,
                "host": "localhost",
                "port": 8081
            }
        },
        "watchers": {
            "gmail": {
                "enabled": True,
                "check_interval": 30
            },
            "whatsapp": {
                "enabled": True,
                "check_interval": 60
            },
            "linkedin": {
                "enabled": True,
                "check_interval": 120
            },
            "filesystem": {
                "enabled": True,
                "check_interval": 10
            }
        }
    }

    print("⚙️  Creating configuration files...")
    with open(config_file, 'w') as f:
        json.dump(config_content, f, indent=2)
    print(f"  ✓ Created: {config_file}")

    # Update Dashboard.md for Silver tier
    dashboard_file = vault_path / "Dashboard.md"
    dashboard_content = f"""---
title: "Atlas - Silver Tier Status Dashboard"
created: "{datetime.now().isoformat()}Z"
updated: "{datetime.now().isoformat()}Z"
status: "active"
type: "dashboard"
tier: "silver"
---

# 🤖 Atlas - Silver Tier Status Dashboard

## ⚙️ Current Status
- **System Health:** Operational
- **Last Update:** {datetime.now().isoformat()}Z
- **Uptime:** Initializing
- **Version:** Silver Tier v2.0.0
- **Mode:** DEV_MODE (Simulated Actions)
- **Tier:** Silver

## 📥 Open Items (Needs Action)
- **Total Count:** 0
- **Personal Items:** 0
- **Business Items:** 0
- **General Items:** 0

## 🔄 In Progress
- **Count:** 0
- **Items:** None at this time

## ✅ Completed Today
- **Count:** 0
- **Items:** None at this time

## 📊 Multi-Source Monitoring
### 📧 Gmail Watcher
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **New Emails:** 0
- **Important Emails:** 0
- **Pending Actions:** 0

### 📱 WhatsApp Watcher
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **Keyword Matches:** 0
- **Urgent Alerts:** 0
- **Pending Actions:** 0

### 💼 LinkedIn Watcher
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **New Messages:** 0
- **Engagement Alerts:** 0
- **Content Suggestions:** 0

### 📁 File System Watcher (Legacy)
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **New Files:** 0
- **Pending Actions:** 0

## 📋 Approval Pipeline
- **Pending Approval:** 0
  - Email Drafts: 0
  - LinkedIn Posts: 0
  - High-Risk Items: 0
- **Approved Ready for Execution:** 0
  - Email Drafts: 0
  - LinkedIn Posts: 0
- **Emergency Status:** N/A
  - System Operational: True
  - Active Alerts: 0

## 📊 System Metrics
- **Total Processed:** 0 items
- **Active Plans:** 0
- **Log Files:** 0
- **Rejected Items:** 0
- **Domain Classification Accuracy:** 0%
- **Avg. Response Time:** N/A

## 📁 Folder Status
- **Inbox:** 0 files
- **Needs_Action/Personal:** 0 files
- **Needs_Action/Business:** 0 files
- **Needs_Action/General:** 0 files
- **Plans:** 0 files
- **Pending_Approval/Email:** 0 files
- **Pending_Approval/LinkedIn:** 0 files
- **Approved/Email:** 0 files
- **Approved/LinkedIn:** 0 files
- **Done:** 0 files
- **Logs:** 0 files
- **Rejected:** 0 files

## 🚨 Alerts
- No active alerts

---
*Last updated: {datetime.now().isoformat()}Z*
"""

    with open(dashboard_file, 'w') as f:
        f.write(dashboard_content)
    print(f"  ✓ Updated: {dashboard_file}")

    # Create Company Handbook for Silver tier
    handbook_file = vault_path / "Company_Handbook.md"
    handbook_content = """# Company Handbook - Silver Tier

## Domain Classification Rules

### Personal Domain
- Family-related content
- Personal finance (non-business)
- Health/medical information
- Home maintenance
- Personal relationships
- Personal hobbies/interests
- Keywords: "family", "spouse", "kids", "home", "personal", "private", "health", "medical", "doctor", "appointment", "vacation", "trip"

### Business Domain
- Client communications
- Work-related projects
- Business finances
- Professional networking
- Company operations
- Sales/revenue discussions
- Keywords: "client", "customer", "revenue", "sales", "project", "business", "company", "employee", "meeting", "schedule", "work", "order", "quote", "contract", "proposal"

### General Domain
- Unclear classification (confidence <80%)
- Mixed personal/business content
- Technical issues requiring human review
- Content that doesn't fit clear categories

## Silver Tier Safety Rules

### Email Safety
- **NEVER** send to new contacts without approval
- **ALWAYS** include signature: "Sent by Atlas AI on behalf of [Your Name]"
- **DRAFT FIRST** for all replies >100 words
- **RATE LIMIT**: Max 10 emails/hour, max 50/day

### LinkedIn Safety
- **BUSINESS ONLY** - no personal LinkedIn automation
- **APPROVE EVERY POST** - no auto-publishing
- **NO DM AUTOMATION** - replies only, no cold outreach
- **RATE LIMIT**: Max 5 posts/day, max 20 comments/day

### WhatsApp Safety
- **READ-ONLY** in Silver tier - monitoring only
- **NO AUTO-REPLIES** - human handles all responses
- **KEYWORD TRIGGER**: Only "urgent", "invoice", "payment", "asap" create actions
- **PRIVACY**: Never log message content, only metadata and keywords

### Domain Classification Rules
- **Personal**: Family emails, personal WhatsApp, non-work files
- **Business**: Client emails, LinkedIn, work-related WhatsApp, business documents
- **UNCERTAIN** (confidence <80%): Route to /Needs_Action/General/ for manual sort

## Approval Process

### For External Actions
1. Draft created in /Pending_Approval/[Type]/
2. Human reviews and approves
3. Moved to /Approved/[Type]/
4. MCP server executes action
5. Confirmation logged, originals moved to /Done/

### Risk Assessment
- **Low Risk** (0-29): Basic review, faster processing
- **Medium Risk** (30-69): Standard approval process
- **High Risk** (70-100): Senior approval required, 4-hour expiry

## Priority System

### Priority Levels
- **Low**: Routine tasks, can wait
- **Normal**: Standard business tasks
- **High**: Important business matters
- **Urgent**: Time-sensitive matters requiring immediate attention

### Priority Factors
- Source priority: WhatsApp > Gmail > LinkedIn > File
- Urgent keywords: "urgent", "asap", "deadline", "immediately", "today", "now"
- Age factor: Older items gain priority over time
- Business domain bonus during business hours (8 AM - 6 PM)

## Emergency Procedures

### If Rate Limits Exceeded:
1. Pause affected watcher for 1 hour
2. Queue actions locally in /Needs_Action/Queue/
3. Notify human via Dashboard
4. Resume with reduced frequency

### If Domain Classification Uncertain:
1. Route to /Needs_Action/General/
2. Flag with "REQUIRES_MANUAL_CLASSIFICATION"
3. Human moves to correct folder
4. Log for model improvement

### If System Overloaded:
1. Process urgent items first
2. Queue normal items
3. Notify human of processing delays
4. Resume normal operations when load decreases
"""

    with open(handbook_file, 'w') as f:
        f.write(handbook_content)
    print(f"  ✓ Created: {handbook_file}")

    # Create Silver tier success criteria checklist
    checklist_file = vault_path / "SILVER_COMPLETION_CHECKLIST.md"
    checklist_content = """# Silver Tier Success Criteria

## Core Functionality
- [ ] Gmail Watcher runs 24h without crash, creates action items for important emails
- [ ] WhatsApp Watcher detects keywords and creates urgent actions
- [ ] LinkedIn Watcher identifies engagement opportunities
- [ ] Domain classification >90% accuracy on test set
- [ ] Email MCP drafts replies, sends with approval, logs confirmations
- [ ] LinkedIn MCP generates business content, schedules with approval

## Integration
- [ ] Multi-watcher orchestration (no conflicts, proper resource sharing)
- [ ] Cross-domain awareness (Personal vs Business routing)
- [ ] HITL workflow functional (draft → approval → execution → log)
- [ ] Dashboard shows real-time status from ALL sources

## Safety & Quality
- [ ] Zero unauthorized emails sent
- [ ] All LinkedIn posts approved before publishing
- [ ] Rate limiting enforced (no API bans)
- [ ] Complete audit trail for every external action
- [ ] Graceful degradation when MCP servers unavailable

## Documentation
- [ ] Silver tier setup guide
- [ ] MCP server configuration documented
- [ ] Troubleshooting guide for common failures
- [ ] Gold tier migration roadmap

## Performance Targets
- [ ] System can handle 100 queued items without degradation
- [ ] Response time under 5 seconds for standard operations
- [ ] Memory usage under 512MB during normal operation
- [ ] All safety checks pass (no bypass possible)
"""

    with open(checklist_file, 'w') as f:
        f.write(checklist_content)
    print(f"  ✓ Created: {checklist_file}")

    print(f"\n✅ Silver Tier setup completed successfully!")
    print(f"📁 Vault location: {vault_path.absolute()}")
    print(f"📋 Next steps: Review configuration in config.json")
    print(f"🚀 Run orchestrator with: python orchestrator.py --daemon")


if __name__ == "__main__":
    setup_silver_tier()