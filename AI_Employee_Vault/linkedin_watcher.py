import time
import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone
from base_watcher import BaseWatcher, WatcherItem, HealthMonitor
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import re
import hashlib
import requests
from bs4 import BeautifulSoup


class LinkedInWatcher(BaseWatcher):
    """LinkedIn watcher using Playwright for browser automation"""

    def __init__(self, config: Dict[str, Any], vault_path: str = "./AI_Employee_Vault"):
        # Set default values if not provided in config
        if 'interval' not in config:
            config['interval'] = 600  # 10 minutes to be respectful to LinkedIn
        if 'check_messages' not in config:
            config['check_messages'] = True
        if 'check_notifications' not in config:
            config['check_notifications'] = True
        if 'check_connection_requests' not in config:
            config['check_connection_requests'] = False
        if 'session_path' not in config:
            config['session_path'] = './Config/linkedin_session'
        if 'headless' not in config:
            config['headless'] = False  # Set to True in production

        super().__init__(config, vault_path)
        self.check_messages = self.config.get('check_messages', True)
        self.check_notifications = self.config.get('check_notifications', True)
        self.check_connection_requests = self.config.get('check_connection_requests', False)
        self.session_path = Path(self.config.get('session_path', './Config/linkedin_session'))
        self.headless = self.config.get('headless', False)
        self.playwright = None
        self.browser = None
        self.page = None
        self.domain_classifier = None  # Will be set by orchestrator

    def setup_browser(self):
        """Setup Playwright browser with saved session"""
        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox'
                ]
            )

            # Create context with saved session if it exists
            context = self.browser.new_context(
                storage_state=str(self.session_path / "storage_state.json") if (self.session_path / "storage_state.json").exists() else None
            )

            # Add some stealth scripts to avoid detection
            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
            """)

            self.page = context.new_page()

            # Set user agent to appear more human-like
            self.page.set_extra_http_headers({
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            })

            # Navigate to LinkedIn
            self.page.goto('https://www.linkedin.com/', wait_until='networkidle')

            # Check if already logged in by looking for the "My Network" button or search bar
            try:
                # Wait for main page elements to load
                self.page.wait_for_selector('input[placeholder*="Search"]', timeout=5000)
                self.logger.info("LinkedIn is already logged in")
                return True
            except PlaywrightTimeoutError:
                # Try to login
                try:
                    # Look for sign in button or go to login page
                    sign_in_selector = 'a[href*="login"]'
                    if self.page.query_selector(sign_in_selector):
                        self.page.click(sign_in_selector)
                        time.sleep(2)

                    # Wait for login page to load
                    self.page.wait_for_selector('input#username', timeout=5000)

                    self.logger.info("Please log in to LinkedIn manually...")
                    self.logger.info("The automation will wait for you to complete the login process.")

                    # Wait for successful login (either by detecting navigation to home or finding search bar)
                    login_success = False
                    for _ in range(60):  # Wait up to 2 minutes
                        try:
                            self.page.wait_for_selector('input[placeholder*="Search"]', timeout=1000)
                            login_success = True
                            break
                        except PlaywrightTimeoutError:
                            time.sleep(2)
                            continue

                    if login_success:
                        self.logger.info("Successfully logged into LinkedIn")

                        # Save session state
                        self.save_session_state()
                        return True
                    else:
                        self.logger.error("Failed to log in to LinkedIn within 2 minutes")
                        return False

                except PlaywrightTimeoutError:
                    self.logger.error("LinkedIn login page did not load properly")
                    return False

        except Exception as e:
            self.logger.error(f"Error setting up LinkedIn browser: {e}")
            return False

    def save_session_state(self):
        """Save current session state to file"""
        try:
            if self.page and self.page.context:
                self.session_path.mkdir(parents=True, exist_ok=True)
                state = self.page.context.storage_state()
                with open(self.session_path / "storage_state.json", 'w') as f:
                    json.dump(state, f, indent=2)
                self.logger.info("LinkedIn session state saved")
        except Exception as e:
            self.logger.error(f"Error saving LinkedIn session state: {e}")

    def check_notifications(self) -> List[Dict[str, Any]]:
        """Check LinkedIn notifications"""
        notifications = []

        try:
            # Click on the notifications icon
            self.page.click('li-icon[type="notifications-icon"]')
            time.sleep(2)  # Wait for notifications to load

            # Wait for notifications to appear
            self.page.wait_for_selector('div[role="list"]', timeout=5000)

            # Find notification elements
            notification_elements = self.page.query_selector_all('div[role="list"] div.artdeco-list__item')

            for element in notification_elements[:10]:  # Limit to first 10 notifications
                try:
                    # Extract notification text
                    notification_text = element.text_content().strip()

                    # Skip if notification is too generic
                    if len(notification_text) < 10:
                        continue

                    # Look for specific types of notifications that might be important
                    if any(keyword in notification_text.lower() for keyword in ['connection', 'message', 'endorsement', 'mention', 'comment']):
                        notification_data = {
                            'type': 'notification',
                            'content': notification_text,
                            'timestamp': datetime.now(timezone.utc).isoformat(),
                            'element_selector': element.get_attribute('data-control-name') or 'unknown'
                        }

                        notifications.append(notification_data)

                except Exception as e:
                    self.logger.debug(f"Error processing notification element: {e}")
                    continue

            # Go back to main page
            self.page.goto('https://www.linkedin.com/', wait_until='networkidle')

        except PlaywrightTimeoutError:
            self.logger.warning("Timeout while checking notifications")
        except Exception as e:
            self.logger.error(f"Error checking notifications: {e}")

        return notifications

    def check_messages(self) -> List[Dict[str, Any]]:
        """Check LinkedIn messages"""
        messages = []

        try:
            # Click on the messages icon
            self.page.click('li-icon[type="messaging-icon"]')
            time.sleep(2)  # Wait for messages to load

            # Wait for message list to appear
            self.page.wait_for_selector('div.msg-conversation-card__participants', timeout=5000)

            # Find conversation elements
            conversation_elements = self.page.query_selector_all('div.msg-conversation-card__participants')

            for element in conversation_elements[:5]:  # Limit to first 5 conversations
                try:
                    # Extract conversation details
                    title_element = element.query_selector('.msg-conversation-card__name')
                    if title_element:
                        conversation_title = title_element.text_content().strip()
                    else:
                        continue

                    # Find last message preview
                    preview_element = element.query_selector('.msg-conversation-card__last-sent-message-snippet')
                    if preview_element:
                        message_preview = preview_element.text_content().strip()
                    else:
                        message_preview = "No preview available"

                    # Check if it's an unread message
                    unread_indicator = element.query_selector('.msg-conversation-card__unread-indicator')
                    is_unread = unread_indicator is not None

                    if is_unread or any(keyword in message_preview.lower() for keyword in ['urgent', 'important', 'asap']):
                        message_data = {
                            'type': 'message',
                            'conversation_title': conversation_title,
                            'preview': message_preview,
                            'is_unread': is_unread,
                            'timestamp': datetime.now(timezone.utc).isoformat(),
                            'element_selector': element.get_attribute('data-control-name') or 'unknown'
                        }

                        messages.append(message_data)

                except Exception as e:
                    self.logger.debug(f"Error processing conversation element: {e}")
                    continue

            # Go back to main page
            self.page.goto('https://www.linkedin.com/', wait_until='networkidle')

        except PlaywrightTimeoutError:
            self.logger.warning("Timeout while checking messages")
        except Exception as e:
            self.logger.error(f"Error checking messages: {e}")

        return messages

    def check_connection_requests(self) -> List[Dict[str, Any]]:
        """Check LinkedIn connection requests"""
        requests = []

        try:
            # Go to the "My Network" page
            self.page.click('li-icon[type="network-icon"]')
            time.sleep(2)

            # Wait for the page to load
            self.page.wait_for_selector('section.mn-connections-summary', timeout=5000)

            # Look for pending connection requests
            # This selector may need to be updated based on LinkedIn's current structure
            request_elements = self.page.query_selector_all('div.mn-connection-card')

            for element in request_elements[:5]:  # Limit to first 5 requests
                try:
                    # Extract connection request details
                    name_element = element.query_selector('.mn-connection-card__name')
                    if name_element:
                        connection_name = name_element.text_content().strip()
                    else:
                        continue

                    # Extract the connection request message if available
                    message_element = element.query_selector('.mn-connection-card__ occupation')
                    if message_element:
                        connection_message = message_element.text_content().strip()
                    else:
                        connection_message = "No message provided"

                    request_data = {
                        'type': 'connection_request',
                        'name': connection_name,
                        'message': connection_message,
                        'timestamp': datetime.now(timezone.utc).isoformat(),
                        'element_selector': element.get_attribute('data-control-name') or 'unknown'
                    }

                    requests.append(request_data)

                except Exception as e:
                    self.logger.debug(f"Error processing connection request element: {e}")
                    continue

            # Go back to main page
            self.page.goto('https://www.linkedin.com/', wait_until='networkidle')

        except PlaywrightTimeoutError:
            self.logger.warning("Timeout while checking connection requests")
        except Exception as e:
            self.logger.error(f"Error checking connection requests: {e}")

        return requests

    def check(self) -> List[WatcherItem]:
        """Check LinkedIn for messages, notifications, and connection requests"""
        try:
            # Initialize browser if not already done
            if not self.page:
                if not self.setup_browser():
                    self.logger.error("Could not setup browser for LinkedIn")
                    return []

            detected_items = []

            # Check notifications
            if self.check_notifications:
                notification_items = self.check_notifications()
                detected_items.extend(notification_items)

            # Check messages
            if self.check_messages:
                message_items = self.check_messages()
                detected_items.extend(message_items)

            # Check connection requests
            if self.check_connection_requests:
                request_items = self.check_connection_requests()
                detected_items.extend(request_items)

            watcher_items = []

            for item_data in detected_items:
                # Create unique ID based on item content
                unique_id_content = f"{item_data['type']}_{item_data.get('conversation_title', '')}_{item_data.get('content', '')}_{item_data['timestamp']}"
                unique_id = f"LINKEDIN_{hashlib.md5(unique_id_content.encode()).hexdigest()[:12]}"

                # Create WatcherItem
                item = WatcherItem(
                    id=unique_id,
                    source="linkedin",
                    content=item_data,
                    timestamp=time.time(),
                    metadata={
                        "item_type": item_data['type'],
                        "element_selector": item_data.get('element_selector', 'unknown'),
                        "source": "linkedin_monitoring"
                    }
                )

                # Only add if not already processed
                if not self.is_duplicate(item):
                    watcher_items.append(item)

            self.state["last_check"] = time.time()
            return watcher_items

        except Exception as e:
            self.logger.error(f"Error checking LinkedIn: {e}")
            # Restart browser on error to handle session issues
            try:
                if self.browser:
                    self.browser.close()
            except:
                pass
            self.page = None
            self.browser = None
            self.handle_error(e)
            return []

    def _create_action_item(self, item: WatcherItem, vault_path: Path):
        """Create an action item file for LinkedIn activity"""
        try:
            # Determine content for domain classification
            content_for_classification = ""
            if item.content['type'] == 'message':
                content_for_classification = f"{item.content['conversation_title']} {item.content['preview']}"
            elif item.content['type'] == 'notification':
                content_for_classification = item.content['content']
            elif item.content['type'] == 'connection_request':
                content_for_classification = f"{item.content['name']} {item.content['message']}"

            # Use domain classifier to determine domain
            domain = "general"
            confidence = 0.5

            if self.domain_classifier:
                try:
                    domain, confidence = self.domain_classifier.classify_content(
                        content_for_classification,
                        item.metadata
                    )
                except Exception as e:
                    self.logger.warning(f"Domain classifier error: {e}")
            else:
                # Fallback classification based on content
                content_str = content_for_classification.lower()

                personal_indicators = ["family", "personal", "friend", "acquaintance", "personal"]
                business_indicators = ["client", "business", "work", "company", "project", "sales", "marketing", "professional", "network"]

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
            action_filename = f"LINKEDIN_{timestamp}_{item.id[:12]}.md"
            action_filepath = target_folder / action_filename

            # Create action item content with YAML frontmatter
            action_content = f"""---
