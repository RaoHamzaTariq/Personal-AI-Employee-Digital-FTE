# LinkedIn MCP Server

Model Context Protocol server for LinkedIn automation with comprehensive safety controls. This server enables the Atlas Digital FTE to draft, schedule, and manage LinkedIn content while maintaining strict human-in-the-loop approval requirements for all public-facing actions.

## Features

- **Draft Generation**: Create LinkedIn post drafts based on business context
- **Safe Scheduling**: Publish posts only after explicit approval
- **Analytics Retrieval**: Get account performance metrics
- **Engagement Management**: Draft replies to comments (with approval)
- **Lead Detection**: Identify potential business opportunities
- **Rate Limiting**: Enforce posting limits (5 posts/day, 20 comments/day)
- **Business-Only Content**: Enforce professional content standards

## Prerequisites

1. **LinkedIn Account**:
   - Valid LinkedIn account credentials
   - Account in good standing (no restrictions)

2. **Vault Setup**:
   - Configure the AI Employee Vault with required folder structure
   - Ensure `Approved/LinkedIn/` and `Pending_Approval/LinkedIn/` folders exist

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure Credentials

Set environment variables for LinkedIn credentials:

```bash
export LINKEDIN_USERNAME="your_linkedin_email@example.com"
export LINKEDIN_PASSWORD="your_linkedin_password"
export VAULT_PATH="./AI_Employee_Vault"
```

## Configuration

Key environment variables:
- `LINKEDIN_USERNAME`: LinkedIn account email
- `LINKEDIN_PASSWORD`: LinkedIn account password
- `VAULT_PATH`: Path to the AI Employee Vault (default: `./AI_Employee_Vault`)
- `DEV_MODE`: Set to `true` to simulate actions instead of performing them (default: `false`)

## Tools

### `draft_post`

Generate a LinkedIn post draft based on business context. **DRAFT ONLY** - requires approval before posting.

**Parameters**:
- `topic`: Main topic for the post
- `context`: Additional context or requirements
- `hashtags`: Hashtags to include (optional)
- `include_signature`: Whether to include signature (default: true)

**Example**:
```json
{
  "topic": "AI Automation",
  "context": "Share recent achievements in business automation",
  "hashtags": ["AI", "Automation", "Business"],
  "include_signature": true
}
```

### `schedule_post`

Schedule a LinkedIn post for later publication. **REQUIRES APPROVAL** - an approval file must be present in the `Approved/LinkedIn/` folder.

**Parameters**:
- `content`: The post content
- `scheduled_time`: ISO 8601 datetime for scheduling
- `visibility`: Visibility setting (PUBLIC or CONNECTIONS, default: PUBLIC)

### `get_analytics`

Get LinkedIn account analytics and performance metrics.

**Parameters**: None

### `reply_to_comment`

Draft a reply to a comment on a LinkedIn post. **DRAFT ONLY** - requires approval.

**Parameters**:
- `post_url`: URL of the post
- `comment_text`: Reply text
- `context`: Context for the reply

### `get_leads`

Get potential leads and connection requests from LinkedIn.

**Parameters**: None

## Safety Controls

### Approval Requirements

- **Draft Creation**: No approval required (creates pending file)
- **Post Scheduling**: Approval file required in `Approved/LinkedIn/` folder
- **Comment Replies**: Approval file required in `Approved/LinkedIn/` folder
- **Analytics**: No approval required

### Rate Limiting

- **Posts**: Maximum 5 per day
- **Comments**: Maximum 20 per day

### Content Filtering

- Business-only content (rejects personal topics)
- Context-aware generation based on business goals
- Professional tone enforcement

### Dry Run Mode

Set `DEV_MODE=true` to simulate actions instead of performing them. Useful for testing and development.

## Approval Process

To schedule a post or reply to comments, you must create an approval file:

1. The system creates a draft and saves it as a pending action in `Pending_Approval/LinkedIn/`
2. A human reviews the draft and moves it to `Approved/LinkedIn/` if acceptable
3. The MCP server checks for this approval before taking public action
4. After successful action, the approval file is automatically removed

## Business Hours Restrictions

The server operates only during business hours (9 AM - 6 PM local time by default). Actions outside these hours are scheduled for the next business day.

## Troubleshooting

### Authentication Issues

If you encounter authentication errors:
1. Verify username and password are correct
2. Make sure your LinkedIn account is not restricted
3. Check that 2FA is not required (if it is, you'll need to handle that separately)

### Rate Limiting

If rate limits are reached, the server will indicate when limits reset.

### Approval File Issues

Make sure approval files contain the exact content that was approved.

### Browser Automation Issues

- LinkedIn may detect automation; the server includes stealth measures
- If login fails repeatedly, try manual login in a browser first to clear any blocks

## Security

- Credentials are stored in environment variables (not code)
- Session persistence with secure token storage
- Approval mechanisms ensure human oversight
- Rate limiting prevents API abuse
- Content filtering enforces appropriate topics

## Development

```bash
# Install dependencies
pip install -r requirements.txt
playwright install chromium

# Run the server
python server.py
```