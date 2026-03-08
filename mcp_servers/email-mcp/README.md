# Email MCP Server

Model Context Protocol server for email automation with comprehensive safety controls. This server enables the Atlas Digital FTE to draft, search, and send emails through Gmail API while maintaining strict human-in-the-loop approval requirements for sensitive operations.

## Features

- **Draft Creation**: Create email drafts in Gmail without approval
- **Safe Email Sending**: Send emails only after explicit approval file is present
- **Email Search**: Search through existing emails using Gmail API
- **Recent Emails**: Retrieve recent emails from inbox
- **Safety Controls**: Multiple layers of approval and verification
- **DRY_RUN Mode**: Safe development mode that logs instead of sending
- **OAuth2 Authentication**: Secure Gmail API integration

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
pip install -r requirements.txt
```

### 2. Configure Credentials

1. Create a Google Cloud Console project and enable the Gmail API
2. Create OAuth2 credentials (Desktop application)
3. Download the credentials file as `gmail_credentials.json`
4. Place in the vault config directory: `./AI_Employee_Vault/Config/gmail_credentials.json`

### 3. First-time Authentication

The first time you run the server, you'll need to authenticate with your Gmail account. The OAuth2 flow will open in your browser and save the access token for future use.

## Configuration

Copy the example environment file and adjust as needed:

```bash
cp .env.example .env
```

Key environment variables:
- `VAULT_PATH`: Path to the AI Employee Vault (default: `AI_Employee_Vault`)
- `GMAIL_CREDENTIALS`: Path to Gmail credentials file (default: `${VAULT_PATH}/Config/gmail_credentials.json`)
- `DRY_RUN`: Set to `true` to log emails instead of sending them (default: `false`)

## Tools

### `draft_email`

Create a draft email in Gmail without requiring approval.

**Parameters**:
- `to`: Recipient email addresses (comma-separated string)
- `subject`: Email subject
- `body`: Email body content
- `cc`: CC recipients (comma-separated string, optional)
- `bcc`: BCC recipients (comma-separated string, optional)
- `html`: Whether to treat body as HTML (optional, default: false)

**Example**:
```json
{
  "to": "recipient@example.com",
  "subject": "Meeting Tomorrow",
  "body": "Hi, just confirming our meeting scheduled for tomorrow at 10am.",
  "cc": "cc@example.com"
}
```

### `send_email`

Send an email via Gmail API. **REQUIRES APPROVAL** - an approval file must be present in the `Approved/Email/` folder.

**Parameters**: Same as `draft_email`

**Safety**: This tool checks for an approval file in `${VAULT_PATH}/Approved/Email/` that contains the email subject and recipients before sending.

### `search_emails_mcp`

Search emails using Gmail API.

**Parameters**:
- `query`: Gmail search query (e.g., "from:john@example.com subject:meeting")
- `maxResults`: Maximum number of results to return (default: 10)

### `get_recent_emails`

Get recent emails from inbox using Gmail API.

**Parameters**:
- `count`: Number of recent emails to retrieve (default: 10)

## Safety Controls

### Approval Requirements

- **Draft Creation**: No approval required
- **Email Sending**: Approval file required in `Approved/Email/` folder
- **Other Operations**: No approval required

### DRY_RUN Mode

Set `DRY_RUN=true` to log emails instead of sending them. Useful for testing and development.

## Approval Process

To send an email, you must first create an approval file in the `Approved/Email/` folder:

1. The system creates a pending approval file in `Pending_Approval/Email/`
2. A human reviews the draft and moves the file to `Approved/Email/`
3. The approval file should contain the email subject and recipient information
4. The MCP server checks for this approval before sending
5. After sending, the approval file is automatically removed

## Troubleshooting

### Authentication Issues

If you encounter authentication errors:
1. Verify your email credentials in the `.env` file
2. Check that SMTP/IMAP is enabled for your email provider
3. Ensure your app password or access token is correct

### Approval File Issues

Make sure approval files contain the correct subject and recipient information that matches the email being sent.

## Security

- All email operations are logged for audit purposes
- Approval mechanisms ensure human oversight
- DRY_RUN mode prevents accidental sending during development

## Running the Server

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python server.py
```