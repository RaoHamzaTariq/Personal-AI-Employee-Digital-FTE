---
name: linkedin-poster
description: Create and post LinkedIn content with human approval workflow. Generates professional LinkedIn posts, saves them for approval, and posts only after human confirmation.
---

# LinkedIn Poster Skill

## Purpose
This skill creates and manages professional LinkedIn content with a human-in-the-loop (HITL) workflow. It leverages the LinkedIn MCP server to handle drafts, approvals, scheduling, analytics, and lead management, positioning the user as a thought leader in their industry.

## When to Use This Skill
- **Thought Leadership**: When user wants to share "insights", "lessons", or "industry news".
- **Lead Generation**: When user asks to "find new business" or "get LinkedIn leads".
- **Community Management**: When user asks to "check for comments" or "reply to people on LinkedIn".
- **Performance Auditing**: When user asks "how are my professional posts doing?" or "show me my stats".

## Core Tools (via LinkedIn MCP)
- `draft_post(content, topic)`: GENERATES a professional draft MD file in `Pending_Approval/LinkedIn/`.
- `approve_linkedin_post(content)`: CONVERTS a draft to an approved states in `Approved/LinkedIn/`.
- `reject_linkedin_post(content)`: MOVES a draft to `Rejected/LinkedIn/`.
- `schedule_post(content, schedule_time)`: CREATES a scheduled draft and triggers HITL.
- `get_analytics(time_range)`: RETRIEVES performance data (views, engagement, shares).
- `reply_to_comment(comment_id, reply_text)`: DRAFTS a reply for HITL approval.
- `get_leads()`: FETCHES recent lead generation data.
- `check_linkedin_post_status(content)`: VERIFIES if the post exists in `Approved/`.

## Detailed Workflow & Protocol

### 1. The Strategy Phase (The 4 Ps)
Before drafting, the agent should consider the **4 Ps** of LinkedIn Content:
- **Pain**: What problem is the audience facing?
- **Promise**: What is the solution or new way of thinking?
- **Proof**: A personal story, data point, or client result.
- **Push**: A high-value call-to-action (e.g., "DM me 'FTE' to learn more").

### 2. Drafting (The Professional Voice)
- **Tool Execution**: Call `draft_post`.
- **Formatting**: LinkedIn favors white space. Use short 1-2 sentence paragraphs.
- **Hook**: The first 2 lines are the most important as they appear before the "See more" button. Make them disruptive.

### 3. Lead Management & Conversion
- When `get_leads` returns data, the agent should:
    1.  Create a file in `Needs_Action/Leads/` for each lead.
    2.  Draft a personalized outreach message based on the lead's profile.
    3.  Queue the outreach for user approval.

### 4. Continuous Iteration & Maintenance
- **Comment Monitoring**: Regularly (or upon trigger) check for comments and use `reply_to_comment` to keep the engagement high.
- **Monthly Audit**: Use `get_analytics` to identify the top 3 highest-performing posts and propose why they worked.

## Content Guidelines & Formatting

### Style Guide
- **Tone**: Professional, inspirational, and value-first. Avoid "fluff".
- **Hashtags**: Use 2-3 broad tags (e.g., #AI #BusinessDevelopment #Productivity).
- **Hooks**: Start with a "contrarian" take or a "big win" to stop the scroll.

## Troubleshooting & Error Recovery
- **Rate Limits**: LinkedIn is strict. If the MCP server returns rate limit errors, wait at least 1 hour before retrying.
- **Lead Access**: If `get_leads` fails, ensure the LinkedIn Sales Navigator integration (if applicable) is active.
- **Draft Mismatch**: If the user edits a draft in Obsidian, the `content` hash might change. Always re-read the file before calling `approve_linkedin_post`.

## Implementation Steps

### Step 1: Initialize Draft
1. Confirm professional topic/content with the user.
2. Call `draft_post(content=..., topic=...)`.
3. Provide the user with the path to the approval file.

### Step 2: Manage Interaction (Comments)
1. List comments if possible (via browser or other tools).
2. Call `reply_to_comment(comment_id=..., reply_text=...)`.

### Step 3: Reporting
1. At user request, call `get_analytics(time_range="last_7_days")`.
2. Present a summary of views, engagements, and shares.

## Error Handling
- If the MCP server is unavailable, inform the user and suggest manual creation in the vault.
- If lead retrieval fails, log the error and notify the user.

## Safety & Compliance
- Ensure content complies with LinkedIn's professional community policies.
- All public interactions (posts/replies) MUST go through the HITL workflow.
