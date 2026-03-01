# 🤖 HamzAI: The Autonomous Digital FTE (Gold Tier)

<p align="center">
  <img src="public/logo.png" alt="HamzAI Logo" width="200px">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0--gold-gold.svg" alt="Version">
  <img src="https://img.shields.io/badge/Tier-Gold-ffd700.svg" alt="Tier">
  <img src="https://img.shields.io/badge/Status-Production--Ready-brightgreen.svg" alt="Status">
  <img src="https://img.shields.io/badge/Agent-Autonomous%20FTE-orange.svg" alt="HamzAI Agent">
</p>

**HamzAI** is the world's first complete **Digital Full-Time Equivalent (FTE)**. Unlike static chatbots or simple automation scripts, HamzAI is a stateful, autonomous employee that lives on your server/machine, monitors your business perimeter 24/7, performs multi-platform reasoning, executes financial operations in Odoo, and delivers strategic intelligence to you every Monday morning.

---

## 🏛️ Comprehensive System Architecture

HamzAI is built on a **Modular Sentinel-Engine Architecture**. It separates sensory perception from cognitive reasoning and native execution.

### 🔄 The Perception-Action Feedback Loop

```mermaid
flowchart TB
    %% Styling for a Premium Look
    classDef sentinel fill:#e1f5fe,stroke:#01579b,stroke-width:2px,color:#01579b;
    classDef core fill:#fff3e0,stroke:#e65100,stroke-width:3px,color:#e65100,stroke-dasharray: 5 5;
    classDef vault fill:#f3e5f5,stroke:#4a148c,stroke-width:2px,color:#4a148c;
    classDef action fill:#e8f5e9,stroke:#1b5e20,stroke-width:2px,color:#1b5e20;
    classDef external fill:#f5f5f5,stroke:#9e9e9e,stroke-width:1px,stroke-dasharray: 2 2;

    subgraph Perception [The Eyes: Sentinels]
        direction LR
        Gmail[Gmail API] 
        WhatsApp[WhatsApp Web]
        LinkedIn[LinkedIn Browser]
        FB[Facebook Mentions]
        X[X/Twitter Mentions]
    end

    subgraph Core [The Brain: HamzAI Orchestrator]
        direction TB
        EB[Event Bus]
        RL[Ralph Wiggum Autonomous Loop]
        MCP[MCP Standard Toolset]
        BM[Briefing Manager]
    end

    subgraph Vault [The Hard Drive: AI Employee Vault]
        direction TB
        NeedsAction{Queue: Needs Action}
        PendingDrafts[Store: Pending Approval]
        ApprovedQueue[Trigger: Approved]
        Archive[(Audit Log: Done)]
        State[(System State & Sessions)]
    end

    subgraph External [External Operations]
        direction LR
        Odoo[Odoo 17 ERP]
        Browsers[Headless Browser Farm]
    end

    %% Logical Flow
    Perception ==>|Ingests Events| NeedsAction
    RL <==>|Reads Context| Vault
    RL -->|Calls Tools| MCP
    MCP -->|Drafts| PendingDrafts
    PendingDrafts -->|Human Move| ApprovedQueue
    ApprovedQueue ==>|Watcher Pickup| External
    External -->|Completion| Archive

    %% Applying Classes
    class Gmail,WhatsApp,LinkedIn,FB,X sentinel;
    class EB,RL,MCP,BM core;
    class NeedsAction,PendingDrafts,ApprovedQueue,Archive,State vault;
    class Odoo,Browsers external;
```

---

## 🏆 Deep Feature Analysis: Why HamzAI?

| Feature Category | Capability | Technical Implementation |
|---|---|---|
| **Memory** | **Semantic Context Persistence** | Long-term memory stored in the Vault. The AI remembers cross-platform relationships (e.g., a WhatsApp message relating to a LinkedIn deal). |
| **Execution** | **Native Browser Automation** | Uses Playwright to physically navigate dashboards, bypassing expensive or non-existent API limits. |
| **Accounting** | **Odoo 17 Enterprise Sync** | Real-time financial data fetching and automated invoicing via JSON-RPC 2.0. |
| **Reasoning** | **Ralph Wiggum Loop** | Multi-step task completion that can survive reboots via local checkpointing. |
| **Safety** | **Folder-Based HITL** | Human-in-the-Loop governance. Execution only happens when a human moves a file to the `/Approved/` directory. |

