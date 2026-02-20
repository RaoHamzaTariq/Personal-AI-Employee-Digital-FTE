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


class WhatsAppWatcher(BaseWatcher):
    """WhatsApp Web watcher using Playwright for browser automation"""

    def __init__(self, config: Dict[str, Any], vault_path: str = "./AI_Employee_Vault"):
        # Set default values if not provided in config
        if 'interval' not in config:
            config['interval'] = 300  # 5 minutes to avoid rate limiting
        if 'keywords' not in config:
            config['keywords'] = ['urgent', 'invoice', 'payment', 'pricing', 'help', 'asap']
        if 'session_path' not in config:
            config['session_path'] = './Config/whatsapp_session'
        if 'headless' not in config:
            config['headless'] = False  # Set to True in production

        super().__init__(config, vault_path)
        self.keywords = self.config.get('keywords', ['urgent', 'invoice', 'payment', 'pricing', 'help', 'asap'])
        self.session_path = Path(self.config.get('session_path', './Config/whatsapp_session'))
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
                args=['--disable-blink-features=AutomationControlled']
            )

            # Create context with saved session if it exists
            context = self.browser.new_context(
                storage_state=str(self.session_path / "storage_state.json") if (self.session_path / "storage_state.json").exists() else None
            )

            self.page = context.new_page()

            # Set user agent to appear more human-like
            self.page.set_extra_http_headers({
                "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            })

            # Navigate to WhatsApp Web
            self.page.goto('https://web.whatsapp.com/', wait_until='networkidle')

            # Wait and check if logged in
            try:
                self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=10000)
                self.logger.info("WhatsApp Web is already logged in")
                return True
            except PlaywrightTimeoutError:
                self.logger.info("WhatsApp Web not logged in, showing QR code")
                self.logger.info("Please scan the QR code with your phone...")

                # Wait for login
                try:
                    self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=60000)
                    self.logger.info("Successfully logged into WhatsApp Web")

                    # Save session state
                    self.save_session_state()
                    return True
                except PlaywrightTimeoutError:
                    self.logger.error("Failed to log in to WhatsApp Web within 60 seconds")
                    return False

        except Exception as e:
            self.logger.error(f"Error setting up browser: {e}")
            return False

    def save_session_state(self):
        """Save current session state to file"""
        try:
            if self.page and self.page.context:
                self.session_path.mkdir(parents=True, exist_ok=True)
                state = self.page.context.storage_state()
                with open(self.session_path / "storage_state.json", 'w') as f:
                    json.dump(state, f, indent=2)
                self.logger.info("Session state saved")
        except Exception as e:
            self.logger.error(f"Error saving session state: {e}")

    def detect_keyword_messages(self) -> List[Dict[str, Any]]:
        """Detect messages containing specified keywords"""
        detected_messages = []

        try:
            # Wait for chat list to load
            self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=5000)

            # Find all chat entries
            chat_elements = self.page.query_selector_all('div[data-testid="conversation"]')

            for chat_element in chat_elements:
                try:
                    # Get chat name
                    chat_name_element = chat_element.query_selector('div[data-testid="cell-frame-title"]')
                    if not chat_name_element:
                        continue
                    chat_name = chat_name_element.text_content().strip()

                    # Look for unread messages or recent messages in this chat
                    # Get the last message preview
                    message_preview_element = chat_element.query_selector('div[data-testid="conversation-snippet"]')
                    if not message_preview_element:
                        continue

                    message_preview = message_preview_element.text_content().strip().lower()

                    # Check if any keyword is in the message preview
                    matching_keywords = [kw for kw in self.keywords if kw.lower() in message_preview]

                    if matching_keywords:
                        # This is a potential match, we need to open the chat to see full messages
                        try:
                            # Click on the chat to open it
                            chat_element.click()
                            time.sleep(2)  # Wait for chat to load

                            # Find all message bubbles in the chat
                            message_elements = self.page.query_selector_all('div[data-testid="msg-container"] div[data-testid^="msg-"]')

                            for msg_element in message_elements:
                                try:
                                    # Get the message text
                                    msg_text = msg_element.text_content().strip()
                                    msg_text_lower = msg_text.lower()

                                    # Check for keywords in the full message
                                    msg_keywords = [kw for kw in self.keywords if kw.lower() in msg_text_lower]

                                    if msg_keywords:
                                        # Get message timestamp if available
                                        timestamp_element = msg_element.query_selector('span[data-testid="msg-time"]')
                                        timestamp = timestamp_element.text_content().strip() if timestamp_element else "Unknown"

                                        detected_messages.append({
                                            'chat_name': chat_name,
                                            'message': msg_text,
                                            'keywords': msg_keywords,
                                            'timestamp': timestamp,
                                            'full_selector': msg_element.get_attribute('data-testid') if msg_element.get_attribute('data-testid') else "unknown"
                                        })

                                except Exception as e:
                                    self.logger.debug(f"Error processing message element: {e}")
                                    continue

                            # Go back to chat list
                            # Find the back button or just continue to next chat
                            # For now, we'll just continue to next chat

                        except Exception as e:
                            self.logger.warning(f"Could not open chat {chat_name}: {e}")
                            continue

                except Exception as e:
                    self.logger.debug(f"Error processing chat element: {e}")
                    continue

        except Exception as e:
            self.logger.error(f"Error detecting keyword messages: {e}")

        return detected_messages

    def check(self) -> List[WatcherItem]:
        """Check for WhatsApp messages with keywords and return WatcherItems"""
        try:
            # Initialize browser if not already done
            if not self.page:
                if not self.setup_browser():
                    self.logger.error("Could not setup browser for WhatsApp")
                    return []

            # Detect messages with keywords
            keyword_messages = self.detect_keyword_messages()
            watcher_items = []

            for msg_data in keyword_messages:
                # Create unique ID based on chat name, message content, and timestamp
                unique_id_content = f"{msg_data['chat_name']}_{msg_data['message']}_{msg_data['timestamp']}"
                unique_id = f"WHATSAPP_{hashlib.md5(unique_id_content.encode()).hexdigest()[:12]}"

                # Create WatcherItem
                item = WatcherItem(
                    id=unique_id,
                    source="whatsapp",
                    content={
                        "chat_name": msg_data['chat_name'],
                        "message": msg_data['message'],
                        "keywords_found": msg_data['keywords'],
                        "timestamp": msg_data['timestamp']
                    },
                    timestamp=time.time(),
                    metadata={
                        "chat_name": msg_data['chat_name'],
                        "keywords": msg_data['keywords'],
                        "source": "whatsapp_keyword_detection"
                    }
                )

                # Only add if not already processed
                if not self.is_duplicate(item):
                    watcher_items.append(item)

            self.state["last_check"] = time.time()
            return watcher_items

        except Exception as e:
            self.logger.error(f"Error checking WhatsApp: {e}")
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
        """Create an action item file for WhatsApp message"""
        try:
            # Use domain classifier to determine domain
            domain = "general"
            confidence = 0.5

            if self.domain_classifier:
                try:
                    domain, confidence = self.domain_classifier.classify_content(
                        item.content["message"],
                        item.metadata
                    )
                except Exception as e:
                    self.logger.warning(f"Domain classifier error: {e}")
            else:
                # Fallback classification based on message content
                content_str = item.content["message"].lower()

                personal_indicators = ["family", "personal", "home", "health", "private"]
                business_indicators = ["client", "business", "work", "project", "revenue", "sales", "customer", "vendor"]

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
            action_filename = f"WHATSAPP_{timestamp}_{item.id[:12]}.md"
            action_filepath = target_folder / action_filename

            # Create action item content with YAML frontmatter
            action_content = f"""---
action_id: "{item.id}"
source: "whatsapp"
chat_name: "{item.content['chat_name']}"
keywords_found: {json.dumps(item.content['keywords_found'])}
domain: "{domain}"
confidence: {confidence:.2f}
created: "{datetime.fromtimestamp(item.timestamp).isoformat()}"
status: "pending"
priority: "high"
---

# WhatsApp Action Required: Message from {item.content['chat_name']}

## Message Details
- **From:** {item.content['chat_name']}
- **Keywords Found:** {', '.join(item.content['keywords_found'])}
- **Domain:** {domain} (confidence: {confidence:.2f})
- **Timestamp:** {item.content['timestamp']}

## Message Content
{item.content['message']}

## Suggested Actions
- [ ] Review message content
- [ ] Determine appropriate response
- [ ] Handle urgent matters immediately
- [ ] Note important details

## Context
This message was flagged because it contained one or more of the following keywords:
{chr(10).join(f"- {kw}" for kw in item.content['keywords_found'])}

---
*Generated by Atlas WhatsApp Watcher on {datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')}*
**NOTE: WhatsApp replies require Gold tier implementation. This message requires human handling.*
"""

            with open(action_filepath, 'w', encoding='utf-8') as f:
                f.write(action_content)

            self.logger.info(f"Created WhatsApp action item: {action_filepath} (domain: {domain})")

        except Exception as e:
            self.logger.error(f"Error creating action item for {item.id}: {e}")

    def process_item(self, item: WatcherItem):
        """Process a detected WhatsApp item"""
        try:
            vault_path = Path(self.vault_path)

            # Create action item in the appropriate domain folder
            self._create_action_item(item, vault_path)

            # Update dashboard with WhatsApp detection
            self._update_dashboard(item)

            self.logger.info(f"Processed WhatsApp item: {item.id} (from: {item.content['chat_name']})")

        except Exception as e:
            self.logger.error(f"Error processing WhatsApp item {item.id}: {e}")
            self.handle_error(e)

    def _update_dashboard(self, item: WatcherItem):
        """Update the dashboard with WhatsApp detection status"""
        try:
            dashboard_path = self.vault_path / "Dashboard.md"
            if dashboard_path.exists():
                with open(dashboard_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Update WhatsApp watcher status
                import re
                pattern = r"(### 📱 WhatsApp Watcher\n- \*\*Status:\*\* ).*"
                content = re.sub(pattern, f"\\g<1>Operational", content)

                # Update last check time
                from datetime import datetime
                last_check_time = f"- **Last Check:** {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S')}Z"

                # Look for the WhatsApp watcher last check line specifically
                pattern = r"(- \*\*Last Check:\*\* ).*?(?=\n###|\n$)"
                content = re.sub(pattern, last_check_time, content, count=1, flags=re.DOTALL)

                with open(dashboard_path, 'w', encoding='utf-8') as f:
                    f.write(content)
        except Exception as e:
            self.logger.warning(f"Could not update dashboard: {e}")

    def run(self):
        """Main execution loop for WhatsApp watcher"""
        self.logger.info(f"Starting {self.__class__.__name__}")

        # Create session directory
        self.session_path.mkdir(parents=True, exist_ok=True)

        self.running = True
        interval = self.config.get("interval", 300)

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
                self.logger.error(f"Error in WhatsApp watcher loop: {e}")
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