import time
import json
import logging
import pickle
import os
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone
from base_watcher import BaseWatcher, WatcherItem, HealthMonitor
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.exceptions import RefreshError
import hashlib


class GmailWatcher(BaseWatcher):
    """Gmail API watcher with OAuth2 authentication and state management"""

    def __init__(self, config: Dict[str, Any], vault_path: str = "./AI_Employee_Vault"):
        # Set default values if not provided in config
        if 'interval' not in config:
            config['interval'] = 120  # 2 minutes
        if 'query' not in config:
            config['query'] = 'is:unread is:important'
        if 'credentials_path' not in config:
            config['credentials_path'] = './Config/gmail_credentials.json'
        if 'token_path' not in config:
            config['token_path'] = './Config/gmail_token.pickle'

        super().__init__(config, vault_path)
        self.credentials_path = Path(self.config.get('credentials_path', './Config/gmail_credentials.json'))
        self.token_path = Path(self.config.get('token_path', './Config/gmail_token.pickle'))
        self.gmail_query = self.config.get('query', 'is:unread is:important')
        self.max_results = self.config.get('max_results', 10)
        self.scopes = ['https://www.googleapis.com/auth/gmail.readonly']
        self.service = None
        self.domain_classifier = None  # Will be set by orchestrator

    def authenticate(self):
        """Authenticate with Gmail API using OAuth2"""
        try:
            # Check if token file exists and load it
            if self.token_path.exists():
                with open(self.token_path, 'rb') as token:
                    credentials = pickle.load(token)

                # Refresh credentials if needed
                if credentials and credentials.expired and credentials.refresh_token:
                    try:
                        credentials.refresh(Request())
                        # Save the refreshed token
                        with open(self.token_path, 'wb') as token:
                            pickle.dump(credentials, token)
                    except RefreshError:
                        self.logger.error("Token refresh failed, need to re-authenticate")
                        credentials = None

                self.service = build('gmail', 'v1', credentials=credentials)
                return True

        except Exception as e:
            self.logger.warning(f"Could not load existing credentials: {e}")

        # If no valid credentials, run the OAuth flow
        try:
            if not self.credentials_path.exists():
                self.logger.error(f"Credentials file not found: {self.credentials_path}")
                self.logger.error("Please follow Gmail API setup instructions to create credentials")
                return False

            flow = InstalledAppFlow.from_client_secrets_file(
                str(self.credentials_path),
                self.scopes
            )
            credentials = flow.run_local_server(port=0)

            # Save the credentials for next run
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_path, 'wb') as token:
                pickle.dump(credentials, token)

            self.service = build('gmail', 'v1', credentials=credentials)
            return True

        except Exception as e:
            self.logger.error(f"Authentication failed: {e}")
            return False

    def get_messages(self) -> List[Dict[str, Any]]:
        """Retrieve messages from Gmail based on query"""
        try:
            if not self.service:
                if not self.authenticate():
                    return []

            # Get message IDs
            results = self.service.users().messages().list(
                userId='me',
                q=self.gmail_query,
                maxResults=self.max_results
            ).execute()

            messages = results.get('messages', [])
            detailed_messages = []

            for msg in messages:
                try:
                    # Get detailed message info
                    message = self.service.users().messages().get(
                        userId='me',
                        id=msg['id'],
                        format='full'
                    ).execute()

                    detailed_messages.append(message)
                except Exception as e:
                    self.logger.warning(f"Could not retrieve message {msg['id']}: {e}")

            return detailed_messages

        except Exception as e:
            self.logger.error(f"Error retrieving messages: {e}")
            return []

    def extract_message_data(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Extract relevant data from Gmail message"""
        headers = {header['name']: header['value'] for header in message['payload'].get('headers', [])}

        # Extract body content
        body = ""
        if 'parts' in message['payload']:
            for part in message['payload']['parts']:
                if part['mimeType'] == 'text/plain':
                    import base64
                    body_data = part['body'].get('data', '')
                    if body_data:
                        body = base64.urlsafe_b64decode(body_data).decode('utf-8')
                        break
                elif part['mimeType'] == 'text/html':
                    import base64
                    body_data = part['body'].get('data', '')
                    if body_data:
                        html_body = base64.urlsafe_b64decode(body_data).decode('utf-8')
                        # Simple HTML to text conversion
                        import re
                        body = re.sub('<[^<]+?>', '', html_body)
                        break
        else:
            # Single part message
            import base64
            body_data = message['payload'].get('body', {}).get('data', '')
            if body_data:
                body = base64.urlsafe_b64decode(body_data).decode('utf-8')

        # Extract timestamp
        timestamp = datetime.fromtimestamp(int(message['internalDate']) / 1000, tz=timezone.utc)

        return {
            'id': message['id'],
            'thread_id': message.get('threadId', ''),
            'sender': headers.get('From', ''),
            'subject': headers.get('Subject', ''),
            'date': headers.get('Date', ''),
            'body': body[:5000],  # Limit body size
            'size': message.get('sizeEstimate', 0),
            'labels': message.get('labelIds', []),
            'snippet': message.get('snippet', ''),
            'timestamp': timestamp.isoformat()
        }

    def check(self) -> List[WatcherItem]:
        """Check for new emails and return WatcherItems"""
        if not self.service:
            if not self.authenticate():
                return []

        try:
            messages = self.get_messages()
            watcher_items = []

            for msg in messages:
                # Extract message data
                msg_data = self.extract_message_data(msg)

                # Create a unique ID for this email
                unique_id = f"GMAIL_{msg_data['id']}"

                # Create WatcherItem
                item = WatcherItem(
                    id=unique_id,
                    source="gmail",
                    content={
                        "subject": msg_data['subject'],
                        "from": msg_data['sender'],
                        "date": msg_data['date'],
                        "body": msg_data['body'],
                        "snippet": msg_data['snippet'],
                        "thread_id": msg_data['thread_id'],
                        "size": msg_data['size'],
                        "labels": msg_data['labels']
                    },
                    timestamp=datetime.fromisoformat(msg_data['timestamp'].replace('Z', '+00:00')).timestamp(),
                    metadata={
                        "gmail_id": msg_data['id'],
                        "thread_id": msg_data['thread_id'],
                        "sender": msg_data['sender'],
                        "subject": msg_data['subject'],
                        "size_bytes": msg_data['size'],
                        "labels": msg_data['labels']
                    }
                )

                # Only add if not already processed
                if not self.is_duplicate(item):
                    watcher_items.append(item)

            self.state["last_check"] = time.time()
            return watcher_items

        except Exception as e:
            self.logger.error(f"Error checking Gmail: {e}")
            self.handle_error(e)
            return []

    def _create_action_item(self, item: WatcherItem, vault_path: Path):
        """Create an action item file in the appropriate domain folder"""
        try:
            # Use domain classifier to determine domain
            domain = "general"
            confidence = 0.5

            if self.domain_classifier:
                try:
                    domain, confidence = self.domain_classifier.classify_content(
                        item.content["body"],
                        item.metadata
                    )
                except Exception as e:
                    self.logger.warning(f"Domain classifier error: {e}")
            else:
                # Fallback classification based on sender and subject
                content_str = (item.content["subject"] + " " + item.content["body"]).lower()

                personal_indicators = ["family", "personal", "home", "health", "medical", "private"]
                business_indicators = ["client", "business", "company", "work", "project", "revenue", "sales", "customer"]

                personal_score = sum(1 for indicator in personal_indicators if indicator in content_str)
                business_score = sum(1 for indicator in business_indicators if indicator in content_str)

                if personal_score > business_score and personal_score > 0:
                    domain = "personal"
                    confidence = min(0.7 + (personal_score * 0.1), 0.95)
                elif business_score > personal_score and business_score > 0:
                    domain = "business"
                    confidence = min(0.7 + (business_score * 0.1), 0.95)

            # Update item with domain
            item.domain = domain

            # Determine target folder based on domain
            if domain == "personal":
                target_folder = vault_path / "Needs_Action" / "Personal"
            elif domain == "business":
                target_folder = vault_path / "Needs_Action" / "Business"
            else:
                target_folder = vault_path / "Needs_Action" / "General"

            target_folder.mkdir(parents=True, exist_ok=True)

            # Create filename with timestamp and source
            timestamp = datetime.fromtimestamp(item.timestamp).strftime("%Y%m%d_%H%M%S")
            action_filename = f"GMAIL_{timestamp}_{item.id[:12]}.md"
            action_filepath = target_folder / action_filename

            # Create action item content with YAML frontmatter
            action_content = f"""---
action_id: "{item.id}"
source: "gmail"
email_from: "{item.content['from']}"
email_subject: "{item.content['subject']}"
email_date: "{item.content['date']}"
domain: "{domain}"
confidence: {confidence:.2f}
created: "{datetime.fromtimestamp(item.timestamp).isoformat()}"
status: "pending"
priority: "normal"
gmail_id: "{item.metadata['gmail_id']}"
thread_id: "{item.metadata['thread_id']}"
---

# Gmail Action Required: {item.content['subject']}

## Email Details
- **From:** {item.content['from']}
- **Subject:** {item.content['subject']}
- **Date:** {item.content['date']}
- **Domain:** {domain} (confidence: {confidence:.2f})
- **Gmail ID:** {item.metadata['gmail_id']}
- **Thread ID:** {item.metadata['thread_id']}

## Email Content Preview
{item.content['body'][:1000] + "..." if len(item.content['body']) > 1000 else item.content['body']}

## Suggested Actions
- [ ] Review email content
- [ ] Determine appropriate response
- [ ] Draft reply if needed (via Email MCP)
- [ ] Mark as complete when handled

## Labels
{', '.join(item.content['labels'])}

---
*Generated by Atlas Gmail Watcher on {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}*
"""

            with open(action_filepath, 'w', encoding='utf-8') as f:
                f.write(action_content)

            self.logger.info(f"Created Gmail action item: {action_filepath} (domain: {domain})")

        except Exception as e:
            self.logger.error(f"Error creating action item for {item.id}: {e}")

    def process_item(self, item: WatcherItem):
        """Process a detected Gmail item"""
        try:
            vault_path = Path(self.vault_path)

            # Create action item in the appropriate domain folder
            self._create_action_item(item, vault_path)

            # Update dashboard with email detection
            self._update_dashboard(item)

            self.logger.info(f"Processed Gmail item: {item.id} (from: {item.content['from']})")

        except Exception as e:
            self.logger.error(f"Error processing Gmail item {item.id}: {e}")
            self.handle_error(e)

    def _update_dashboard(self, item: WatcherItem):
        """Update the dashboard with Gmail detection status"""
        try:
            dashboard_path = self.vault_path / "Dashboard.md"
            if dashboard_path.exists():
                with open(dashboard_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Update Gmail watcher status
                import re
                pattern = r"(### 📧 Gmail Watcher\n- \*\*Status:\*\* ).*"
                content = re.sub(pattern, f"\\g<1>Operational", content)

                # Update last check time
                from datetime import datetime
                last_check_time = f"- **Last Check:** {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')}Z"

                # Look for the Gmail watcher last check line specifically
                pattern = r"(- \*\*Last Check:\*\* ).*?(?=\n###|\n$)"
                content = re.sub(pattern, last_check_time, content, count=1, flags=re.DOTALL)

                with open(dashboard_path, 'w', encoding='utf-8') as f:
                    f.write(content)
        except Exception as e:
            self.logger.warning(f"Could not update dashboard: {e}")

    def run(self):
        """Main execution loop for Gmail watcher"""
        self.logger.info(f"Starting {self.__class__.__name__}")

        if not self.authenticate():
            self.logger.error("Gmail authentication failed, cannot start watcher")
            return

        self.running = True
        interval = self.config.get("interval", 120)

        while self.running and self.health.is_healthy():
            try:
                # Run the check
                self.run_once()

                # Sleep for the configured interval, but check running status periodically
                sleep_time = interval
                sleep_interval = min(5, sleep_time)  # Check every 5 seconds or less

                while sleep_time > 0 and self.running:
                    time.sleep(sleep_interval)
                    sleep_time -= sleep_interval

            except Exception as e:
                self.logger.error(f"Error in Gmail watcher loop: {e}")
                self.handle_error(e)
                time.sleep(min(interval, 60))  # Wait at least 1 minute before retrying

        self.logger.info(f"{self.__class__.__name__} stopped")

    def stop(self):
        """Stop the watcher gracefully"""
        self.running = False
        super().stop()