action_id: "{item.id}"
source: "linkedin"
item_type: "{item.content['type']}"
domain: "{domain}"
confidence: {confidence:.2f}
created: "{datetime.fromtimestamp(item.timestamp).isoformat()}"
status: "pending"
priority: "normal"
---

# LinkedIn Action Required: {item.content['type'].title().replace('_', ' ')}

## Activity Details
- **Type:** {item.content['type']}
- **Domain:** {domain} (confidence: {confidence:.2f})

"""

            # Add specific details based on item type
            if item.content['type'] == 'message':
                action_content += f"""- **Conversation:** {item.content['conversation_title']}
- **Preview:** {item.content['preview']}
- **Unread:** {item.content['is_unread']}
"""
            elif item.content['type'] == 'notification':
                action_content += f"""- **Notification:** {item.content['content']}
"""
            elif item.content['type'] == 'connection_request':
                action_content += f"""- **Name:** {item.content['name']}
- **Message:** {item.content['message']}
"""

            action_content += f"""
## Suggested Actions
- [ ] Review the {item.content['type']}
- [ ] Determine appropriate response
- [ ] Engage if necessary (via LinkedIn MCP)
- [ ] Add to content calendar if relevant

## Context
This activity was detected by the LinkedIn watcher at {item.content['timestamp']}.

