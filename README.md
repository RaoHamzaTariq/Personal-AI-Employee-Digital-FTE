# 🤖 HamzAI: Your Autonomous Digital FTE

<p align="center">
  <img src="public/logo.png" alt="HamzAI Logo" width="200px">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0--gold-gold.svg" alt="Version">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Agent-Autonomous%20FTE-orange.svg" alt="HamzAI Agent">
</p>

**HamzAI** is a complete "Gold Tier" Digital Full-Time Equivalent (FTE). It is an autonomous AI employee that lives on your machine, manages your communications, performs real accounting in Odoo, and provides strategic briefings every Monday morning.

---

## 🗺️ Where to Start? (Reading Order)

If this is your first time using HamzAI, please read the documentation in this order:

1.  **[GETTING_STARTED.md](DOCS/GETTING_STARTED.md)** — The master setup guide for Python, Playwright, and Gmail.
2.  **[ODOO_SETUP.md](DOCS/ODOO_SETUP.md)** — How to start the Docker-based accounting system.
3.  **[APPROVAL_WORKFLOW.md](DOCS/APPROVAL_WORKFLOW.md)** — **CRITICAL.** Learn how to approve/reject AI actions.
4.  **[HAMZAI_MANUAL.md](DOCS/HAMZAI_MANUAL.md)** — How to use the system every day without being a coder.
5.  **[TESTING_GUIDE.md](DOCS/TESTING_GUIDE.md)** — How to verify everything is working correctly.

---

## ⚙️ The Two Halves of HamzAI

The project is split into two main components:

### 1. The Engine (`orchestrator.py`)
This is the **"Always-On" Brain**. It runs the background watchers (Gmail, LinkedIn, etc.) and executes the Ralph Wiggum autonomous loop. You start it with:
```bash
python orchestrator.py --daemon
```

### 2. The Remote Control (`hamzai.py`)
This is the **CLI Tool**. Use it to check the heart rate of your AI, force a triage scan, or run a single sentinel.
```bash
python hamzai.py pulse
```

---

## 🏛️ HamzAI Architecture

HamzAI operates on a **Perception → Contextual Reasoning → Unified Action** feedback loop.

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
        Gmail[Gmail] 
        WhatsApp[WhatsApp]
        LinkedIn[LinkedIn]
        Files[File System]
    end

    subgraph Core [The Brain: HamzAI Core]
        direction TB
        EB[Event Bus]
        CE[Context Engine]
        TP[Task Planner]
        SA[Strategic Advisor]
    end

    subgraph Vault [The Memory: AI Employee Vault]
        direction TB
        Inbox[(Raw Inbox)]
        NeedsAction{Needs Action}
        Playbooks[Playbooks & Persona]
        Memory[(Long-term Context)]
    end

    subgraph Action [The Hands: Native Execution]
        direction LR
        Post[Content Post]
        Reply[Draft Reply]
    end

    %% Logical Flow
    Perception ==>|Real-time Events| EB
    EB -->|Store| Inbox
    EB <-->|Index| CE
    CE <--> Memory
    TP --- CE
    TP -->|Triage| NeedsAction
    Playbooks -.->|Style Guides| TP
    SA -->|Briefing| Playbooks
    NeedsAction ==>|Human Approval| Action

    %% Applying Classes
    class Gmail,WhatsApp,LinkedIn,Files sentinel;
    class EB,CE,TP,SA core;
    class Inbox,NeedsAction,Playbooks,Memory vault;
    class Post,Reply action;
```

---

## ✨ Unique Features

### 🧠 Semantic Context Engine
Unlike basic bots, HamzAI remembers relationships. A WhatsApp ping from a client can be automatically linked to an ongoing Gmail project thread, providing superior planning intelligence.

### 🎮 Unified Control
Harness the power of your FTE with the `hamzai.py` interface.
- `python hamzai.py pulse` - Check overall system health.
- `python hamzai.py triage` - Force a scan of all sentinels.
- `python hamzai.py login whatsapp` - Log in interactively and save session.
- `python hamzai.py run whatsapp` - Run just the WhatsApp watcher once.

### 📝 Human-Editable Playbooks
Define HamzAI's personality without code. Edit `AI_Employee_Vault/Playbooks/LinkedIn_Tone.md` to immediately change how your digital employee represents you online.

### 🛡️ Native HITL Safety
HamzAI executes external actions only after receiving your approval. Once you move a draft to the `/Approved/` folder, the Engine executes it natively at high speed.

---

## 📂 Vault Organization

| Folder | Function |
| :--- | :--- |
| `Needs_Action/` | Triage center for processing new items. |
| `Pending_Approval/` | Drafts requiring user validation. |
| `Approved/` | **Execution Center.** Move files here to "Send". |
| `Done/` | Archive of all completed activities. |
| `Briefings/` | Strategy reports (Daily/Weekly). |
| `Config/` | System state and credentials. |

---

*HamzAI: Your personal digital strategist.*
