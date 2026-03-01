# 🧪 Testing Guide — How to Verify Everything Works

## Prerequisites

Make sure these are installed and configured:
- Python 3.13+
- Dependencies installed: `pip install -r requirements.txt`
- Playwright browsers installed: `playwright install chromium`
- `.env` file configured (copy `.env.example` → `.env`, fill in values)
- Docker Desktop running

---

## Test 1: Environment Setup ✅

Verify the environment is correctly loaded:

```bash
python -c "from Core.config import Config; print('TIER:', Config.TIER); print('DRY_RUN:', Config.DRY_RUN); print('VAULT:', Config.VAULT_PATH)"
```

**Expected Output:**
```
TIER: gold
DRY_RUN: True
VAULT: AI_Employee_Vault
```

---

## Test 2: Single Run Scan ✅

Run the orchestrator in one-shot mode to verify all watchers initialize:

```bash
python orchestrator.py --once
```

**Expected Output:**
```
[HamzAI.Orchestrator] INFO - Running gmail cycle...
[HamzAI.Orchestrator] INFO - Running whatsapp cycle...
[HamzAI.Orchestrator] INFO - Running linkedin cycle...
[HamzAI.Orchestrator] INFO - Running file cycle...
[HamzAI.Orchestrator] INFO - Running facebook cycle...
[HamzAI.Orchestrator] INFO - Running x cycle...
[HamzAI.Orchestrator] INFO - Single scan completed.
```

---

## Test 3: Deduplication — No Spam Files ✅

Run the scan twice and confirm no duplicate files appear:

```bash
python orchestrator.py --once
python orchestrator.py --once
```

**Check:** Count action files — should stay the same between runs:
```bash
(Get-ChildItem -Recurse "AI_Employee_Vault\Needs_Action" -Filter "*.md").Count
```

---

## Test 4: Facebook Approval → Auto-Post ✅

1. Create a dummy file `AI_Employee_Vault/Approved/Facebook/test_post.md` with some content.
2. Ensure `DRY_RUN=true` in `.env`.
3. Run the orchestrator:
   ```bash
   python orchestrator.py --once
   ```
**Expected:** The log should say `[DRY-RUN] Would post to Facebook: ...` and the file should be moved to `AI_Employee_Vault/Done/Facebook/`.

---

## Test 5: X (Twitter) Approval → Auto-Post ✅

1. Create a dummy file `AI_Employee_Vault/Approved/X/test_tweet.md`.
2. Run the orchestrator:
   ```bash
   python orchestrator.py --once
   ```
**Expected:** The log should confirm the native X posting attempt (or dry run) and archive the file.

---

## Test 6: Odoo MCP Connection ✅

First make sure Odoo Docker containers are running:
```bash
docker-compose up -d
docker-compose ps   # Check both containers show "Up"
```

Then test Odoo MCP:
```bash
cd mcp-servers/odoo-mcp
python server.py
```

Type this JSON:
```json
{"method": "tool_call", "tool_name": "get_financial_report", "params": {"report_type": "profit_loss", "date_from": "2026-01-01", "date_to": "2026-02-28"}}
```

**With valid Odoo credentials:** Returns real account data
**With DRY_RUN=true:** Returns `[DRY-RUN] Would execute get_financial_report...`
**Without Odoo running:** Returns connection error (expected)

---

## Test 7: CEO Briefing Task Generation ✅

```bash
python -c "
from Core.briefing_manager import BriefingManager
from Core.config import Config
bm = BriefingManager(Config.VAULT_PATH)
bm.generate_weekly_report()
print('Done! Check AI_Employee_Vault/Needs_Action/Plans/')
"
```

**Expected:** A file named `WEEKLY_CEO_BRIEFING_TASK__{today}.md` appears in `AI_Employee_Vault/Needs_Action/Plans/`

---

## Test 8: Daemon Mode (Full System) ✅

Run the full daemon:
```bash
python orchestrator.py --daemon
```

Watch the logs for 2-3 minutes. Confirm:
- Heartbeat messages appear every ~15 minutes
- No crash or unhandled exception
- Watcher sentinels keep looping

Press `Ctrl+C` to stop.

---

## Quick Health Check (All at Once)

Run this PowerShell snippet to verify the full project is intact:

```powershell
Write-Host "=== HamzAI Gold Tier Health Check ===" -ForegroundColor Cyan

# Check watchers
$watchers = @("gmail_watcher","whatsapp_watcher","linkedin_watcher","facebook_watcher","x_watcher","file_watcher")
foreach ($w in $watchers) {
    if (Test-Path "Watchers/$w.py") { Write-Host "✅ $w" -ForegroundColor Green }
    else { Write-Host "❌ $w MISSING" -ForegroundColor Red }
}

# Check MCP servers
$mcps = @("linkedin-mcp","facebook-mcp","x-mcp","email-mcp","odoo-mcp")
foreach ($m in $mcps) {
    if (Test-Path "mcp-servers/$m/server.py") { Write-Host "✅ $m" -ForegroundColor Green }
    else { Write-Host "❌ $m MISSING" -ForegroundColor Red }
}

# Check .env
if (Test-Path ".env") { Write-Host "✅ .env configured" -ForegroundColor Green }
else { Write-Host "❌ .env MISSING - copy from .env.example" -ForegroundColor Red }

# Check Docker
docker-compose ps 2>$null
Write-Host "=== Check Complete ===" -ForegroundColor Cyan
```