---

## 📂 The Vault Anatomy (Detailed Map)

The `AI_Employee_Vault/` is the single source of truth for the system.

- **`Needs_Action/`**: The primary ingestion queue. Divided into `Business`, `Personal`, `Comms`, and `Strategic`.
- **`Pending_Approval/`**: The AI's drafting room. Contains proposed social posts, emails, and Odoo invoices.
- **`Approved/`**: **The Execution Trigger.** Watchers monitor these subfolders to take real-world action.
- **`Done/`**: A permanent, platform-categorized archive of every action taken.
- **`In_Progress/`**: Active session state for long-running autonomous tasks (Claude Code checkpoints).
- **`Briefings/`**: Final strategic reports generated for the CEO.
- **`Playbooks/`**: Human-written style guides and persona definitions.
- **`Config/`**: Technical credentials, browser session cookies, and ID deduplication databases.
- **`Logs/`**: Global system logs and platform-specific debug logs.

---

## 🎮 Operational Interface

HamzAI is controlled via two primary entry points:

### 1. The Headless Engine (`orchestrator.py`)
The "Always-On" process.
```powershell
# Standard Background Run
python orchestrator.py --daemon

# Scan Only (verify perception)
python orchestrator.py --once

# Safety First (Simulate actions)
python orchestrator.py --daemon --dry-run
```

### 2. The Unified Control Hub (`hamzai.py`)
The interactive CLI for management.
```powershell
# Check system heart rate
python hamzai.py pulse

# Manually trigger a platform re-scan
python hamzai.py triage

# Authenticate a new platform
python hamzai.py login [facebook|whatsapp|linkedin|x]
```

---

## 🛠️ Technical Stack & Dependencies

- **Platform**: Windows / Linux / macOS (Container-ready)
- **Language**: Python 3.13+ (Asynchronous Threading)
- **Automation**: Playwright (Custom Chromium Profiles)
- **ERP Layer**: Odoo 17 (Dockerized PostgreSQL stack)
- **Intelligence**: Claude Code (Model Context Protocol Integration)
- **Governance**: Markdown-based Audit Trail

---

## 🗺️ Documentation Index

For granular details on specific components, please refer to our deep-dive guides:

- **[GETTING_STARTED.md](DOCS/GETTING_STARTED.md)** — Hardware demands, Python setup, and API keys.
- **[ARCHITECTURE.md](DOCS/ARCHITECTURE.md)** — Class mappings and developer workflow.
- **[ODOO_SETUP.md](DOCS/ODOO_SETUP.md)** — Docker configuration and accounting sync.
- **[WATCHERS_GUIDE.md](DOCS/WATCHERS_GUIDE.md)** — Detailed sensory logic for each Sentinel.
- **[APPROVAL_WORKFLOW.md](DOCS/APPROVAL_WORKFLOW.md)** — Governance and the 5-phase action lifecycle.
- **[MCP_SERVERS_GUIDE.md](DOCS/MCP_SERVERS_GUIDE.md)** — Tool schemas and JSON-RPC 2.0 standards.
- **[CEO_BRIEFING_GUIDE.md](DOCS/CEO_BRIEFING_GUIDE.md)** — AI reasoning chain for business reporting.
- **[HAMZAI_MANUAL.md](DOCS/HAMZAI_MANUAL.md)** — Plain-English guide for non-technical CEOs.
- **[TROUBLESHOOTING_GUIDE.md](DOCS/TROUBLESHOOTING_GUIDE.md)** — Expert-level debugging and log analysis.
- **[TESTING_GUIDE.md](DOCS/TESTING_GUIDE.md)** — Performance benchmarking and resilience tests.

---

*HamzAI: Your Digital Strategist, Scaling Your Business at Machine Speed.*
