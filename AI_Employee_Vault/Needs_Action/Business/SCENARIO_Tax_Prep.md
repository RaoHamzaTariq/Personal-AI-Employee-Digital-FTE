---
action_id: "SCENARIO_TAX_PREP"
source: "manual"
importance: "critical"
status: "pending"
---

# 🤖 Ralph Scenario: Q1 Tax Preparation
**Objective:** Consolidate all financial data into a tax-ready summary.

## Execution Requirements
1. **Financial Reports**: Pull 'Profit & Loss' and 'Balance Sheet' for Jan-Mar 2026 from Odoo.
2. **Expense Audit**: Scan `AI_Employee_Vault/Done/` for all `WORKFLOW_Expense` files to ensure all receipts are accounted for.
3. **Subscription Scan**: List all active recurring payments found in bank statements and flag any >$50.
4. **Consolidation**: Generate a master Markdown file `AI_Employee_Vault/Briefings/2026_Q1_Tax_Meta.md`.

<promise>TASK_COMPLETE</promise>
