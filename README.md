# 🤖 StructAI: Your Autonomous Digital FTE

[![Version](https://img.shields.io/badge/version-2.0.0--struct-blue.svg)](https://config.json)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE.txt)
[![StructAI](https://img.shields.io/badge/Agent-Structured%20Intelligence-orange.svg)]()

**StructAI** is an advanced Digital Full-Time Equivalent (FTE) designed for high-context autonomous operations. It doesn't just automate—it **structures** your digital world. By monitoring Gmail, WhatsApp, and LinkedIn, StructAI builds a cross-source memory to triage items, architect plans, and execute actions with precision.

---

## 🏛️ StructAI Architecture

StructAI operates on a **Structured Perception → Contextual Reasoning → Unified Action** feedback loop.

```mermaid
graph TD
    subgraph Perception [Sentinels]
        G[Gmail Watcher]
        W[WhatsApp Watcher]
        L[LinkedIn Watcher]
        F[File Watcher]
    end

    subgraph Reasoning [StructAI Core]
        O[Event Orchestrator]
        CE[Context Engine]
        TP[Task Planner]
    end

    subgraph Action [Output Handlers]
        MA[MCP Actions]
        LP[LinkedIn Posts]
    end

    subgraph Vault [AI Employee Vault]
        Inbox[(Inbox)]
        NeedsAction{Needs Action}
        Playbooks[Playbooks]
        Pending[Pending Approval]
    end

    Perception -->|Event| O
    O -->|Reference| CE
    CE -->|Memory| TP
    TP -->|Draft| Pending
    Playbooks -->|Rules| TP
    Pending -->|Approve| MA
    MA --> Action
```

---

## ✨ Unique Features

### 🧠 Semantic Context Engine
Unlike basic bots, StructAI remembers relationships. A WhatsApp ping from a client can be automatically linked to an ongoing Gmail project thread, providing superior planning intelligence.

### 🎮 Custom Command Center
Harness the power of your FTE with the `struct.py` interface.
- `python struct.py pulse` - Check overall system health.
- `python struct.py triage` - Force a scan of all sentinels.
- `python struct.py report` - Generate a strategic daily summary.

### 📝 Human-Editable Playbooks
Define StructAI's personality without code. Edit `AI_Employee_Vault/Playbooks/LinkedIn_Style.md` to immediately change how your digital employee represents you online.

### 🛡️ Human-in-the-Loop (HITL) Safety
StructAI executes external actions only after receiving your cryptographically signed (or folder-based) approval in the `Pending_Approval` queue.

---

## 🚀 Get Started with StructAI

### 1. Zero-Config Environment
Place your `gmail_credentials.json` in `AI_Employee_Vault/Config/` and ensure your `.env` file reflects your preferences.

### 2. Initialize the Core
StructAI verifies its own structure and sets up the event bus:
```bash
python Utils/setup_struct.py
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
*StructAI: Structure your digital presence.*