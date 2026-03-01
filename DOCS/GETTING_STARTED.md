# 🚀 Getting Started — Complete Setup & Usage Guide

## What Is HamzAI?

HamzAI is a **Gold Tier Digital FTE** (Full-Time Equivalent) — an autonomous AI employee that:
- Monitors your Gmail, WhatsApp, LinkedIn, Facebook, and X 24/7
- Creates action files for anything that needs your attention
- Drafts posts, emails, and replies — awaiting your approval before sending
- Generates a **Monday Morning CEO Briefing** with real accounting data from Odoo
- Runs completely from **one command** on your machine

---

## Part 1: Initial Setup (Do Once)

### Step 1 — Install Prerequisites

```powershell
# Python 3.13+
python --version

# Node.js (for some MCP servers)
node --version

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers (for WhatsApp, Facebook, X automation)
playwright install chromium
```

### Step 2 — Configure Your Environment

Copy the example environment file and fill it in:

```powershell
copy .env.example .env
```

Then open `.env` and fill in your credentials:

```env
# ── Required ──────────────────────────────
HAMZ_TIER=gold
DRY_RUN=true              # Keep true until you're ready to go live

# ── Gmail ─────────────────────────────────
GMAIL_CREDENTIALS_PATH=./AI_Employee_Vault/Config/gmail_credentials.json
GMAIL_TOKEN_PATH=./AI_Employee_Vault/Config/gmail_token.pickle

# ── Facebook ──────────────────────────────
FACEBOOK_USERNAME=your_facebook_email
FACEBOOK_PASSWORD=your_facebook_password

# ── X (Twitter) ───────────────────────────
X_USERNAME=your_x_username
X_PASSWORD=your_x_password

# ── Odoo (Accounting) ─────────────────────
ODOO_URL=http://localhost:8069
ODOO_DB=hamzai_odoo
ODOO_USERNAME=admin@hamzai.com
ODOO_PASSWORD=your_odoo_admin_password
```

### Step 3 — Set Up Gmail Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a project → Enable **Gmail API**
3. Create **OAuth 2.0 credentials** (Desktop App type)
4. Download `credentials.json`
5. Rename it to `gmail_credentials.json` and place it at:
   ```
   AI_Employee_Vault/Config/gmail_credentials.json
   ```
6. On first run, a browser will open for you to authorize — this creates `gmail_token.pickle`

### Step 4 — Start Odoo (Accounting System)

```powershell
# Start Odoo + PostgreSQL via Docker
docker-compose up -d

# Check both containers are running
docker-compose ps
```

Then open **http://localhost:8069** and create your database.
See [ODOO_SETUP.md](ODOO_SETUP.md) for the detailed walkthrough.

---

## Part 2: Running the AI Employee

### The Only Command You Need

```powershell
# Production — runs forever, monitoring all platforms
python orchestrator.py --daemon
```

That's it. This single command starts **all 6 watchers** simultaneously:

| Watcher | Monitors | Interval |
|---------|----------|----------|
| GmailWatcher | Unread important emails | 2 min |
| WhatsAppWatcher | Urgent WhatsApp messages | 30 sec |
| LinkedInWatcher | LinkedIn notifications | 5 min |
| FacebookWatcher | Facebook mentions | 1 min |
| XWatcher | X (Twitter) mentions | 1 min |
| FileWatcher | Files dropped in `/Drop/` folder | 10 sec |

### Other Commands

```powershell
# Test run — scans once and exits (great for verifying setup)
python orchestrator.py --once

# Simulate only — nothing will actually post/send
python orchestrator.py --daemon --dry-run
```

---

## Part 3: Day-to-Day Usage

### Watching for New Items

When a watcher detects something new (email, mention, message), it creates a file:

```
AI_Employee_Vault/Needs_Action/
├── Comms/
│   └── EMAIL_1234abcd.md          ← New email needing reply
├── Business/
│   ├── FACEBOOK_20260228_abc.md   ← Facebook mention needing response
│   └── X_20260228_def.md          ← X mention needing response
```

Open these files in **Obsidian** (or any editor) to see what action is needed.

### Approving an AI Draft

When the AI drafts a post or reply, it **never sends it automatically**. It creates an approval file:

```
AI_Employee_Vault/Pending_Approval/
├── Facebook/
│   └── FACEBOOK_post_20260228_abc.md   ← Draft post waiting for you
├── X/
│   └── X_post_20260228_def.md
└── Accounting/
    └── ACCOUNTING_create_invoice_xyz.md
```

