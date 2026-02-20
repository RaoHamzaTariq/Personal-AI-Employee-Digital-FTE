# Watcher Implementation Patterns

## File System Watcher

### Using Watchdog Library
```python
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

class FileSystemWatcher(BaseWatcher):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.watch_path = Path(config["path"])
        self.recursive = config.get("recursive", False)
        self.file_types = config.get("file_types", [".txt", ".pdf", ".docx"])
        self.event_handler = FileHandler(self)
        self.observer = Observer()

    def start_monitoring(self):
        """Start the file system watcher"""
        self.observer.schedule(
            self.event_handler,
            str(self.watch_path),
            recursive=self.recursive
        )
        self.observer.start()

        try:
            while True:
                time.sleep(1)  # Keep the main thread alive
        except KeyboardInterrupt:
            self.observer.stop()
        finally:
            self.observer.join()

    def check(self):
        """Check for new files since last check"""
        # For file system watcher, we primarily use event handlers
        # This method is for periodic checks if needed
        return []

class FileHandler(FileSystemEventHandler):
    def __init__(self, watcher):
        self.watcher = watcher

    def on_created(self, event):
        if not event.is_directory:
            self._process_file(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            # Debounce rapid modifications
            time.sleep(0.5)  # Wait for file to be fully written
            self._process_file(event.src_path)

    def _process_file(self, file_path):
        """Process a newly detected file"""
        path = Path(file_path)

        # Check if file type is one we're monitoring
        if path.suffix.lower() not in self.watcher.file_types:
            return

        # Create unique ID for the file
        file_id = f"FILE_{path.stat().st_mtime}_{path.name.replace('.', '_')}"

        # Check if already processed
        item = WatcherItem(
            id=file_id,
            source="filesystem",
            content={
                "file_path": str(path),
                "file_name": path.name,
                "file_size": path.stat().st_size,
                "file_type": path.suffix,
                "absolute_path": str(path.absolute())
            },
            timestamp=time.time(),
            metadata={
                "detected_at": datetime.now().isoformat(),
                "event_type": "file_created"
            }
        )

        if not self.watcher.is_duplicate(item):
            self.watcher.process_item(item)
            self.watcher.mark_processed(item)
            self.watcher.save_state()
```

## Gmail Watcher

### Using Google API Client
```python
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from email.mime.text import MIMEText
import base64
import json
from datetime import datetime, timedelta

class GmailWatcher(BaseWatcher):
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.credentials_path = config["credentials_path"]
        self.query = config.get("query", "is:unread")
        self.max_results = config.get("max_results", 100)
        self.service = None
        self.authenticate()

    def authenticate(self):
        """Authenticate with Gmail API"""
        creds = None

        # Load existing credentials
        if Path(self.credentials_path).exists():
            creds = Credentials.from_authorized_user_file(self.credentials_path, self.SCOPES)

        # If no valid credentials, get new ones
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    'credentials.json', self.SCOPES)
                creds = flow.run_local_server(port=0)

            # Save credentials for next run
            with open(self.credentials_path, 'w') as token:
                token.write(creds.to_json())

        self.service = build('gmail', 'v1', credentials=creds)

    def check(self):
        """Check for new emails"""
        try:
            # Query for messages
            results = self.service.users().messages().list(
                userId='me',
                q=self.query,
                maxResults=self.max_results
            ).execute()

            messages = results.get('messages', [])
            new_items = []

            for msg in messages:
                # Get message details
                message = self.service.users().messages().get(
                    userId='me',
                    id=msg['id']
                ).execute()

                # Extract email data
                email_data = self._extract_email_data(message)

                # Create unique ID
                email_id = f"EMAIL_{email_data['timestamp']}_{msg['id'][:8]}"

                item = WatcherItem(
                    id=email_id,
                    source="gmail",
                    content=email_data,
                    timestamp=email_data['timestamp'],
                    metadata={
                        "gmail_message_id": msg['id'],
                        "gmail_thread_id": message.get('threadId', ''),
                        "labels": [label['name'] for label in message.get('labelIds', [])]
                    }
                )

                if not self.is_duplicate(item):
                    new_items.append(item)

            return new_items

        except Exception as e:
            self.logger.error(f"Error checking Gmail: {str(e)}")
            self.handle_error(e)
            return []

    def _extract_email_data(self, message):
        """Extract relevant data from Gmail message"""
        headers = {header['name']: header['value'] for header in message['payload'].get('headers', [])}

        data = {
            'from': headers.get('From', ''),
            'to': headers.get('To', ''),
            'subject': headers.get('Subject', ''),
            'date': headers.get('Date', ''),
            'timestamp': time.time(),  # Unix timestamp
        }

        # Extract message body
        if 'parts' in message['payload']:
            for part in message['payload']['parts']:
                if part['mimeType'] == 'text/plain':
                    body_data = part['body']['data']
                    data['body'] = base64.urlsafe_b64decode(body_data.encode('ASCII')).decode('utf-8')
                    break
                elif part['mimeType'] == 'text/html' and 'body' not in data:
                    body_data = part['body']['data']
                    data['body_html'] = base64.urlsafe_b64decode(body_data.encode('ASCII')).decode('utf-8')
        else:
            # Single part message
            if 'body' in message['payload'] and 'data' in message['payload']['body']:
                body_data = message['payload']['body']['data']
                data['body'] = base64.urlsafe_b64decode(body_data.encode('ASCII')).decode('utf-8')

        return data
```

