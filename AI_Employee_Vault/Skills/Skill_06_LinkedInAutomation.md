---
skill_id: 6
name: LinkedInAutomation
version: 1.0.0
tier: silver
status: active
dependencies:
  - mcp_server_smith
  - hitl_gatekeeper
---

# Skill 06: LinkedInAutomation

## Purpose
Generate business content, schedule posts, monitor engagement, and manage LinkedIn interactions with required human approval.

## When to Use
- Business goal-driven content generation
- Scheduled content posting based on calendar
- Engagement monitoring and response drafting
- Connection request management (viewing only)
- LinkedIn activity analysis

## Inputs
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| action_type | string | Yes | Type of action (post, comment, engage, analyze) |
| content_type | string | Yes | Type of content (article, post, comment, reply) |
| business_goals | array | Yes | Business objectives to align content with |
| target_audience | string | Yes | Intended audience for the content |
| content_draft | string | Yes | Draft content to be posted |
| schedule_time | string | No | Preferred time for scheduling |
| engagement_type | string | No | Specific engagement action (like, comment, share) |

## Outputs
| Field | Type | Description |
|-------|------|-------------|
| draft_status | string | Status of content creation (success, error) |
| draft_path | string | Path to saved draft in Pending_Approval/LinkedIn/ |
| approval_needed | boolean | Always true in Silver tier |
| mcp_response | object | Response from LinkedIn MCP server |
| audit_log | object | Audit trail entry |
| engagement_metrics | object | Expected engagement metrics |

## Workflow Steps
1. Analyze business goals and recent wins from company context
2. Generate relevant content that aligns with objectives
3. Save draft to `/Pending_Approval/LinkedIn/POST_<timestamp>.md`
4. Notify user of pending approval requirement
5. Wait for user to move draft to `/Approved/LinkedIn/` folder
6. Schedule via LinkedIn MCP server when approved
7. Monitor engagement and report metrics
8. Log execution and update dashboard

## MCP Server Integration
- Uses LinkedIn MCP server to handle actual posting
- Follows approval workflow: Draft → Pending Approval → Schedule
- Implements rate limiting (max 5 posts/day, 20 comments/day)
- Monitors engagement metrics post-publication

## Content Guidelines
- Professional business content only (no personal posts)
- Align with company values and goals
- Include relevant industry insights
- Follow LinkedIn best practices
- Maintain consistent posting schedule

## Example Usage
```yaml
# Example input
action_type: "post"
content_type: "article"
business_goals:
  - "Increase brand awareness"
  - "Showcase recent project success"
  - "Engage with industry professionals"
target_audience: "Business leaders and tech professionals"
content_draft: "Exciting news! We recently completed a major project that resulted in a 35% efficiency improvement for our client. Here's how we did it:\n\n[Detailed content about project methodology and outcomes]"
schedule_time: "2026-02-19T09:00:00Z"
engagement_type: "post"

# Example output
draft_status: "success"
draft_path: "/Pending_Approval/LinkedIn/POST_20260218_120001.md"
approval_needed: true
engagement_metrics:
  expected_impressions: 1500
  target_audience_match: 0.78
mcp_response:
  draft_created: true
  awaiting_approval: true
audit_log:
  timestamp: "2026-02-18T12:00:01Z"
  action: "linkedin_draft_created"
  details: "Business-focused post draft created, awaiting approval"
```

## Error Handling
- MCP server unavailable: Queue content for later scheduling
- Content guidelines violation: Flag for human review before approval
- Rate limit exceeded: Wait for available quota, adjust schedule
- Approval timeout: Mark as low priority for review
- Network connectivity issues: Retry with exponential backoff

## Silver Tier Limitations
- Business-only content (no personal LinkedIn automation)
- All posts require human approval (no auto-publish)
- Rate limited to 5 posts/day, 20 comments/day
- No direct message automation (only reply suggestions)
- View-only for connection requests (no automated acceptance)