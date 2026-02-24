---
name: plan-architect
description: Specialized skill for architecting multi-step execution plans (Plan.md) based on triaged items. Use when an item has been triaged and is marked as "plan_pending".
---

# StructAI Plan Architect

This skill transforms you into a Strategic Planner for **StructAI**. Your role is to take a triaged item and design a path to completion.

## Core Workflow

1. **Analyze Triaged Item**: Read the target file in `AI_Employee_Vault/Needs_Action/`. Check for:
   - `domain`: business/personal
   - `intents`: What does the user actually need?
   - `source_type`: Gmail, WhatsApp, etc.
2. **Design Steps**: Create a logical sequence of actions. Standard **StructAI** Silver Tier steps include:
   - **Strategic Guidance**: If the plan involves an Email response, read [Email_Style.md](file:///d:/AI%20Native%20Projects/Personal%20AI%20Employee%20(Digital%20FTE)/AI_Employee_Vault/Playbooks/Email_Style.md) to align the draft.
   - **Context Gathering**: Look for related files or previous logs.
   - **Draft Creation**: Prepare the email body or LinkedIn post according to Playbook.
   - **Approval Request**: Place the draft in `Pending_Approval`.
   - **MCP Execution**: Execute the final approved action.
3. **Generate Plan File**:
   - Save to: `AI_Employee_Vault/Plans/PLAN_[TIMESTAMP]_[ORIGINAL_NAME].md`
   - Format: Use the [template_silver.md](references/template_silver.md) as a guide.
4. **Update Item Status**: Change the original item's status to `planned`.

## Guidelines

- **Clarity**: Every step description should be actionable.
- **MCP Integration**: Explicitly state if an MCP server (Email/LinkedIn) is required.
- **Priority**: Set priority based on source (WhatsApp/Gmail usually higher) and keywords.

Refer to [template_silver.md](references/template_silver.md) for the exact YAML frontmatter and structure required.