## WhatsApp Watcher

### Using Playwright
```python
from playwright.sync_api import sync_playwright, Page, BrowserContext
import json
import time
from datetime import datetime
from pathlib import Path

class WhatsAppWatcher(BaseWatcher):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.keywords = config.get("keywords", [])
        self.session_path = Path(config.get("session_path", "./whatsapp_session"))
        self.headless = config.get("headless", True)
        self.page = None
        self.browser = None
        self.context = None
        self._setup_session()

    def _setup_session(self):
        """Setup browser context with saved session"""
        self.session_path.mkdir(parents=True, exist_ok=True)
        self.storage_state_path = self.session_path / "storage_state.json"

    def start_browser(self):
        """Start browser and initialize WhatsApp Web"""
        playwright = sync_playwright().start()
        self.browser = playwright.chromium.launch(headless=self.headless)

        # Create context with saved state if available
        storage_state = None
        if self.storage_state_path.exists():
            with open(self.storage_state_path, 'r') as f:
                storage_state = json.load(f)

        self.context = self.browser.new_context(storage_state=storage_state)
        self.page = self.context.new_page()

        # Navigate to WhatsApp Web
        self.page.goto("https://web.whatsapp.com")

        # Wait for authentication
        if "Cannot use WhatsApp" in self.page.content():
            self.logger.info("Need to scan QR code")
            self.page.wait_for_selector('canvas', timeout=30000)
            self.logger.info("QR code detected, waiting for scan...")
            self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=60000)

        # Save session state
        self._save_session()

    def _save_session(self):
        """Save current session state"""
        try:
            storage_state = self.context.storage_state()
            with open(self.storage_state_path, 'w') as f:
                json.dump(storage_state, f)
        except Exception as e:
            self.logger.error(f"Error saving session: {str(e)}")

    def check(self):
        """Check WhatsApp for new messages"""
        try:
            # Check for new messages containing keywords
            messages = self._get_new_messages()
            new_items = []

            for msg in messages:
                # Check if message contains any keywords
                if any(keyword.lower() in msg['body'].lower() for keyword in self.keywords):
                    item = WatcherItem(
                        id=f"WHATSAPP_{int(time.time())}_{msg['sender'][:8]}",
                        source="whatsapp",
                        content=msg,
                        timestamp=time.time(),
                        metadata={
                            "detection_type": "keyword_match",
                            "matched_keywords": [k for k in self.keywords
                                               if k.lower() in msg['body'].lower()]
                        }
                    )

                    if not self.is_duplicate(item):
                        new_items.append(item)

            return new_items

        except Exception as e:
            self.logger.error(f"Error checking WhatsApp: {str(e)}")
            self.handle_error(e)
            return []

    def _get_new_messages(self):
        """Get new messages from WhatsApp Web"""
        messages = []

        # Find message elements
        message_elements = self.page.query_selector_all('div.message-in, div.message-out')

        for element in message_elements:
            try:
                # Extract message data
                sender_element = element.query_selector('div[data-pre-plain-text]')
                body_element = element.query_selector('span.selectable-text')

                if body_element:
                    sender = sender_element.get_attribute('data-pre-plain-text') if sender_element else 'Unknown'
                    body = body_element.inner_text()

                    msg_data = {
                        'sender': sender,
                        'body': body,
                        'timestamp': time.time(),
                        'raw_element': element.get_attribute('data-id') if element.get_attribute('data-id') else ''
                    }

                    messages.append(msg_data)
            except Exception:
                continue  # Skip problematic elements

        return messages
```

