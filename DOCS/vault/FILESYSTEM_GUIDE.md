# 📂 The Vault: Your AI Employee's Office Guide

The `AI_Employee_Vault/` is not just a folder—it is the physical "Office" where your Digital FTE lives and works. This guide explains how to walk through this office and understand what the AI is doing.

---

## 🏛️ The "Office Layout" Metaphor

Think of the Vault as a physical building with different departments:

1.  **The Inbox (The Reception)**: Where raw files (PDFs, Images, Invoices) arrive.
2.  **Needs_Action (The Work Desk)**: Where the AI puts tasks it is currently "Thinking" about.
3.  **Pending_Approval (The Outbox)**: Where the AI leaves "Sticky Notes" and "Drafts" for you to sign.
4.  **Approved (The Final Signature)**: Where you place files that you want the AI to "Send" or "Publish".
5.  **Done (The Filing Cabinet)**: Where every completed task is archived forever.

---

## 🛠️ Managing Your Employee via Files

You don't need to "Prompt" the AI in a chat box. You manage it by moving folders around.

### 1. Training the Persona (`/Playbooks`)
If you want to change how the AI speaks or what it knows:
- **`Company_Handbook.md`**: Tell it your rules (e.g., "Don't work on weekends").
- **`Business_Goals.md`**: Tell it your targets (e.g., "I want 10 new leads this month").
As soon as you save these files, the AI's "Brain" updates immediately.

### 2. The "Paper Trail" (`/Logs`)
Every single decision the AI makes is recorded. This is your "Audit Log." 
- If the AI makes a mistake, open `Logs/audit_trail.log` to see exactly why it thought that was the right choice. It creates complete **Accountability**.

---

## 🔐 The "Safety Gate" (The FileSystem Lock)

The most powerful feature of the Vault is that the AI **cannot cross folders**.

*   **The Wall**: The AI can *write* to `Pending_Approval`. 
*   **The Lock**: The AI *cannot read* from `Approved` unless a Human physically moves the file there.
*   **The Result**: This folder structure is the "Physical Safety" that prevents the AI from ever "going rogue." It is trapped in its "Office" until you let it out.

---

## 📋 Standard Daily Vault Routine for CEOs

1.  **Morning**: Check `Needs_Action/` to see what the AI detected overnight (Emails, WhatsApps).
2.  **Lunch**: Open `Pending_Approval/` and read the drafted replies. 
3.  **Action**: Drag the drafts you like into `Approved/`. Delete the ones you don't.
4.  **Evening**: Review the `Briefings/` folder for your daily strategic summary.

---

## 🆘 CEO Frequently Asked Questions

### "Can I delete files in the Vault?"
Yes. You are the CEO. Deleting a file in `Pending_Approval` is the same as telling the AI "Cancel this task." 

### "Where do I put my Odoo backups?"
Put them in `AI_Employee_Vault/Odoo_Sync/`. The AI will automatically scan them and update your strategic briefings with the new numbers.

### "What happens if I move a file to the wrong folder?"
The AI will simply ignore it. The Sentinels are trained to only look at specific "Trays" (folders). If you put an Email draft in the LinkedIn folder, the system will log a "Type Mismatch" and wait for you to fix it.

### "Why are there so many folders?"
This structure is what allows the AI to be "Multi-Threaded." It can handle 5 different social platforms and your accounting at the same time without getting confused.
