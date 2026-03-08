#!/usr/bin/env python3
"""
Email MCP Server – stdio transport for local Claude Desktop / Claude Code
Created: 2026-03-03
"""

import os
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Optional, List, Dict
from pathlib import Path
import base64
import pickle
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# ─── Configuration ────────────────────────────────────────────────
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("email-mcp")

DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes", "on")

# Load your service credentials / endpoints
VAULT_PATH = os.getenv("VAULT_PATH", "AI_Employee_Vault")
GMAIL_CREDENTIALS_PATH = os.getenv("GMAIL_CREDENTIALS", f"{VAULT_PATH}/Config/gmail_credentials.json")
SCOPES = ['https://www.googleapis.com/auth/gmail.send', 'https://www.googleapis.com/auth/gmail.readonly']

logger.info(f"Email MCP Server starting...")
logger.info(f"DRY_RUN: {DRY_RUN}")
logger.info(f"GMAIL_CREDENTIALS_PATH: {GMAIL_CREDENTIALS_PATH}")

# ─── Gmail API Functions ────────────────────────────────────────────────

def authenticate_gmail():
    """Authenticate and return Gmail service object."""
    creds = None

    # Token file stores the user's access and refresh tokens
    token_path = os.path.join(os.path.dirname(GMAIL_CREDENTIALS_PATH), 'gmail_token.pickle')

    # Load existing token if available
    if os.path.exists(token_path):
        with open(token_path, 'rb') as token:
            creds = pickle.load(token)

    # If there are no (valid) credentials available, let the user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                logger.error(f"Token refresh failed: {e}")
                # Delete the old token file and start fresh
                if os.path.exists(token_path):
                    os.remove(token_path)

        if not creds or not creds.valid:
            if not os.path.exists(GMAIL_CREDENTIALS_PATH):
                logger.error(f"Gmail credentials file not found at {GMAIL_CREDENTIALS_PATH}")
                logger.error("Please set up Gmail API credentials first.")
                return None

            try:
                flow = InstalledAppFlow.from_client_secrets_file(
                    GMAIL_CREDENTIALS_PATH, SCOPES)
                creds = flow.run_local_server(port=0)

                # Save the credentials for the next run
                with open(token_path, 'wb') as token:
                    pickle.dump(creds, token)

            except Exception as e:
                logger.error(f"Authentication failed: {e}")
                return None

    try:
        service = build('gmail', 'v1', credentials=creds)
        return service
    except Exception as e:
        logger.error(f"Failed to build Gmail service: {e}")
        return None

# ─── MCP Server ───────────────────────────────────────────────────
mcp = FastMCP(
    name="Email MCP",
    json_response=True
)

# ─── Helper Functions ─────────────────────────────────────────────

