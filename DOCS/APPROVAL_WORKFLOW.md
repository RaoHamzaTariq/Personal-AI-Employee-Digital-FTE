# ✅ Comprehensive Approval Workflow (HITL) Documentation

The **Human-in-the-Loop (HITL)** framework is the primary safety mechanism for the Gold Tier HamzAI system. This guide provides a deep-dive into the technical governance, auditing procedures, and file lifecycle for approving AI actions.

---

## 🌊 The 5-Phase Action Lifecycle

Every external communication or transaction follows a strictly enforced state-machine lifecycle.

```mermaid
stateDiagram-v2
    [*] --> Ingested: Watcher identifies event
    Ingested --> Drafting: Ralph Loop Analyzes
    Drafting --> Pending: Draft file written to PA/
    Pending --> Approved: Human reviews & moves file
    Approved --> Executing: Watcher picks up file
    Executing --> Done: Successful Native Execution
    Executing --> Pending: Failure Recovery (Retry)
    Done --> [*]
```

### Phase 1: Ingestion & Perception
When a Sentinel (Watcher) detects a new event, it creates a metadata file in `Needs_Action/`. This file contains the "Raw Input" (e.g., the text of an email or the amount on a WhatsApp invoice).

### Phase 2: Autonomous Reasoning (Ralph Loop)
The AI engine scans the `Needs_Action` folder. If it determines an outgoing action is required (e.g., a reply), it drafts the content. It consults:
- `Company_Handbook.md` for tone.
- `Business_Goals.md` for strategic priority.
- `Odoo` for client history.

### Phase 3: The "Pending_Approval" Staging Area
The AI writes the final draft to the corresponding domain folder in `Pending_Approval/`.
- **Naming Convention**: `[PLATFORM]_[TYPE]_[HASH].md`.
- **Content**: Includes a `reasoning` block (why the AI wrote this) and a `content` block (what will be sent).

### Phase 4: Human Governance (The Audit)
As the CEO/Manager, you audit the draft. You have three choices:
1. **Approve**: Move the file (physically drag and drop) into the matching directory in `Approved/`.
2. **Edit**: Open the Markdown file, change any character in the `content` block, save it, and *then* move it to `Approved/`.
3. **Reject**: Delete the file. The AI will not recreate it unless it sees a new trigger.

### Phase 5: Native Execution & Archival
The Watcher (e.g., `LinkedInWatcher`) scans `Approved/LinkedIn/` every cycle.
1. It reads the file and validates the hash.
2. It executes the action natively (using its active Playwright session or API).
3. **Archival**: Upon success, it moves the file to `Done/LinkedIn/`. This prevents "Double-Posting."

---

## 🛡️ Technical Security Protocols

### 1. The Audit Signature
Every completed action is appended to the global `AI_Employee_Vault/Logs/audit_trail.log`.
- **Metadata Logged**: Timestamp, Executor ID (e.g., `X_SENTINEL`), Filename, and a unique transaction hash.
- **Purpose**: Creates a permanent, un-editable record for compliance.

### 2. Hash Mismatch Protection
To prevent race conditions where a file might be edited *while* it is being executed:
- The Watcher calculates a SHA-256 hash of the content on pick-up.
- If the file is modified during the execution window, the watcher aborts and logs a **CRITICAL_SECURITY** failure.

---

## 📋 Approval File Metadata Schema

Every draft file in the Vault uses a structured YAML frontmatter. Do not delete these keys!

| Key | Technical Role |
| :--- | :--- |
| `generated_at` | Used for calculating "Response Latency." |
| `risk_level` | (LOW/MEDIUM/HIGH) Based on the MCP Safety Manifest. |
| `mcp_tool` | The exact tool name that was used to draft the content. |
| `context_id` | Links the draft back to the original `Needs_Action` trigger. |
| `content` | **The payload.** This is exactly what will be sent. |

---

## 📊 Risk Classification & Decision Logic

The AI automatically tags its drafts with risk categories to help you prioritize your reviews.

| Category | AI Logic | Human Strategy |
| :--- | :--- | :--- |
| 🟢 **LOW** | Informational summaries (e.g., Briefing). | Quick glance, no heavy audit required. |
| 🟡 **MEDIUM** | Standard replies to existing contacts. | **Verify Tone** matches your persona. |
| 🔴 **HIGH** | Public posts, Payments, or New Contacts. | **Verify Accuracy** and data points before move. |

---

## 🔧 Troubleshooting the Workflow

| Issue | Cause | Fix |
| :--- | :--- | :--- |
| **File stayed in `Approved/`** | The specific Watcher is "OFFLINE". | Run `hamzai.py pulse` to check thread health. |
| **Draft changed after Move** | Metadata corruption. | Delete the file and run `hamzai.py triage` to regenerate. |
| **Double Drafts** | Duplicate trigger IDs in state files. | Clear the `Config/state_*.json` file and restart. |
| **Execution Failed** | Platform UI update / 2FA required. | Check `Logs/watcher_[platform].log` for specific error. |
