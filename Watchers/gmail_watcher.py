"""
HamzAI Gmail Sentinel
Standardized Gmail watcher for HamzAI.
"""

import pickle
import base64
import re
import yaml
from email.message import EmailMessage
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from Core.config import Config
from .base_watcher import BaseWatcher

class GmailWatcher(BaseWatcher):
    """
    Gmail Sentinel for HamzAI.
    Monitors for unread/important emails and emits detection events.
    """
    def __init__(self):
        super().__init__(name="gmail", interval=Config.CHECK_INTERVAL_GMAIL)
        self.credentials_path = Config.CONFIG / "gmail_credentials.json"
        self.token_path = Config.CONFIG / "gmail_token.pickle"
        self.scopes = ['https://www.googleapis.com/auth/gmail.readonly']
        self.service = self._authenticate()

    def _authenticate(self):
        """Standard OAuth2 authentication with improved error handling."""
        creds = None
        if self.token_path.exists():
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)

        if not creds or not creds.valid:
            if creds and creds.expired:
                try:
                    # Try to refresh the token
                    if creds.refresh_token:
                        creds.refresh(Request())
                    else:
                        # If no refresh token, credentials are completely invalid
                        creds = None
                except Exception as e:
                    self.logger.warning(f"Could not refresh credentials: {e}")
                    # Credentials are invalid, set to None to force re-authentication
                    creds = None

            # If creds is still not valid (either was None or refresh failed), get new credentials
            if not creds or not creds.valid:
                if not self.credentials_path.exists():
                    self.logger.error(f"Credentials file not found: {self.credentials_path}")
                    raise FileNotFoundError(f"Gmail credentials file not found: {self.credentials_path}")

                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.credentials_path), self.scopes
                )
                creds = flow.run_local_server(port=0)

            # Save the credentials for the next run
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)

        return build('gmail', 'v1', credentials=creds)

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Fetch unread/important messages."""
        try:
            results = self.service.users().messages().list(
                userId='me', q='is:unread is:important', maxResults=10
            ).execute()
            
            messages = results.get('messages', [])
            detailed_items = []
            
            for m in messages:
                msg = self.service.users().messages().get(
                    userId='me', id=m['id'], format='full'
                ).execute()
                
                headers = {h['name']: h['value'] for h in msg['payload']['headers']}
                
                detailed_items.append({
                    "id": m['id'],
                    "subject": headers.get('Subject', 'No Subject'),
                    "from": headers.get('From', 'Unknown'),
                    "snippet": msg.get('snippet', ''),
                    "metadata": {
                        "thread_id": msg.get('threadId'),
                        "labels": msg.get('labelIds', [])
                    }
                })
            return detailed_items
        except Exception as e:
            self.logger.error(f"Gmail check failed: {e}")
            return []

    def process_approved(self):
        """Send emails that the human has moved to Approved/Email/"""
        approved_dir = Config.VAULT_PATH / "Approved" / "Email"
        if not approved_dir.exists(): return

        for md_file in approved_dir.glob("*.md"):
            if md_file.name.lower() == "readme.md": continue
            try:
                content = md_file.read_text('utf-8')

                # First, try to parse with frontmatter (for files created by Gmail responder skill)
                to_email = ""
                subject = ""
                body = ""

                # Look for YAML frontmatter
                lines = content.split('\n')
                frontmatter_start = -1
                frontmatter_end = -1

                for i, line in enumerate(lines):
                    if line.strip() == '---':
                        if frontmatter_start == -1:
                            frontmatter_start = i
                        elif frontmatter_end == -1:
                            frontmatter_end = i
                            break

                # If frontmatter exists, parse it
                if frontmatter_start != -1 and frontmatter_end != -1:
                    frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]
                    for line in frontmatter_lines:
                        if ':' in line and line.strip():
                            key, value = line.split(':', 1)
                            key = key.strip().lower()
                            value = value.strip().strip('"').strip("'")
                            if key == 'to':
                                to_email = value
                            elif key == 'subject':
                                subject = value

                # If frontmatter parsing didn't find to_email or subject, try the old format
                if not to_email or not subject:
                    # Reset and try old format parsing
                    to_email = ""
                    subject = ""
                    body_start = 0

                    for i, line in enumerate(lines):
                        if line.startswith("To:") or line.startswith("**To:**"):
                            to_email = line.replace("To:", "").replace("**To:**", "").strip()
                        elif line.startswith("Subject:") or line.startswith("**Subject:**"):
                            subject = line.replace("Subject:", "").replace("**Subject:**", "").strip()
                        elif line == "---" and subject and to_email:
                            body_start = i + 1
                            break

                # Extract body - if frontmatter was used, extract body after frontmatter
                if frontmatter_start != -1 and frontmatter_end != -1:
                    # Look for content after frontmatter and any headers
                    body_found = False
                    body_lines = []
                    in_content_section = False

                    for line in lines[frontmatter_end+1:]:
                        # Skip common headers from the Gmail responder format
                        if line.strip().startswith("# Email Response Approval"):
                            continue
                        elif line.strip().startswith("## To") or line.strip().startswith("## Subject"):
                            continue
                        elif line.strip().startswith("## Original Email Reference"):
                            break  # Stop at references section
                        elif line.strip().startswith("## Content"):
                            in_content_section = True
                            continue
                        elif line.strip().startswith("## ") and in_content_section:
                            # If we're in content and hit another header, stop
                            break
                        elif in_content_section or not line.strip().startswith("## "):
                            if line.strip() and not line.strip().startswith("---"):
                                body_lines.append(line)

                    body = "\n".join(body_lines).strip()

                # If body is still empty, try old method
                if not body:
                    body = "\n".join(lines[body_start:]).strip()
                    if not body and "Body:" in content:
                        body = content.split("Body:")[1].strip()

                if not to_email or not body:
                    self.logger.warning(f"Skipping {md_file.name}: Could not parse 'To:' or email body.")
                    continue
                
                if self.state.get('dry_run', Config.DRY_RUN):
                    self.logger.info(f"[DRY RUN] Would send email to {to_email}: {subject}")
                else:
                    self.logger.info(f"Sending approved email to {to_email}")
                    message = EmailMessage()
                    message.set_content(body)
                    message['To'] = to_email
                    message['From'] = 'me'
                    message['Subject'] = subject

                    encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
                    create_message = {'raw': encoded_message}
                    self.service.users().messages().send(userId="me", body=create_message).execute()
                    self.logger.info("Email sent successfully!")

                # Archive - Robust move with timestamp to avoid WinError 183
                done_dir = Config.VAULT_PATH / "Done" / "Email"
                done_dir.mkdir(parents=True, exist_ok=True)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target_name = f"{md_file.stem}_{timestamp}{md_file.suffix}"
                target_path = done_dir / target_name
                
                try:
                    md_file.rename(target_path)
                except FileExistsError:
                    md_file.replace(target_path)
                    
                self.logger.info(f"Processed and moved {md_file.name} to Done/Email")
            except Exception as e:
                self.logger.error(f"Failed to send approved email {md_file.name}: {e}")

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        """Create structured .md file in the vault."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_subject = re.sub(r'[^\w\s-]', '', item['subject'])[:30].strip()
        filename = f"GMAIL_{timestamp}_{safe_subject}.md"
        
        # Determine domain (basic fallback)
        domain = "Business" if any(x in item['subject'].lower() for x in ['work', 'client', 'project']) else "General"
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "gmail"
subject: "{item['subject']}"
from: "{item['from']}"
domain: "{domain.lower()}"
status: "pending"
---

# Gmail Action: {item['subject']}

**From:** {item['from']}
**Snippet:** {item['snippet']}

## Suggested Actions
- [ ] Review full thread
- [ ] Draft reply using Email Playbook
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

    def run_once(self):
        super().run_once()
        self.process_approved()

if __name__ == "__main__":
    GmailWatcher().run()