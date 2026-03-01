# ✅ Approval Workflow Guide

## Overview

The Human-in-the-Loop (HITL) approval workflow ensures no sensitive action is ever taken without your explicit approval. This is a core Gold Tier safety requirement.

---

## The Two Folders

```
AI_Employee_Vault/
├── Pending_Approval/           ← AI writes here (waiting for you)
│   ├── LinkedIn/
│   ├── Facebook/
│   ├── X/
│   └── Accounting/
└── Approved/                   ← You move files here (AI executes)
    ├── LinkedIn/
    ├── Facebook/
    ├── X/
    └── Accounting/
```

---

## How To Approve an Action

### Step 1: Find the draft
Open the relevant `Pending_Approval/` subfolder. You'll see files like:

```
FACEBOOK_post_20260228_162200_a3f1b2c3.md
X_post_20260228_162211_336fae33.md
LINKEDIN_post_20260228_162300_5a7b9c1d.md
ACCOUNTING_create_invoice_20260228_162400_ab12cd34.md
```

### Step 2: Review the content
Open the file — it contains:
- What action will be taken
- The exact content/amount
- Who generated it
- When it was created

### Step 3: Approve or Reject

**To Approve:** Move (or copy) the file into the matching `Approved/` subfolder:
```
Pending_Approval/Facebook/FACEBOOK_post_20260228_xxx.md
→  Approved/Facebook/FACEBOOK_post_20260228_xxx.md
```

**To Reject:** Simply delete the file from `Pending_Approval/`. The AI will not retry it.

---

## What Happens After Approval (Native Execution)

Execution is fully automated natively by the **Watchers**, meaning it costs zero API tokens and happens instantly.

The next time the specific platform Watcher runs its polling cycle (usually every 60 seconds), it checks its corresponding `Approved/` folder for a matching file. If found:

1. **Executes Natively:** It executes the action directly (e.g., launching an isolated Playwright browser, navigating to the social feed, typing your post, and clicking publish).
2. **Archives:** It moves the approval file into the `/Done/` folder to prevent duplicate execution.
3. **Logs:** The completed action is logged to the console and to `AI_Employee_Vault/Logs/`.

---

## Risk Levels

| Risk Level | Example Actions | Approval? |
|---|---|---|
| 🟢 **Low** | Reading data, generating summaries | Never |
| 🟡 **Medium** | Drafting content, creating Odoo draft invoices | Creates draft only |
| 🔴 **High** | Publishing posts, recording payments, sending emails | Always required |

---

## DRY_RUN Mode

When `DRY_RUN=true` in your `.env`:
- All high-risk tools log what they *would* do but skip execution
- Approval files are still created in `Pending_Approval/` for review
- Nothing is posted, sent, or saved to Odoo

Set `DRY_RUN=false` when you're ready to go live.
