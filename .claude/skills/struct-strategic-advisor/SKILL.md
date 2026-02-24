---
name: struct-strategic-advisor
description: Specialized skill for generating proactive strategic reports and daily briefings. Use when a "strategic_briefing" prompt is detected in the vault.
---

# StructAI Strategic Advisor

This skill acts as the "executive" layer of StructAI. It analyzes the entire vault to provide a bird's-eye view of your digital presence.

## Analysis Requirements

1. **Vault Audit**: Scan `AI_Employee_Vault/Needs_Action` and `AI_Employee_Vault/Plans` for pending work.
2. **Context Pulse**: Read `AI_Employee_Vault/Config/struct_context.json` to identify recent trends or recurring entities (people/companies).
3. **Playbook Alignment**: Review all files in `AI_Employee_Vault/Playbooks/` to ensure current actions match stated goals.

## Output Structure: The "StructReport"

Generate a report saved to `AI_Employee_Vault/Briefings/REPORT_[TIMESTAMP].md` with the following sections:

### 1. 🚦 System Vitality
- Summary of pending high-priority actions.
- Health status of all Sentinels (from `struct pulse` logic).

### 2. 🧠 Intelligence Insights
- Linking recent cross-platform events (e.g., "Found a LinkedIn message and an Email from [Person] regarding [Topic]").

### 3. 🚀 Proactive Suggestions
- Suggestions for new LinkedIn posts based on the `LinkedIn_Tone.md` playbook.
- Recommended follow-ups for stale items.

### 4. 📈 Goal Tracking
- How well current activity aligns with the strategic playbooks.

## Mandatory Header
Include: `type: strategic_report`, `status: active`.
