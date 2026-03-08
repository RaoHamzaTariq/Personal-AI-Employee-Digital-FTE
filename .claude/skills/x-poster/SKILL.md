---
name: x-poster
description: Create and post X (formerly Twitter) content with human approval workflow. Generates X posts, saves them for approval, and posts only after human confirmation.
---

# X Poster Skill (formerly Twitter)

## Purpose
This skill creates and manages content for X with a human-in-the-loop (HITL) workflow. It leverages the X MCP server to handle drafts, approvals, scheduling, and performance summaries, ensuring high engagement in the fast-paced X ecosystem.

## When to Use This Skill
- **Real-time Updates**: When the user wants to comment on "trending topics" or "live events".
- **Concise Content**: When the user wants to share "tips", "hot takes", or "quick announcements".
- **Thread Creation**: When the user wants to "break down a complex topic" into a series of posts.
- **Trend Auditing**: When the user asks "what's trending on X?" or "summarize my X performance".

## Core Tools (via X MCP)
- `draft_x_post(content, topic)`: GENERATES a concise draft MD file in `Pending_Approval/X/`.
- `approve_x_post(content)`: CONVERTS a draft to an approved states in `Approved/X/`.
- `reject_x_post(content)`: MOVES a draft to `Rejected/X/`.
- `schedule_x_post(content, schedule_time)`: CREATES a scheduled draft and triggers HITL.
- `generate_x_summary(topic)`: RETURNS trends and summaries for performance auditing.
- `check_x_post_status(content)`: VERIFIES if the post exists in `Approved/`.

## Detailed Workflow & Protocol

### 1. The Virality Phase (The Hook & Thread)
X content depends on the "Scroll Stop" effect. The agent should focus on:
- **The Hook**: A bold claim or a question that challenges the status quo.
- **Conciseness**: Avoid filler words. Every character must earn its place.
- **Threading**: If the content is >280 characters, the agent should propose a **Thread** structure (Post 1/N, 2/N...).

### 2. Drafting (The Concise Voice)
- **Tool Execution**: Call `draft_x_post`.
- **Character Count**: Strictly adhere to the 280-character limit (ideally 270 to allow for hashtags).
- **Format**: Use line breaks to create "breathable" text.

### 3. Trend Alignment
- Use `generate_x_summary` to identify current hashtags or topics relevant to the user's niche.
- Propose "Response Posts" to trending threads in the industry to increase visibility.

### 4. Continuous Maintenance
- **Status Checks**: Use `check_x_post_status` to ensure timed posts are approved before their deadline.
- **Weekly Trend Report**: Combine `generate_x_summary` with recent `Done/X/` logs to suggest new content directions.

## Content Guidelines & Formatting

### Style Guide
- **Tone**: Bold, authoritative, and direct. Use the "active voice".
- **Hashtags**: Use 1-2 highly relevant hashtags. Over-tagging reduces reach on X.
- **Engagement**: Use "Reply with [Word]" prompts to boost algorithm visibility.

## Troubleshooting & Error Recovery
- **Character Limit Errors**: If a draft is too long, the agent must auto-summarize or ask: "This is 310 chars. Should I shorten it or turn it into a thread?"
- **Approval Deadline**: If a scheduled post (e.g., for 5 PM) is not approved by 4:30 PM, the agent should send an "Urgent Approval Needed" notification to the user's dashboard.
- **Tag Validation**: Ensure hashtags don't contain spaces or prohibited characters.

## Content Guidelines

### Writing Style
- **Concise & Impactful**: Aim for brevity; the character limit is 280 (aim for <270).
- **Mobile Optimized**: Ensure readability in mobile feeds.
- **Hashtags**: Include 1-2 relevant hashtags for reach.
- **Engagement**: Use a clear call to action or a provocative question.

## Implementation Steps

### Step 1: Initialize Draft
1. Confirm topic/content with the user.
2. Call `draft_x_post(content=..., topic=...)`.
3. Provide the user with the path to the approval file.

### Step 2: Manage Approval
1. If the user says "looks good", call `approve_x_post(content=...)`.
2. If the user says "don't post it", call `reject_x_post(content=...)`.

### Step 3: Reporting
1. At user request, call `generate_x_summary(topic=...)`.
2. Present a summary of trends and reach estimates.

## Error Handling
- If the MCP server is unavailable, inform the user and suggest manual creation in the vault.
- If character limit is exceeded, ask the user for a shorter version or suggest one.

## Safety & Compliance
- Ensure content complies with X's terms of service.
- All public posts MUST go through the HITL workflow.