def create_approval_file(action_type: str, content: str, filename_prefix: str = "EMAIL") -> str:
    """Create a Pending_Approval file for HITL workflow"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{VAULT_PATH}/Pending_Approval/Email/{filename_prefix}_{timestamp}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    logger.info(f"Created approval file: {filename}")
    return filename


def check_email_approval(subject: str, recipients: List[str]) -> Dict[str, Any]:
    """Check if approval exists for sending an email"""
    approved_dir = Path(f"{VAULT_PATH}/Approved/Email/")

    if not approved_dir.exists():
        return {"approved": False}

    for file_path in approved_dir.glob("*.md"):
        try:
            content = file_path.read_text(encoding='utf-8')
            # Check if this approval matches our email (by subject and recipients)
            if subject in content and any(recipient in content for recipient in recipients):
                return {"approved": True, "approval_file": str(file_path)}
        except Exception as e:
            logger.error(f"Error checking approval file {file_path}: {e}")

    return {"approved": False}


def send_gmail(service, to: List[str], subject: str, body: str, cc: Optional[List[str]] = None,
               bcc: Optional[List[str]] = None, is_html: bool = False) -> Dict[str, Any]:
    """Send email via Gmail API"""
    if DRY_RUN:
        logger.info(f"[DRY_RUN] Would send email to: {to}, subject: {subject}")
        return {
            "success": True,
            "message_id": "dry_run_id",
            "message": "Email sent successfully (DRY_RUN mode)"
        }

    try:
        # Create message
        message = {
            'raw': create_email_message(to, subject, body, cc, bcc, is_html)
        }

        # Send the email
        sent_message = service.users().messages().send(userId="me", body=message).execute()

        logger.info(f"Email sent successfully with ID: {sent_message['id']}")
        return {
            "success": True,
            "message_id": sent_message['id'],
            "message": "Email sent successfully"
        }
    except HttpError as error:
        logger.error(f"An HTTP error occurred: {error}")
        return {
            "success": False,
            "error": f"HTTP error: {str(error)}"
        }
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return {
            "success": False,
            "error": str(e)
        }


def create_email_message(to: List[str], subject: str, body: str, cc: Optional[List[str]] = None,
                        bcc: Optional[List[str]] = None, is_html: bool = False) -> str:
    """Create an email message in the correct format for Gmail API"""
    import email.mime.text
    import email.mime.multipart

    msg = email.mime.multipart.MIMEMultipart()

    # Add recipients
    msg['To'] = ', '.join(to)
    msg['Subject'] = subject

    if cc:
        msg['Cc'] = ', '.join(cc)
    if bcc:
        # BCC is not added to headers since it shouldn't be visible to recipients
        pass

    # Add body
    mime_type = 'html' if is_html else 'plain'
    msg.attach(email.mime.text.MIMEText(body, mime_type))

    # Encode the message
    raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode('utf-8')
    return raw_message


def search_gmail(service, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """Search emails using Gmail API"""
    if DRY_RUN:
        logger.info(f"[DRY_RUN] Would search emails with query: {query}")
        return []

    try:
        # Call the Gmail API
        results = service.users().messages().list(
            userId='me',
            q=query,
            maxResults=max_results
        ).execute()

        messages = results.get('messages', [])
        emails = []

        for message in messages:
            msg = service.users().messages().get(userId='me', id=message['id']).execute()

            # Extract email headers and payload
            headers = msg.get('payload', {}).get('headers', [])
            body = extract_body_from_message(msg)

            # Extract header values
            subject = next((header['value'] for header in headers if header['name'].lower() == 'subject'), '')
            sender = next((header['value'] for header in headers if header['name'].lower() == 'from'), '')
            recipient = next((header['value'] for header in headers if header['name'].lower() == 'to'), '')
            date = next((header['value'] for header in headers if header['name'].lower() == 'date'), '')

            email_data = {
                "id": msg['id'],
                "threadId": msg.get('threadId', ''),
                "subject": subject,
                "from": sender,
                "to": recipient,
                "date": date,
                "body": body
            }

            emails.append(email_data)

        logger.info(f"Searched emails, found {len(emails)} results")
        return emails
    except HttpError as error:
        logger.error(f"An HTTP error occurred: {error}")
        return []
    except Exception as e:
        logger.error(f"Failed to search emails: {e}")
        return []


def extract_body_from_message(message):
    """Extract body from Gmail message"""
    payload = message.get('payload', {})
    parts = payload.get('parts', [])

    # If the message has no parts, it might be a simple text message
    if not parts:
        body_data = payload.get('body', {}).get('data', '')
        if body_data:
            import base64
            decoded_body = base64.urlsafe_b64decode(body_data.encode('ASCII')).decode('utf-8')
            return decoded_body
        return ''

    # Look for the text/plain part
    for part in parts:
        if part.get('mimeType') == 'text/plain':
            body_data = part.get('body', {}).get('data', '')
            if body_data:
                import base64
                decoded_body = base64.urlsafe_b64decode(body_data.encode('ASCII')).decode('utf-8')
                return decoded_body
        elif part.get('mimeType') == 'multipart/alternative':
            # Handle multipart/alternative by checking its parts
            sub_parts = part.get('parts', [])
            for sub_part in sub_parts:
                if sub_part.get('mimeType') == 'text/plain':
                    body_data = sub_part.get('body', {}).get('data', '')
                    if body_data:
                        import base64
                        decoded_body = base64.urlsafe_b64decode(body_data.encode('ASCII')).decode('utf-8')
                        return decoded_body

    return ''


# ─── Tools ────────────────────────────────────────────────────────

@mcp.tool()
def draft_email(
    to: str,
    subject: str,
    body: str,
    cc: Optional[str] = None,
    bcc: Optional[str] = None,
    is_html: bool = False
) -> str:
    """
    Draft an email (does not require approval).

    Args:
        to: Recipient email address (comma-separated for multiple)
        subject: Email subject
        body: Email body content
        cc: CC recipients (comma-separated)
        bcc: BCC recipients (comma-separated)
        is_html: Whether body is HTML format

    Returns:
        JSON status with draft info
    """
    logger.info(f"draft_email: to={to}, subject={subject}")

    # Parse recipients
    to_list = [addr.strip() for addr in to.split(",") if addr.strip()]
    cc_list = [addr.strip() for addr in cc.split(",")] if cc else []
    bcc_list = [addr.strip() for addr in bcc.split(",")] if bcc else []

    # Authenticate with Gmail
    service = authenticate_gmail()
    if not service:
        return json.dumps({
            "success": False,
            "error": "Failed to authenticate with Gmail"
        })

    if DRY_RUN:
        logger.info(f"[DRY_RUN] Would create draft email to: {to_list}, subject: {subject}")
        result = {
            "success": True,
            "message": f"Draft would be created for {len(to_list)} recipients",
            "recipients": to_list,
            "subject": subject
        }
        return json.dumps(result, default=str)

    try:
        # Create draft message
        message = {
            'raw': create_email_message(to_list, subject, body, cc_list, bcc_list, is_html)
        }

        # Create draft
        draft = service.users().drafts().create(userId="me", body={'message': message}).execute()

        logger.info(f"Draft created with ID: {draft['id']}")
        result = {
            "success": True,
            "message": f"Draft created for {len(to_list)} recipients",
            "recipients": to_list,
            "subject": subject,
            "draft_id": draft['id']
        }

        return json.dumps(result, default=str)
    except Exception as e:
        logger.error(f"Failed to create draft: {e}")
        return json.dumps({
            "success": False,
            "error": str(e)
        })


@mcp.tool()
def send_email(
    to: str,
    subject: str,
    body: str,
    cc: Optional[str] = None,
    bcc: Optional[str] = None,
    is_html: bool = False
) -> str:
    """
    Send an email via Gmail API. Requires approval file in Pending_Approval/Email/.
    Creates approval file first if none exists.

    Args:
        to: Recipient email address (comma-separated for multiple)
        subject: Email subject
        body: Email body content
        cc: CC recipients (comma-separated)
        bcc: BCC recipients (comma-separated)
        is_html: Whether body is HTML format

    Returns:
        JSON status with send result
    """
    logger.info(f"send_email: to={to}, subject={subject}")

    # Parse recipients
    to_list = [addr.strip() for addr in to.split(",") if addr.strip()]
    cc_list = [addr.strip() for addr in cc.split(",")] if cc else []
    bcc_list = [addr.strip() for addr in bcc.split(",")] if bcc else []

    # Check for approval
    approval = check_email_approval(subject, to_list)
    if not approval["approved"]:
        # Create approval file for HITL
        recipients_str = ", ".join(to_list)
        cc_str = ", ".join(cc_list) if cc_list else "None"
        bcc_str = ", ".join(bcc_list) if bcc_list else "None"

        approval_content = f"""---
