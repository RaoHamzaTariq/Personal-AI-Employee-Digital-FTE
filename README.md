# 🤖 HamzAI: Your Autonomous Digital FTE

<p align="center">
  <img src="public/logo.png" alt="HamzAI Logo" width="200px">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0--hamz-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Agent-Personal%20Intelligence-orange.svg" alt="HamzAI Agent">
</p>

**HamzAI** is an advanced Digital Full-Time Equivalent (FTE) designed for high-context autonomous operations. It doesn't just automate—it **organizes** your digital world. By monitoring Gmail, WhatsApp, and LinkedIn, HamzAI builds a cross-source memory to triage items, architect plans, and execute actions with precision.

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

    subgraph Action [The Hands: Handlers]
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

### 🎮 Custom Command Center
Harness the power of your FTE with the `hamz.py` interface.
- `python hamz.py pulse` - Check overall system health.
- `python hamz.py triage` - Force a scan of all sentinels.
- `python hamz.py report` - Generate a strategic daily summary.

### 📝 Human-Editable Playbooks
Define HamzAI's personality without code. Edit `AI_Employee_Vault/Playbooks/LinkedIn_Tone.md` to immediately change how your digital employee represents you online.

### 🛡️ Human-in-the-Loop (HITL) Safety
HamzAI executes external actions only after receiving your approval in the `Pending_Approval` queue.

---

## 🚀 Get Started with HamzAI

### 1. Zero-Config Environment
Place your `gmail_credentials.json` in `AI_Employee_Vault/Config/` and ensure your `.env` file reflects your preferences.

### 2. Initialize the Core
HamzAI verifies its own structure and sets up the event bus:
```bash
python Utils/setup_hamzai.py
```

### 3. Deploy the FTE
Start the full-service monitoring engine:
```bash
python orchestrator.py --daemon
```

---

## 📂 Vault Organization

| Folder | Function |
| :--- | :--- |
| `Inbox/` | Entry point for unprocessed data. |
| `Needs_Action/` | Triage center (categorized by domain). |
| `Playbooks/` | **Rules of Engagement** (Tone, Style, Rules). |
| `Pending_Approval/` | Drafts requiring user validation. |
| `Logs/` | Professional-grade audit logs. |

---

---
*HamzAI: Your personal digital strategist.*
