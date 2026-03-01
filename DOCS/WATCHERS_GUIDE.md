# 👁️ Watchers (Sentinels) Guide

## What Are Watchers?
Watchers are lightweight Python scripts that run as background threads inside the Orchestrator. They are your AI employee's **sensory system** — constantly polling platforms for new events so the AI never has to be told "hey, you got a message."

---

## Active Watchers

| Watcher | File | Platform | Polls Every |
|---|---|---|---|
| **Gmail Watcher** | `Watchers/gmail_watcher.py` | Gmail (Important & Unread) | 120 seconds |
| **WhatsApp Watcher** | `Watchers/whatsapp_watcher.py` | WhatsApp Web | 30 seconds |
| **LinkedIn Watcher** | `Watchers/linkedin_watcher.py` | LinkedIn Notifications | 5 minutes |
| **Facebook Watcher** | `Watchers/facebook_watcher.py` | Facebook Mentions | 60 seconds |
| **X Watcher** | `Watchers/x_watcher.py` | X (Twitter) Mentions | 60 seconds |
| **File Watcher** | `Watchers/file_watcher.py` | Local Drop Folder | 10 seconds |

---

## How Watchers Work (The Pattern)

All watchers extend `Watchers/base_watcher.py` and follow a two-part core loop:

```text
-- PART 1: INGESTION --
1. Poll platform for new items (emails, mentions, etc.)
2. Compute a unique hash ID for each item
3. Check if the ID is in state["processed_ids"]
   → If YES: skip (already handled)
   → If NO: create a .md file in /Needs_Action/, save ID to state
4. Save state to Config/state_{name}.json  ← prevents duplicates on restart

-- PART 2: NATIVE EXECUTION --
5. Check the Vault's /Approved/ folder for any user-approved drafts
6. If an approved file exists, physically execute the action (Launch Chrome, post, send email, etc.)
7. Archive the drafted post directly to the /Done/ folder

8. Sleep for configured interval. Stop Playwright gracefully.
9. Repeat cycle
```

---

## Deduplication — Why You Won't Get Spam Files

Each watcher saves a set of processed item IDs to a JSON state file:
- Gmail → `AI_Employee_Vault/Config/state_gmail.json`
- Facebook → `AI_Employee_Vault/Config/state_facebook.json`
- X → `AI_Employee_Vault/Config/state_x.json`
- etc.

Once an item is processed, its hash ID is saved permanently. Even if you restart the orchestrator, the watcher will skip already-processed items.

---

## Action Files Created

When a watcher detects a new event, it creates a file like:

```
AI_Employee_Vault/Needs_Action/Business/FACEBOOK_20260228_162200_FB_a3f1b2c3.md
AI_Employee_Vault/Needs_Action/Comms/EMAIL_1234567890abcdef.md
AI_Employee_Vault/Needs_Action/Business/X_20260228_161211_X_336fae33.md
```

These files contain structured YAML frontmatter + a human-readable description of what action is needed.

---

## Configuring Watcher Intervals

Edit `Core/config.py` or set in `.env`:

```env
CHECK_INTERVAL_GMAIL=120      # seconds
CHECK_INTERVAL_WHATSAPP=30
CHECK_INTERVAL_SOCIAL=60
```

---

## Adding a New Watcher

1. Create `Watchers/your_platform_watcher.py`
2. Extend `BaseWatcher`
3. Implement `check_for_updates()` and `create_action_file()`
4. Import and add to `self.watchers` list in `orchestrator.py`

---

## Emergency Stop

To immediately halt all watchers:
```bash
# Create this file to trigger emergency stop
echo "" > AI_Employee_Vault/Config/EMERGENCY_STOP
```

All watchers check for this file on every cycle and will stop cleanly.
