# 🏗️ HamzAI Gold Tier — Technical Architecture & Internal Logic

The **HamzAI Digital FTE** is a stateful, autonomous employee system built on a **Modular Sentinel-Engine Architecture**. This document provides the high-level and granular technical specifications of the system's internal workflows.

## 🏛️ High-Level System Map

HamzAI operates as a distributed system of independent threads coordinated by a central Orchestrator.

```mermaid
graph TD
    subgraph Sensory Perception [Sentinels/Watchers]
        G[GmailWatcher]
        W[WhatsAppWatcher]
        L[LinkedInWatcher]
        F[FacebookWatcher]
        X[XWatcher]
    end

    subgraph Memory & State [The Vault]
        NA[Needs_Action/]
        PA[Pending_Approval/]
        AP[Approved/]
        DN[Done/]
        CFG[Config/ State & Sessions]
    end

    subgraph Reasoning & Action [The Engine]
        OR[orchestrator.py Controller]
        RL[Ralph Wiggum AI Loop]
        MCP[MCP Server Toolset]
    end

    subgraph Business Intelligence
        O[Odoo 17 ERP]
        BM[Briefing Manager]
    end

    %% Perception to Vault
    G & W & L & F & X ==>|Write Trigger Files| NA
    
    %% Reasoning Cycle
    RL <==|Read Context| NA & CFG
    RL ==>|Invoke Tool| MCP
    MCP ==>|Write Draft| PA
    
    %% Human Interface
    PA -.->|Human Review & Move| AP
    
    %% Approval to Execution
    AP ==>|Trigger Execution| G & W & L & F & X
    G & W & L & F & X ==>|Move to Archive| DN
    
    %% Strategic Sync
    RL <==>|Financial Query| O
    BM --- RL
```

---

## 📂 The Vault: Folder-to-Logic Mapping

The `AI_Employee_Vault/` directory is the single source of truth. Every folder has a specific technical function within the software lifecycle.

### 📥 1. Ingestion Layer (`Needs_Action/`)
When a Watcher detects a new event, it creates a request file using the following naming convention: `[PLATFORM]_[TIMESTAMP]_[HASH].md`.
- **`Business/`**: Mentions, replies, and business inquiries.
- **`Strategic/`**: Financial alerts (Odoo sync) or high-priority lead notifications.
- **`Comms/`**: Emails and WhatsApp messages.
- **`Plans/`**: Complex multi-step task instruction sets for the Ralph Loop.

### ⌛ 2. The Verification Buffer (`Pending_Approval/`)
The AI engine **never** communicates externally directly. It writes proposed actions here.
- **Files contain**: Reasoning meta-data, the proposed text/action, and the target recipient.
- **Logic**: These are "locked" files that the Watchers ignore until they transition to the next state.

### ✅ 3. The Execution Trigger (`Approved/`)
When a user moves a file here, the File Metadata is updated. The Watchers perform a recursive scan of this folder every cycle. 
- **Native Pick-up**: If `XWatcher` sees a file in `Approved/X/`, it triggers its `execute_approved_action()` method immediately.

### 🛡️ 4. System Persistence (`Config/`)
- **`storage_state.json`**: JSON-encoded browser cookies and local storage dumps.
- **`state_*.json`**: Checksum databases of already-processed message IDs to prevent duplicates.

---

## 🧠 The Intelligence Layer: Ralph Wiggum Loop

The core reasoning is handled by the **Ralph Wiggum Autonomous Loop** (an implementation of Claude Code logic). 

### ⚙️ Task Checkpointing
To ensure reliability during long-running tasks (like research or financial year-end reports), the AI saves its "Thought State" to `In_Progress/Ralph/`.
- **Format**: `*.checkpoint.json`.
- **Benefit**: If the system restarts, the AI loads the latest checkpoint and resumes mid-task without losing context.

### 🛡️ Safety Manifests
Every tool the AI can call is governed by a **Safety Manifest**. 
- **Rule**: High-risk tools (like `post_to_linkedin`) are "Draft-Only." They are physically incapable of execution; they only know how to write to `Pending_Approval/`.

---

## 🌊 Event Bus Logic (The Pulse)

The `orchestrator.py` manages a `ThreadManager` that maintains the health of all platform sentinels.
1. **Heartbeat**: Every thread updates a shared `health_status` dict.
2. **Backoff**: If a watcher fails (e.g., Internet out), it enters an exponential backoff state (30s, 60s, 120s...).
3. **Graceful Exit**: On receiving a `SIGINT` or seeing the `EMERGENCY_STOP` file, the orchestrator closes all Playwright browser contexts cleanly before terminating.

---

## 💻 Developer Class Reference

| Module | Core Class | Responsibility |
|---|---|---|
| `Core.orchestrator` | `Orchestrator` | Main entry point; thread synchronization. |
| `Watchers.base` | `BaseWatcher` | Abstract class for platform-specific sensory logic. |
| `Core.briefing` | `BriefingManager` | Odoo data aggregation and report synthesis. |
| `Core.session` | `SessionManager` | Interactive browser login and session dumping. |
| `Watchers.gmail` | `GmailWatcher` | Google API polling and message ingestion. |
| `Watchers.facebook` | `FacebookWatcher` | Facebook platform-specific sentinel. |
| `Watchers.linkedin` | `LinkedInWatcher` | LinkedIn platform-specific sentinel. |
| `Watchers.x` | `XWatcher` | X (Twitter) platform-specific sentinel. |
