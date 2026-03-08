---
name: facebook-poster
description: Create and post Facebook content with human approval workflow. Generates Facebook posts, saves them for approval, and posts only after human confirmation.
---

# Facebook Poster Skill

## Purpose
This skill creates and manages Facebook content with a human-in-the-loop (HITL) workflow. It leverages the Facebook MCP server to generate drafts, handle approvals, and schedule posts, ensuring every post aligns with brand voice and safety standards.

## When to Use This Skill
- **New Content**: When the user asks to "post about something" or "draft a Facebook update".
- **Scheduling**: When the user provides a specific time or asks to "queue a post for tomorrow".
- **Status Checks**: When the user follows up with "did my post go out?" or "check the Facebook draft status".
- **Summarization**: When the user asks "how is our Facebook content performing?" or "give me a summary of our posts".

## Core Tools (via Facebook MCP)
- `draft_facebook_post(content, topic)`: GENERATES a draft MD file in `Pending_Approval/Facebook/`.
- `approve_facebook_post(content)`: CONVERTS a draft to an approved states in `Approved/Facebook/`.
- `reject_facebook_post(content)`: MOVES a draft to `Rejected/Facebook/`.
- `schedule_facebook_post(content, schedule_time)`: CREATES a scheduled draft and triggers HITL.
- `generate_facebook_summary(topic)`: RETURNS trends and summaries for content auditing.
- `check_facebook_post_status(content)`: VERIFIES if the post exists in `Approved/`.

## Detailed Workflow & Protocol

### 1. Perception & Research Phase
- **Audience Mapping**: Identify if the post is for current followers, prospective clients, or general community.
- **Trend Alignment**: Use `generate_facebook_summary` to see what topics have resonance before drafting.
- **Topic Deep-Dive**: If the user's topic is broad ("AI"), research specifically for Facebook-relevant angles (e.g., "How AI saves local business owners 10 hours a week").

### 2. The Content Generation Framework (AIDA)
When generating content, use the **AIDA** framework:
1.  **Attention**: A punchy first line or provocative question.
2.  **Interest**: A relatable fact, story, or "insider" insight.
3.  **Desire**: The benefit to the reader (value proposition).
4.  **Action**: A clear Call-to-Action (CTA) like "Comment 'YES' if you agree" or "Read the full guide here".

### 3. Drafting & Human-in-the-Loop (HITL)
- **Tool Execution**: Call `draft_facebook_post`.
- **Validation**: DO NOT just say "I drafted it." Provide the file path and ask: "I've placed the draft in `${VAULT_PATH}/Pending_Approval/Facebook/`. Would you like me to approve it now, or will you review it in Obsidian first?"

### 4. Continuous Iteration (Ralph Wiggum)
- If the user asks to "fix all Facebook drafts", the agent should:
    1.  List files in `Pending_Approval/Facebook/`.
    2.  For each file: Read content -> Revise based on current goals -> Re-draft -> Delete old draft.

### 5. Auditor Role
- Once a week (or upon request), execute `generate_facebook_summary` and cross-reference with `Done/Facebook/` logs to create a "Business Performance Briefing".

## Content Guidelines & Formatting

### Style Guide
- **Tone**: Friendly, professional, and accessible. No jargon.
- **Formatting**: Use emojis (Sparingly, 1-3 per post) and bullet points for readability.
- **Hashtags**: Append 2-4 relevant tags (e.g., #DigitalFTE #AIAutomation).

## Troubleshooting & Error Recovery
- **Sync Issues**: If `VAULT_PATH` is not set or accessible, check `.env` immediately.
- **Duplicate Prevention**: Before drafting, call `check_facebook_post_status` to ensure substantially similar content isn't already approved.
- **MCP Failure**: If tools fail, manually create the MD file in the vault and inform the user of the path for manual intervention.

## Implementation Steps

### Step 1: Initialize Draft
1. Confirm topic/content with the user.
2. Call `draft_facebook_post(content=..., topic=...)`.
3. Provide the user with the path to the approval file.

### Step 2: Manage Approval (Optional/Interactive)
1. If the user says "looks good", call `approve_facebook_post(content=...)`.
2. If the user says "don't post it", call `reject_facebook_post(content=...)`.

### Step 3: Scheduling (If requested)
1. Call `schedule_facebook_post(content=..., schedule_time=...)`.

## Error Handling
- If the MCP server is unavailable, inform the user and suggest manual creation in the vault.
- If content generation fails, retry with a different prompt or ask for clarification.

## Safety & Compliance
- Ensure content complies with Facebook's community standards.
- Sensitive topics must always go through the HITL workflow (never auto-approve).