**To Approve:** Move the file to the matching `Approved/` folder:
```text
Pending_Approval/Facebook/FACEBOOK_post_20260228_abc.md
         ↓  (move it)
Approved/Facebook/FACEBOOK_post_20260228_abc.md
```

**⚡ Native Auto-Execution**
The exact moment the matching **Watcher** runs its next polling cycle (e.g. `FacebookWatcher`), it will discover the approved file. 
Because execution is now **native**, the watcher will physically execute the action (launching Chrome, typing your post, and clicking send via Playwright, or firing off the Gmail API) without needing to wake up an LLM or use an MCP tool. 

Once executed, the file is automatically moved to the `/Done/` folder.

**To Reject:** Simply delete the file. The orchestrator will ignore it.

### Reading the CEO Briefing (Every Monday)

Every Sunday at 11 PM, the AI generates your **Monday Morning CEO Briefing**:

```
AI_Employee_Vault/Briefings/
└── 2026-02-28_Monday_CEO_Briefing.md
```

Open it in Obsidian to see:
- Revenue vs. targets
- Completed tasks this week
- Pending items / bottlenecks
- Social media engagement
- Proactive suggestions

### Manually Triggering a CEO Briefing

```powershell
python -c "
from Core.briefing_manager import BriefingManager
from Core.config import Config
bm = BriefingManager(Config.VAULT_PATH)
bm.generate_weekly_report()
print('Briefing task created!')
"
```

---

## Part 4: Vault Folder Reference

```
AI_Employee_Vault/
├── Needs_Action/          ← AI puts new items here for your awareness
│   ├── Comms/             ← Emails, WhatsApp messages
│   └── Business/          ← Social media mentions, LinkedIn activity
│   └── Plans/             ← AI task files for the Ralph Loop
├── Pending_Approval/      ← AI drafts waiting for your approval
│   ├── Facebook/
│   ├── LinkedIn/
│   ├── X/
│   └── Accounting/
├── Approved/              ← Move files here to approve an action
│   ├── Facebook/
│   ├── LinkedIn/
│   ├── X/
│   └── Accounting/
├── Done/                  ← Completed tasks are archived here
├── Briefings/             ← CEO Briefings generated weekly
├── Logs/                  ← Full audit log of every action
├── Config/                ← Watcher state files and credentials
├── Templates/             ← Briefing and document templates
├── Business_Goals.md      ← Your revenue targets and KPIs (edit this!)
├── Company_Handbook.md    ← Rules of Engagement for the AI
└── Dashboard.md           ← Live dashboard (auto-updated every 15 min)
```

---

## Part 5: Going Live (Switching Off Dry Run)

When you've verified everything works:

1. Open `.env`
2. Change `DRY_RUN=true` → `DRY_RUN=false`
3. Restart the orchestrator:

```powershell
# Stop current run with Ctrl+C, then:
python orchestrator.py --daemon
```

> ⚠️ **Important:** With `DRY_RUN=false`, the Watchers will actually physically take control of your browser to post to Facebook, X, LinkedIn, and send emails out from your account natively the second you approve a file. Only enable this when you're confident everything is configured correctly.

---

## Part 6: Emergency Stop

To immediately halt all activity:

```powershell
# Create the emergency stop signal
echo "" > AI_Employee_Vault/Config/EMERGENCY_STOP
```

All watchers check for this file every cycle and shut down cleanly. Delete the file to restart.

---

## More Help

| Guide | What It Covers |
|-------|----------------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Full system diagram and how components connect |
| [ODOO_SETUP.md](ODOO_SETUP.md) | Docker-based Odoo accounting setup |
| [WATCHERS_GUIDE.md](WATCHERS_GUIDE.md) | How each watcher works and how to configure it |
| [MCP_SERVERS_GUIDE.md](MCP_SERVERS_GUIDE.md) | All available AI tools and actions |
| [APPROVAL_WORKFLOW.md](APPROVAL_WORKFLOW.md) | Full approval/rejection process |
| [CEO_BRIEFING_GUIDE.md](CEO_BRIEFING_GUIDE.md) | How the weekly briefing is generated |
| [TESTING_GUIDE.md](TESTING_GUIDE.md) | Commands to verify every feature works |
