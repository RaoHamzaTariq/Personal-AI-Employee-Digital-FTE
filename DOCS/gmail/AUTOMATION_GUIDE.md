# 📧 Gmail: The CEO's Inbox Autopilot Guide

Gmail is the command center of your business. This guide explains how HamzAI acts as your high-level executive assistant, filtering your inbox, drafting replies, and ensuring you never miss a high-priority lead or invoice.

---

## 🎭 The "Executive Mailroom" Metaphor

Imagine you have a private secretary named **Grace**. Grace sits in your office and monitors your inbox 24/7. When a new email arrives, Grace doesn't just show it to you—she looks up the sender in your Odoo records, checks your `Business_Goals.md`, and prepares a "Suggested Reply" for you to sign.

**This is the `GmailWatcher`'s role.** It handles the "First Pass" of every email so you only spend time on the final decisions.

---

## 🛠️ The "Safety-First" Inbox Workflow

Your AI never sends an email without your explicit permission. We use a "Drafting Staging Area" logic.

### Step 1: Triage & Detection (Autonomous)
The AI scans your Inbox. If it identifies an email regarding sales, support, or financials, it drafts a response and saves it as a Markdown file at:
`AI_Employee_Vault/Pending_Approval/Email/`.

### Step 2: The CEO Review (The Audit)
1.  **Read the Draft**: Open the file (e.g., `GMAIL_Lead_Followup.md`).
2.  **Verify Information**: The AI will often include real data from your Odoo system in the draft.
3.  **Edit**: Change the wording to match your personal style.
4.  **Approve**: Drag the file into the `AI_Employee_Vault/Approved/Email/` folder.

### Step 3: Secure Sending (API Execution)
Within 30 seconds of approval:
1.  The Gmail Sentinel sees the file.
2.  It uses the **Secure Google API** (no browser needed!) to send the raw text as a reply to the original thread.
3.  The draft is moved to `Done/Email/` as a permanent log.

---

## 🔐 Security & Privacy (The CEO View)

### 1. No Password Required
HamzAI does NOT know your Gmail password. It uses an **API Token** (a digital key) that you created in the Google Cloud Console. This key only allows the AI to "Read and Write" emails; it cannot change your password or delete your account.

### 2. Local-Only Context
While the AI "reads" your emails to summarize them, it does this on your local machine. Your private correspondence is never stored on an external AI cloud—only the "Draft" is sent to the LLM for reasoning.

---

## 📋 How to "Force Draft" an Email from the Vault

Want to send a professional email without even opening Gmail?

1.  **Navigate** to `AI_Employee_Vault/Approved/Email/`.
2.  **Create** a new file named `NewInvoice.md`.
3.  **Paste** this text:

```yaml
---
action_id: "CEO_MAIL_005"
source: "manual"
to: "client@example.com"
subject: "Project Update: March Phase"
status: "approved"
---

Hello! I'm reaching out from my Digital FTE to confirm we have received your payment. 
We are moving to Phase 2 tomorrow.

Best regards,
Hamza
```

The system will see this "Staged Email" and send it natively via the Gmail API instantly.

---

## 🆘 CEO Frequently Asked Questions

### "Why isn't the AI drafting for every email?"
The AI is trained to be **Strategic**. It ignores spam, newsletters, and internal Jira alerts. It only drafts for emails that match your `Business_Goals.md`. If you want it to be more aggressive, update your `Company_Handbook.md`.

### "What if I already replied on my phone?"
The AI checks the "Thread History." If it sees that YOU have already replied, it will automatically cancel its draft and move it to a "Skipped" log so you don't send duplicate messages.

### "How do I 'Refresh' the AI's connection?"
If you see a "Google Auth Error" in the logs:
1.  Delete the `Core/token.json` file.
2.  Run `python hamzai.py triage`.
3.  A browser will open—log in to your Google account once more to regenerate your "Digital Key."
