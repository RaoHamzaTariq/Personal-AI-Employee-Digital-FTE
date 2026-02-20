# Email MCP Server

Model Context Protocol server for email automation with comprehensive safety controls. This server enables the Atlas Digital FTE to draft, search, and send emails through Gmail while maintaining strict human-in-the-loop approval requirements for sensitive operations.

## Features

- **Draft Creation**: Create email drafts in Gmail without approval
- **Safe Email Sending**: Send emails only after explicit approval file is present
- **Email Search**: Search through existing emails using Gmail query syntax
- **Thread Retrieval**: Get complete conversation threads
- **Label Management**: Apply labels to emails
- **Rate Limiting**: Enforce email sending limits (10/hour, 50/day)
- **Safety Controls**: Multiple layers of approval and verification

## Prerequisites

1. **Gmail API Credentials**:
   - Enable Gmail API in Google Cloud Console
   - Create OAuth2 credentials (Desktop application type)
   - Download credentials JSON file as `gmail_credentials.json`

2. **Vault Setup**:
   - Configure the AI Employee Vault with required folder structure
   - Ensure `Approved/Email/` folder exists for approval files

## Setup

### 1. Install Dependencies

```bash
npm install
npm run build
```

### 2. Configure Credentials

1. Create a Google Cloud Console project and enable the Gmail API
2. Create OAuth2 credentials (Desktop application)
3. Download the credentials file as `gmail_credentials.json`
4. Place in the vault config directory: `./AI_Employee_Vault/Config/gmail_credentials.json`

### 3. First-time Authentication

The first time you run the server, you'll need to authenticate with your Gmail account:

```bash
npm start
```

Follow the OAuth2 flow in your browser. The access token will be saved for future use.

## Configuration

Copy the example environment file and adjust as needed:

```bash
cp .env.example .env
```

Key environment variables:
- `VAULT_PATH`: Path to the AI Employee Vault (default: `./AI_Employee_Vault`)
- `GMAIL_CREDENTIALS`: Path to Gmail credentials file
- `DEV_MODE`: Set to `true` to log emails instead of sending them (default: `false`)

## Tools

### `draft_email`

Create a draft email in Gmail without requiring approval.

**Parameters**:
- `to`: Recipient email (string) or array of recipients
- `subject`: Email subject (max 500 chars)
- `body`: Email body (max 50000 chars)
- `cc`: CC recipient(s) (optional)
- `bcc`: BCC recipient(s) (optional)
- `html`: Whether to treat body as HTML (optional, default: false)

**Example**:
```json
{
  "to": "recipient@example.com",
  "subject": "Meeting Tomorrow",
  "body": "Hi, just confirming our meeting scheduled for tomorrow at 10am.",
  "cc": ["cc@example.com"]
}
```

### `send_email`

Send an email via Gmail. **REQUIRES APPROVAL** - an approval file must be present in the `Approved/Email/` folder.

**Parameters**: Same as `draft_email`

**Safety**: This tool checks for an approval file in `${VAULT_PATH}/Approved/Email/` that contains the email subject and recipients before sending.

### `search_emails`

Search emails using Gmail query syntax.

**Parameters**:
- `query`: Gmail search query (e.g., "from:john@example.com subject:meeting")
- `maxResults`: Maximum number of results (1-100, default: 10)
- `includeSpamTrash`: Include spam and trash in search (default: false)

### `get_thread`

Retrieve a conversation thread by its ID.

**Parameters**:
- `threadId`: Gmail thread ID

### `label_email`

Apply labels to an email message.

**Parameters**:
- `messageId`: Gmail message ID
- `labelIds`: Array of label IDs to apply

## Safety Controls

### Approval Requirements

- **Draft Creation**: No approval required
- **Email Sending**: Approval file required in `Approved/Email/` folder
- **Other Operations**: No approval required

### Rate Limiting

- **Email Sending**: Maximum 10 emails per hour, 50 emails per day
- **Other Operations**: Higher limits applied

### Dry Run Mode

Set `DEV_MODE=true` to log emails instead of sending them. Useful for testing and development.

## Approval Process

To send an email, you must first create an approval file in the `Approved/Email/` folder:

1. The system creates a draft and saves it as a pending action
2. A human reviews the draft and creates an approval file in `Approved/Email/`
3. The approval file should contain the email subject and recipient information
4. The MCP server checks for this approval before sending
5. After sending, the approval file is automatically removed

## Troubleshooting

### Authentication Issues

If you encounter authentication errors:
1. Verify the credentials file path
2. Check that the Gmail API is enabled in Google Cloud Console
3. Regenerate credentials if necessary

### Rate Limiting

If rate limits are reached, the server will indicate when limits reset.

### Approval File Issues

Make sure approval files contain the correct subject and recipient information that matches the email being sent.

## Security

- OAuth2 tokens are stored locally and encrypted
- All email operations are logged for audit purposes
- Approval mechanisms ensure human oversight
- Rate limiting prevents API abuse

## Development

```bash
# Build the project
npm run build

# Run in development mode (watches for changes)
npm run dev

# Run tests
npm test
```