## LinkedIn Watcher

### Using Playwright for LinkedIn
```python
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import json
import time
from datetime import datetime

class LinkedInWatcher(BaseWatcher):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.check_messages = config.get("check_messages", True)
        self.check_notifications = config.get("check_notifications", True)
        self.check_connection_requests = config.get("check_connection_requests", False)
        self.session_path = Path(config.get("session_path", "./linkedin_session"))
        self.page = None
        self.browser = None
        self.context = None
        self._setup_session()

    def _setup_session(self):
        """Setup browser context with saved session"""
        self.session_path.mkdir(parents=True, exist_ok=True)
        self.storage_state_path = self.session_path / "storage_state.json"

    def authenticate(self):
        """Authenticate with LinkedIn"""
        playwright = sync_playwright().start()
        self.browser = playwright.chromium.launch(
            headless=True,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shices',
                '--no-sandbox',
                '--disable-setuid-sandbox'
            ]
        )

        # Create context with stealth settings
        self.context = self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            viewport={'width': 1366, 'height': 768},
        )

        self.page = self.context.new_page()

        # Navigate to LinkedIn
        self.page.goto("https://www.linkedin.com/login")

        # Check if already logged in
        if "feed" in self.page.url:
            return  # Already logged in

        # If not logged in, authentication would need to be done manually
        # This is typically done once and then session is saved
        self.page.wait_for_timeout(2000)

        # Save session for future use
        self._save_session()

    def _save_session(self):
        """Save current session state"""
        try:
            storage_state = self.context.storage_state()
            with open(self.storage_state_path, 'w') as f:
                json.dump(storage_state, f)
        except Exception as e:
            self.logger.error(f"Error saving LinkedIn session: {str(e)}")

    def check(self):
        """Check LinkedIn for new activity"""
        new_items = []

        try:
            # Check messages
            if self.check_messages:
                messages = self._check_messages()
                new_items.extend(messages)

            # Check notifications
            if self.check_notifications:
                notifications = self._check_notifications()
                new_items.extend(notifications)

            # Check connection requests
            if self.check_connection_requests:
                connections = self._check_connections()
                new_items.extend(connections)

        except Exception as e:
            self.logger.error(f"Error checking LinkedIn: {str(e)}")
            self.handle_error(e)

        return new_items

    def _check_messages(self):
        """Check LinkedIn messages"""
        self.page.goto("https://www.linkedin.com/messaging/")

        try:
            # Wait for messages to load
            self.page.wait_for_selector('div.msg-overlay-conversation-bubble--is-active', timeout=10000)

            messages = []
            message_threads = self.page.query_selector_all('div.msg-thread')

            for thread in message_threads:
                try:
                    sender_element = thread.query_selector('h3')
                    message_element = thread.query_selector('p')

                    if sender_element and message_element:
                        sender = sender_element.inner_text()
                        message = message_element.inner_text()

                        item = WatcherItem(
                            id=f"LINKEDIN_MSG_{int(time.time())}_{sender[:8]}",
                            source="linkedin_messages",
                            content={
                                "sender": sender,
                                "message": message,
                                "thread_url": self.page.url,
                                "timestamp": time.time()
                            },
                            timestamp=time.time(),
                            metadata={"type": "message"}
                        )

                        if not self.is_duplicate(item):
                            messages.append(item)
                except Exception:
                    continue

            return messages

        except PlaywrightTimeoutError:
            self.logger.warning("Timeout waiting for LinkedIn messages to load")
            return []
```

These are the core implementation patterns for each type of watcher. Each follows the BaseWatcher pattern while implementing source-specific functionality.