# 🏗️ HamzAI Gold Tier — System Architecture

## Overview

The **HamzAI Digital FTE** is a fully autonomous AI employee that monitors your communications and business operations 24/7. It takes actions only after human approval (HITL) and logs every action to an audit trail.

```
┌─────────────────────────────────────────────────────────────────┐
│                         ORCHESTRATOR                            │
│                      (orchestrator.py)                          │
│    ┌──────────────┐     ┌──────────────┐     ┌──────────────┐   │
│    │ Ralph Wiggum │     │    Watcher   │     │ Briefing     │   │
│    │  Loop (AI)   │────▶│   Threads   │────▶│  Manager     │   │
│    └──────────────┘     └──────────────┘     └──────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
          ┌───────────────────┼────────────────────────┐
          ▼                   ▼                        ▼
   [Gmail Watcher]    [Facebook Watcher]       [X Watcher]
   [WhatsApp Watcher] [LinkedIn Watcher]       [File Watcher]
          │                   │                        │
          └───────────────────┼────────────────────────┘
                              ▼
               ┌──────────────────────────────┐
               │     AI_Employee_Vault/        │
               │  ┌──────────┐ ┌───────────┐  │
               │  │Needs_    │ │Pending_   │  │
               │  │Action/   │ │Approval/  │  │
               │  └──────────┘ └───────────┘  │
               │  ┌──────────┐ ┌───────────┐  │
               │  │Approved/ │ │Briefings/ │  │
               │  └──────────┘ └───────────┘  │
               └──────────────────────────────┘
                              │
        ┌─────────────────────┼──────────────────────┐
        ▼                     ▼                      ▼
  [linkedin-mcp]         [facebook-mcp]         [x-mcp]
  [email-mcp]            [odoo-mcp]
```

## Components

| Component | Purpose | Technology |
|---|---|---|
| **Orchestrator** | Main process coordinator | Python |
| **Watchers (Sentinels)** | Monitor platforms for new events | Python + Playwright |
| **AI_Employee_Vault** | File-based memory, queue, and logs | Markdown |
| **MCP Servers** | Execute actions on platforms | Python (custom stdio) |
| **Ralph Loop** | Autonomous multi-step task completion | Claude Code |
| **Odoo** | Business accounting & invoicing | Docker (Odoo 17) |

## Data Flow

### Incoming Events (Perception → Action)
1. A watcher detects a new mention, email, or message
2. It creates a `*.md` file in `AI_Employee_Vault/Needs_Action/{domain}/`
3. The Ralph Loop picks this up and instructs the agent
4. The agent creates a response/post and puts it in `Pending_Approval/`
5. **Human approves** by moving the file to `Approved/`
6. **Native Execution:** The watcher (Gmail, WhatsApp, etc.) detects the approved file during its next cycle and executes the action natively (calling APIs or using its active Playwright session).
7. **Archive:** The watcher moves the file to `Done/` and logs the completion.

### Outgoing Actions (Reasoning → Execution)
1. Ralph Loop processes task files in `/Needs_Action/`
2. Determines required MCP tool (email-mcp, linkedin-mcp, etc.)
3. High-risk actions go to `/Pending_Approval/` — awaiting human
4. Low-risk actions (in DEV_MODE) are logged only
5. All actions logged to `AI_Employee_Vault/Logs/`

## Tier Status
**Current Tier:** 🥇 **GOLD** (`HAMZ_TIER=gold` in `.env`)

Gold Tier enables:
- Full cross-domain integration (Personal + Business)
- Odoo accounting integration via MCP
- Weekly CEO Briefing generation
- Ralph Wiggum autonomous multi-step completion
- Comprehensive audit logging
