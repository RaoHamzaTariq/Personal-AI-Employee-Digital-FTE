# 📊 Odoo ERP: The CEO's Financial Intelligence Guide

Odoo is the "Knowledge Base" of your business. This guide explains how HamzAI connects your ERP data (Invoices, Partners, Products) with your social and email communications.

---

## 🎭 The "Financial Director" Metaphor

Imagine you have a financial director named **Oliver**. Oliver has a master key to your Odoo 17 database. Every time a new client emails you, Oliver looks into the Odoo files. He checks:
1.  **Who is this?** (Partner Name/ID)
2.  **Are they paid?** (Invoice Status)
3.  **What did they buy?** (Product History)

**This is the `OdooWatcher` and `OdooMCP`'s role.** It makes the AI "Financially Literate" so it never says something that contradicts your actual business data.

---

## 🛠️ The "Sync & Strategy" Workflow

Odoo doesn't just "sit there." It actively feeds the AI's "Executive Mind."

### Phase 1: Periodic Pulse (Automatic Sync)
Every 15 minutes, the AI-Odoo bridge (Sync Sentinel) performs a "Pull."
- It downloads your latest `res.partner` (clients) and `account.move` (invoices).
- It places a summary of these in your `AI_Employee_Vault/Odoo_Sync/` folder.

### Phase 2: Strategic Synthesis (Briefing)
The AI (Ralph's Loop) reads these financial summaries.
- It identifies that "Sales are up 10% this week."
- It calculates "We have $2,000 in unpaid invoices."
- It writes this into your **CEO Strategic Briefing**.

### Phase 3: Response Intelligence
When the AI drafts an email for you:
- It uses the Odoo data to say: *"I see your invoice #456 is still pending. Can I help you with that?"*
- This creates a much more professional and "Real" experience for your clients.

---

## 🔐 Security & Docker (The CEO View)

### 1. The Local Firewall
Your Odoo instance is running in a **Docker Container** on your local machine. It is not open to the public internet. The HamzAI Digital FTE talks to it over a private local connection (`localhost:8069`).

### 2. Read-Only Safety (Gold Tier Default)
For your security, the AI's default "Permission" is **Read-Only**. It can see your data to write drafts, but it cannot "Validate" a payment or "Delete" an invoice without your manual intervention in the Odoo UI.

---

## 📋 How to Check Odoo Health from the Vault

If you want to know if the AI can "See" your financial data:

1.  **Open** your `.env` file in the project root.
2.  **Verify** that `ODOO_URL` is set to `http://localhost:8069`.
3.  **Run** the status command:
    ```powershell
    python hamzai.py pulse
    ```
    (Wait for the "Odoo Bridge: SUCCESS" message).

---

## 🆘 CEO Frequently Asked Questions

### "Why isn't the AI seeing my new client?"
The Odoo bridge syncs every 15 minutes. If you just added a client in Odoo, wait a few minutes, or run `python hamzai.py triage` to force an immediate update of the AI's financial knowledge.

### "Can the AI send invoices for me?"
Currently, the AI **Drafts** the "Notify Client" message. You still need to go into the Odoo UI to physically "Print" or "Register Payment," unless you enable the **Odoo Write-Access** permission in the `mcp-servers/odoo-mcp/` config.

### "What if my Docker container stops?"
If Odoo is offline, the AI will log: *"Unable to reach Odoo. Falling back to Generic Persona."* This means the AI will still work, but its drafts will be less "Smart" because it can't see your client's payment history.

### "How do I update my products?"
Simply add them in the Odoo 17 interface. The AI will detect the new product names during its next sync and start including them in its "Pricing" suggestions.
