# 📊 Weekly CEO Briefing Guide

## What Is the CEO Briefing?

Every Sunday at 11 PM, your AI employee autonomously:
1. Reviews your business goals from `Business_Goals.md`
2. Fetches financial data from Odoo (invoices, payments, expenses)
3. Scans pending items across the vault
4. Writes a **Monday Morning CEO Briefing** in `AI_Employee_Vault/Briefings/`

This transforms the AI from a reactive tool into a **proactive business partner**.

---

## How It Works (Full Flow)

```
Sunday 11 PM
    ↓
Orchestrator triggers generate_briefing(type="weekly")
    ↓
BriefingManager writes:
  "WEEKLY_CEO_BRIEFING_TASK__{date}.md" → Needs_Action/Plans/
    ↓
Ralph Wiggum Loop picks up the task
    ↓
AI reads Business_Goals.md + all pending Needs_Action files
    ↓
AI calls Odoo MCP: get_financial_report("profit_loss", date_from, date_to)
    ↓
AI synthesizes into CEO Briefing
    ↓
CEO Briefing saved to:
  AI_Employee_Vault/Briefings/{date}_Monday_CEO_Briefing.md
    ↓
Task file moved to Done/
```

---

## Manual Trigger

You don't have to wait until Sunday to test the briefing:

```bash
# This manually triggers one cycle that includes briefing generation
python orchestrator.py --once
```

Or trigger it programmatically:
```python
from Core.briefing_manager import BriefingManager
from Core.config import Config
bm = BriefingManager(Config.VAULT_PATH)
bm.generate_weekly_report()
```

---

## The Briefing Prompt (What the AI Reads)

The task file written to `/Needs_Action/Plans/` contains a detailed instruction set for the Ralph Loop:

```markdown
# Weekly CEO Briefing Task — 2026-02-28

## Instructions for AI Agent
1. Read AI_Employee_Vault/Business_Goals.md for targets
2. Use Odoo MCP tool `get_financial_report` (type=profit_loss, this week)
3. Count items in all /Needs_Action/ subdirectories (pending workload)
4. Count items in /Done/ created this week (completed work)
5. Identify patterns: overdue items, bottlenecks, social engagement spikes
6. Write a CEO Briefing to /Briefings/2026-02-28_Monday_CEO_Briefing.md
7. Use the template at /Templates/weekly_briefing_template.md
```

---

## Reading Your Briefing

Open Obsidian and navigate to your vault:
1. Go to `AI_Employee_Vault/Briefings/`
2. Open the latest `*_Monday_CEO_Briefing.md` file
3. It will contain revenue, bottlenecks, suggestions, upcoming deadlines

---

## Updating Business Goals

Edit `AI_Employee_Vault/Business_Goals.md` to update your revenue targets,
key metrics, and active projects. The AI reads this every time it generates a briefing.

---

## Scheduling (Windows Task Scheduler)

To automate the Sunday 11 PM trigger on Windows:
1. Open **Task Scheduler**
2. Create a new task: "HamzAI Weekly Briefing"
3. Trigger: Weekly, Sunday, 11:00 PM
4. Action: `python "d:\AI Native Projects\Personal-AI-Employee-Digital-FTE\orchestrator.py" --once`
5. Start in: `d:\AI Native Projects\Personal-AI-Employee-Digital-FTE`
