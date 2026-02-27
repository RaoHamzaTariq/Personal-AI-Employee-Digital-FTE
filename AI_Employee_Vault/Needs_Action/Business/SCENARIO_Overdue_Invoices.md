---
action_id: "SCENARIO_INVOICE_RECON"
source: "manual"
importance: "high"
status: "pending"
---

# 🤖 Ralph Scenario: Process Overdue Invoices
**Objective:** Identify, notify, and escalate all overdue invoices for Feb 2026.

## Execution Requirements
1. **Query Odoo**: Fetch all `out_invoice` records in `draft` or `posted` state where `date_due` < today.
2. **Contact Lookup**: For each overdue invoice, find the contact's WhatsApp and Email.
3. **Gentle Reminder**: Send a polite WhatsApp reminder if 1-3 days late.
4. **Formal Escalate**: Draft a formal email if >7 days late (put in `Pending_Approval/Email/`).
5. **Report**: Append status to `AI_Employee_Vault/Logs/Collection_Tracker.json`.

<promise>TASK_COMPLETE</promise>
