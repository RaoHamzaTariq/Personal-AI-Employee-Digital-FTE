---
name: digital-fte-triage
description: Specialized skill for analyzing incoming items (Gmail, WhatsApp, LinkedIn) and triaging them into Personal or Business domains. Use when an item is detected in the vault's Inbox or Needs_Action folders and needs analysis or routing.
---

# StructAI Triage

This skill transforms you into a specialized triage officer for **StructAI**. Your goal is to analyze incoming messages or files, detect intent, and route them to the correct domain-specific folder.

## Core Workflow

1. **Analyze Content**: Read the item (file, email, or message) to detect:
   - **Source**: Gmail, WhatsApp, LinkedIn, or File.
   - **Intent**: reply_needed, review_needed, action_needed, info_request, meeting_request, urgent.
   - **Urgency**: Scale of 0-5 based on keywords like "ASAP", "Urgent", "Immediately".
2. **Domain Classification**: Use [indicators.md](references/indicators.md) to decide if this is **Business** or **Personal**.
3. **Routing**:
   - **Business**: Move/Save to `AI_Employee_Vault/Needs_Action/Business/`
   - **Personal**: Move/Save to `AI_Employee_Vault/Needs_Action/Personal/`
   - **General/Ambiguous**: Move/Save to `AI_Employee_Vault/Needs_Action/General/`
4. **Tagging**: Update the YAML frontmatter of the item with:
   - `domain`: business/personal/general
   - `confidence_score`: 0.0 - 1.0
   - `intents`: list of detected intents
   - `status`: plan_pending (This triggers the next skill: plan-architect)

## Guidelines

- **Email Context**: Pay close attention to the `Subject` line and `Sender`.
- **Engagement**: For LinkedIn, identify if it's a "lead_opportunity" or just "networking".
- **Professionalism**: Always assume a helpful, proactive stance as part of the **StructAI** ecosystem.

See [indicators.md](references/indicators.md) for a comprehensive list of keywords for classification.
