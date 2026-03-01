# 🆘 Expert Troubleshooting & Debugging Guide

This guide is designed for high-tier technical users to diagnose and fix internal system issues with the HamzAI Digital FTE.

---

## 🔍 The Troubleshooting Matrix

| Problem | Potential Cause | Verification Command | Resolution |
|---|---|---|---|
| **Watcher is "OFFLINE"** | Browser session expired or 2FA required. | `python hamzai.py pulse` | Run `python hamzai.py login [platform]` |
| **No "Needs Action" Files** | `state_*.json` contains current message IDs. | `cat Config/state_gmail.json` | Delete the state file to force a re-scan. |
| **Odoo Sync Fails** | Docker network isolation or wrong DB name. | `docker ps` | Check `ODOO_DB` in `.env` vs Docker logs. |
| **Ralph Loop Stuck** | Corrupt checkpoint file in `In_Progress`. | `ls In_Progress/Ralph/` | Delete the matching `.json` in the Ralph folder. |
| **Orchestrator Crashes** | Memory leak in Playwright session. | `docker stats` | Restart orchestrator to clear browser pool. |

---

## 📂 Understanding the Logs

Every component of HamzAI writes to the `AI_Employee_Vault/Logs/` directory.

### 1. `hamz_orchestrator.log` (The Core)
Look here for:
- Thread lifecycle events (Thread starting/stopping).
- Global errors (Vault permission issues, stop signals).
- **Tip**: Grep for `ERROR` to find critical crashes.

### 2. `watcher_*.log` (The Eyes)
Look here for:
- "Element not found" errors (Usually means a platform updated their UI).
- "Authentication required" flags.
- Poll interval confirmations.

### 3. `ralph_loop.log` (The Brain)
Look here for:
- AI reasoning chains.
- Tool-call failures (e.g., "Odoo MCP returned 401").
- Checkpoint saving/loading events.

---

## 🛠️ Advanced Debugging Techniques

### 1. Forcing a Metadata Refresh
If the AI is "confused" about recent events, you can force it to clear its short-term memory:
```powershell
# Remove all active checkpoints
rm AI_Employee_Vault/In_Progress/Ralph/*.json
```

### 2. Running a Single Platform in Debug Mode
To see the browser window while a watcher runs (to debug UI issues):
1. Open `Core/config.py`.
2. Set `HEADLESS=False`.
3. Run the platform individually: `python hamzai.py run whatsapp`.

### 3. Resetting the Odoo Stack
If Odoo becomes unresponsive or data is corrupt:
```powershell
docker-compose down -v  # Wipes the DB and volumes
docker-compose up -d     # Starts fresh
```
*Note: This will delete all invoices and customer data stored in Odoo.*

---

## 📈 Health Check API
You can check the system state programmatically by reading `AI_Employee_Vault/Config/health_state.json`. 
- `last_heartbeat`: Unix timestamp of the last orchestrator tick.
- `active_threads`: List of watchers currently polling.
- `pending_approvals`: Count of files waiting for human review.