---
*Generated by Atlas LinkedIn Watcher on {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}*
"""

            with open(action_filepath, 'w', encoding='utf-8') as f:
                f.write(action_content)

            self.logger.info(f"Created LinkedIn action item: {action_filepath} (domain: {domain})")

        except Exception as e:
            self.logger.error(f"Error creating action item for {item.id}: {e}")

    def process_item(self, item: WatcherItem):
        """Process a detected LinkedIn item"""
        try:
            vault_path = Path(self.vault_path)

            # Create action item in the appropriate domain folder
            self._create_action_item(item, vault_path)

            # Update dashboard with LinkedIn detection
            self._update_dashboard(item)

            self.logger.info(f"Processed LinkedIn item: {item.id} (type: {item.content['type']})")

        except Exception as e:
            self.logger.error(f"Error processing LinkedIn item {item.id}: {e}")
            self.handle_error(e)

    def _update_dashboard(self, item: WatcherItem):
        """Update the dashboard with LinkedIn detection status"""
        try:
            dashboard_path = self.vault_path / "Dashboard.md"
            if dashboard_path.exists():
                with open(dashboard_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Update LinkedIn watcher status
                import re
                pattern = r"(### 💼 LinkedIn Watcher\n- \*\*Status:\*\* ).*"
                content = re.sub(pattern, f"\\g<1>Operational", content)

                # Update last check time
                from datetime import datetime
                last_check_time = f"- **Last Check:** {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')}Z"

                # Look for the LinkedIn watcher last check line specifically
                pattern = r"(- \*\*Last Check:\*\* ).*?(?=\n###|\n$)"
                content = re.sub(pattern, last_check_time, content, count=1, flags=re.DOTALL)

                with open(dashboard_path, 'w', encoding='utf-8') as f:
                    f.write(content)
        except Exception as e:
            self.logger.warning(f"Could not update dashboard: {e}")

    def run(self):
        """Main execution loop for LinkedIn watcher"""
        self.logger.info(f"Starting {self.__class__.__name__}")

        # Create session directory
        self.session_path.mkdir(parents=True, exist_ok=True)

        self.running = True
        interval = self.config.get("interval", 600)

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
                self.logger.error(f"Error in LinkedIn watcher loop: {e}")
                self.handle_error(e)

                # Close browser and reset on error
                try:
                    if self.browser:
                        self.browser.close()
                except:
                    pass
                self.page = None
                self.browser = None

                time.sleep(min(interval, 60))  # Wait at least 1 minute before retrying

        # Cleanup on exit
        try:
            if self.browser:
                self.browser.close()
        except:
            pass

        self.logger.info(f"{self.__class__.__name__} stopped")

    def stop(self):
        """Stop the watcher gracefully"""
        self.running = False
        try:
            if self.browser:
                # Save session before closing
                self.save_session_state()
                self.browser.close()
        except:
            pass
        self.page = None
        self.browser = None
        super().stop()