action: email_send
status: pending_approval
to: {recipients_str}
subject: {subject}
created: {datetime.now().isoformat()}
---

# Email Approval Request

## Email Details
- **To**: {recipients_str}
- **CC**: {cc_str}
- **BCC**: {bcc_str}
- **Subject**: {subject}

## Content Preview
{body[:200]}...

## Action Required

### To Approve (Send Email)
Move this file to: `/Approved/Email/`

### To Reject
Move this file to: `/Rejected/Email/`

---
*Generated by AI Employee | Approved by Rao Hamza*
"""

        approval_file = create_approval_file("send_email", approval_content, f"EMAIL_{int(time.time())}")

        result = {
            "success": False,
            "requires_approval": True,
            "approval_file": approval_file,
            "message": f"Email approval required. Approval file created: {approval_file}"
        }

        logger.info(f"Approval required, created file: {approval_file}")
        return json.dumps(result, default=str)

    # Authenticate with Gmail
    service = authenticate_gmail()
    if not service:
        return json.dumps({
            "success": False,
            "error": "Failed to authenticate with Gmail"
        })

    # Send the email
    result = send_gmail(service, to_list, subject, body, cc_list, bcc_list, is_html)

    # Remove approval file after sending
    if approval.get("approval_file"):
        try:
            Path(approval["approval_file"]).unlink()
            logger.info(f"Removed approval file after sending: {approval['approval_file']}")
        except Exception as e:
            logger.error(f"Failed to remove approval file: {e}")

    return json.dumps(result, default=str)


@mcp.tool()
def search_emails_mcp(query: str, max_results: int = 10) -> str:
    """
    Search emails using Gmail API.

    Args:
        query: Search query string
        max_results: Maximum number of results to return

    Returns:
        JSON list of matching emails
    """
    logger.info(f"search_emails: query={query}, max_results={max_results}")

    # Authenticate with Gmail
    service = authenticate_gmail()
    if not service:
        return json.dumps({
            "success": False,
            "error": "Failed to authenticate with Gmail"
        })

    emails = search_gmail(service, query, max_results)

    result = {
        "success": True,
        "emails": emails,
        "count": len(emails)
    }

    return json.dumps(result, default=str)


@mcp.tool()
def get_recent_emails(count: int = 10) -> str:
    """
    Get recent emails from inbox using Gmail API.

    Args:
        count: Number of recent emails to retrieve

    Returns:
        JSON list of recent emails
    """
    logger.info(f"get_recent_emails: count={count}")

    # Authenticate with Gmail
    service = authenticate_gmail()
    if not service:
        return json.dumps({
            "success": False,
            "error": "Failed to authenticate with Gmail"
        })

    emails = search_gmail(service, "after:1w", count)  # Get emails from the last week

    result = {
        "success": True,
        "emails": emails,
        "count": len(emails)
    }

    return json.dumps(result, default=str)


# ─── Resources (optional) ─────────────────────────────────────────

# @mcp.resource("resource://{something}/{id}")
# def get_something(id: str) -> dict:
#     ...

# ─── Main ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    logger.info(f"Starting {mcp.name} – DRY_RUN = {DRY_RUN}")
    try:
        mcp.run()           # ← stdio is the default transport
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    except Exception as e:
        logger.exception("Fatal error in MCP server")
        raise
