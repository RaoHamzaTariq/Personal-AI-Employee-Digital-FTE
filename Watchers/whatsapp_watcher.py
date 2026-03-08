import time
import json
import hashlib
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from Core.config import Config
from Core.contacts import ContactManager
from .base_watcher import BaseWatcher

class WhatsAppWatcher(BaseWatcher):
    """
    WhatsApp Sentinel for HamzAI (Gold Tier).
    Monitors messages, classifies contacts, and handles autonomous replies.
    """
    def __init__(self):
        super().__init__(name="whatsapp", interval=Config.CHECK_INTERVAL_WHATSAPP)
        self.session_path = Config.CONFIG / "whatsapp_session"
        self.keywords = ['urgent', 'invoice', 'payment', 'pricing', 'help', 'asap']
        self.contacts = ContactManager(Config.VAULT_PATH)
        self.playwright = None
        self.browser = None
        self.page = None

    def _setup_browser(self):
        if self.page: return True
        try:
            self.playwright = sync_playwright().start()
            # USE PERSISTENT CONTEXT (Essential for WhatsApp)
            context = self.playwright.chromium.launch_persistent_context(
                user_data_dir=str(self.session_path),
                headless=False,
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
                viewport={'width': 1280, 'height': 720}
            )
            # Hide automation fingerprint
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.page = context.pages[0] if context.pages else context.new_page()
            # USE 'domcontentloaded' for WhatsApp as 'networkidle' is too slow
            self.page.goto('https://web.whatsapp.com/', wait_until='domcontentloaded')
            try:
                # Wait for EITHER the chat list (authenticated) OR the QR code (needs login)
                self.logger.info(">>> Initializing WhatsApp Web Connection Check...")
                
                auth_selector = 'div[data-testid="chat-list"], div[data-testid="side"], #pane-side, div[role="grid"], canvas'
                self.page.wait_for_selector(auth_selector, timeout=60000)
                
                # Check which one we found
                if self.page.query_selector('canvas') and not self.page.query_selector('div[data-testid="chat-list"], div[data-testid="side"], #pane-side'):
                    self.logger.warning("WhatsApp QR Code detected. Manual Login Required.")
                    screenshot_path = Config.LOGS / f"whatsapp_login_qr_{int(time.time())}.png"
                    self.page.screenshot(path=str(screenshot_path))
                    self.logger.info(f"QR Code screenshot saved to {screenshot_path}")
                    self.is_authenticated = False
                    return False
                else:
                    self.logger.info("SUCCESS: WhatsApp Authenticated state detected.")
                    self.is_authenticated = True
                    return True
            except PlaywrightTimeoutError:
                self.logger.warning("WhatsApp load timeout. Taking diagnostic screenshot...")
                screenshot_path = Config.LOGS / f"whatsapp_timeout_{int(time.time())}.png"
                self.page.screenshot(path=str(screenshot_path))
                self.logger.error(f"Page failed to load recognized state. Screenshot: {screenshot_path}")
                self.is_authenticated = False
                return False
        except Exception as e:
            self.logger.error(f"Browser setup failed: {e}")
            self.stop()
            return False

    def is_business_hours(self) -> bool:
        """Check if current time is between 8 AM and 6 PM PKT."""
        now = datetime.now()
        return 8 <= now.hour < 18

    def analyze_sentiment(self, text: str) -> str:
        """Basic sentiment analysis for safety gates."""
        text = text.lower()
        angry_keywords = ["angry", "disappointed", "bad", "horrible", "frustrated", "!!!!", "???"]
        if any(kw in text for kw in angry_keywords):
            return "high_risk"
        return "low_risk"

    def generate_reply(self, chat_name: str, message: str, is_personal: bool = False) -> Optional[str]:
        """Generate response based on rules. If personal, generate a friendly draft with placeholders."""
        message = message.lower()
        
        if is_personal:
            # Friendly, personal drafting template with placeholders
            return f"""Hi {{contact_name}}! Thanks for your message.

{{greeting}}

You said: \"{{original_message}}\"

{{body}}

{{signature}}"""

        # Business Logic
        if "pricing" in message or "rate" in message:
            return "Our standard rate is $50/hour. I can draft a formal proposal for you if you'd like? - HamzAI"
        if "hours" in message or "available" in message:
            return "We are available 9 AM to 6 PM PKT, Monday through Friday. - HamzAI"
        if "invoice" in message or "payment" in message:
            return "I'll check your payment status in our system right away. Please bear with me. - HamzAI"
        return None

    def send_message(self, chat_name: str, text: str):
        """Automated message sending via WhatsApp Web."""
        try:
            # Click chat
            chat_selector = f'div[data-testid="chat-list"] span[title="{chat_name}"]'
            self.page.click(chat_selector)
            self.page.wait_for_selector('div[data-testid="conversation-panel-wrapper"]')
            
            # Type and enter
            input_selector = 'div[data-testid="conversation-compose-box-input"]'
            self.page.fill(input_selector, text)
            self.page.keyboard.press("Enter")
            self.logger.info(f"Auto-replied to {chat_name}")
        except Exception as e:
            self.logger.error(f"Failed to send message to {chat_name}: {e}")

    def _log_message(self, chat_name: str, message: str, direction: str):
        """Log a WhatsApp message (incoming or outgoing) to a per-contact log file."""
        try:
            # Create a sanitized filename for the contact
            sanitized_name = "".join([c if c.isalnum() else "_" for c in chat_name])
            log_dir = Config.LOGS / "WhatsApp" / sanitized_name
            log_dir.mkdir(parents=True, exist_ok=True)
            
            log_file = log_dir / "chat_history.log"
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            entry = f"[{timestamp}] [{direction.upper()}] {message}\n"
            
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(entry)
        except Exception as e:
            self.logger.error(f"Failed to log WhatsApp message for {chat_name}: {e}")

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Scan and process messages with Gold Tier logic."""
        if not self._setup_browser(): return []
        detected_items = []
        try:
            # 1. Try to click the "Unread" filter button if it exists to simplify scanning
            try:
                # Based on screenshot, the filter buttons have text "All", "Unread", etc.
                # Common WhatsApp Web filter button selectors
                self.logger.info("Attempting to apply Unread filter...")
                unread_filter = (
                    self.page.query_selector('button:has-text("Unread")') or
                    self.page.query_selector('div[role="button"]:has-text("Unread")') or
                    self.page.query_selector('button[aria-label="Unread chats filter"]') or
                    self.page.query_selector('[data-testid="filter-unread"]')
                )
                if unread_filter:
                    unread_filter.click()
                    time.sleep(2.5) # Increased wait for list to refresh
                    self.logger.info("SUCCESS: Applied Unread filter.")
            except Exception as fe:
                self.logger.warning(f"Failed to apply Unread filter: {fe}")
                pass

            # 2. Find all chats in the list (broad selectors)
            chats = self.page.query_selector_all(
                'div[view-id], div[data-testid="list-item"], [role="row"], [role="listitem"], .chat-list-item'
            )
            self.logger.info(f"Scanning {len(chats)} visible items for unread status...")
            if len(chats) == 0:
                # If 0, try to find by a more generic structure
                chats = self.page.query_selector_all('#pane-side div[style*="z-index"] > div > div')
                if len(chats) > 0: self.logger.info(f"Generic scan found {len(chats)} items.")

            for chat in chats:
                try:
                    # 2. Strong Unread Detection
                    badge = (
                        chat.query_selector('[aria-label*="unread"]') or
                        chat.query_selector('[data-testid="icon-unread-count"]') or
                        chat.query_selector('.unread-count')
                    )
                    if not badge: continue

                    chat_name_el = chat.query_selector('span[title], [data-testid="cell-frame-title"]')
                    if not chat_name_el: continue
                    chat_name = chat_name_el.get_attribute("title") or chat_name_el.text_content().strip()
                    chat_aria = (chat.get_attribute("aria-label") or "").lower()

                    # 3. Strict Group/Community Filtering (Primary)
                    # Checking icons and labels for group indicators
                    is_non_personal = (
                        chat.query_selector('[data-testid="default-group"], [data-testid="status-vcard-group"], [data-testid="icon-group"]') or
                        chat.query_selector('[data-testid="icon-community"], [data-testid="icon-community-v2"], [data-testid="icon-announcement-msg"]') or
                        "group" in chat_aria or
                        "community" in chat_aria
                    )

                    if is_non_personal:
                        # Log skipping reason
                        self.logger.info(f"Skipping group/community in list: {chat_name}")
                        continue

                    # Only log MATCH for personal unread chats
                    self.logger.info(f"MATCH: Processing personal unread from: {chat_name}")

                    # 4. Open the Chat to read full context
                    try:
                        # Scroll and Click
                        chat.scroll_into_view_if_needed()
                        click_target = chat.query_selector('[role="button"]') or chat
                        click_target.click(force=True)

                        # Wait for the conversation panel header or panel content
                        # We wait for either the header or the main message area to confirm chat is open
                        # Broaden the selector to avoid timeouts
                        self.page.wait_for_selector('header[data-testid="conversation-header"], div[data-testid="msg-container"], div.selectable-text', timeout=15000)
                        time.sleep(2.0)

                        # SECONDARY CHECK: Look at the header info
                        header = self.page.query_selector('header[data-testid="conversation-header"]')
                        if header:
                            header_text = header.text_content().lower()
                            # Check for group indicators in header
                            is_group_header = (
                                header.query_selector('[data-testid="default-group"], [data-testid="icon-community"]') or
                                "click here for group info" in header_text or
                                "community" in header_text or
                                "group info" in header_text or
                                " members" in header_text or
                                ("," in header_text and "online" not in header_text) # Typically a list of members
                            )
                            if is_group_header:
                                self.logger.info(f"Secondary check: '{chat_name}' is a group/community. Skipping.")
                                continue
                    except PlaywrightTimeoutError:
                        self.logger.warning(f"TIMEOUT: Could not verify chat open for {chat_name} within 15s. Skipping Cycle.")
                        continue
                    except Exception as e:
                        if "closed" in str(e).lower():
                            self.logger.error("Browser closed during chat open. Aborting cycle.")
                            return detected_items
                        self.logger.error(f"Error opening chat {chat_name}: {e}")
                        continue

                    # 5. Extract latest incoming message
                    messages = self.page.query_selector_all('div.message-in')
                    if not messages:
                        self.logger.warning(f"No incoming messages found in open chat: {chat_name}")
                        continue

                    last_msg_el = messages[-1]
                    text_el = last_msg_el.query_selector('span.selectable-text, [data-testid="msg-container"]')
                    if not text_el: continue
                    snippet = text_el.text_content().strip()

                    # 6. Log incoming message
                    self._log_message(chat_name, snippet, "IN")

                    # 7. Check for invoice-related keywords to trigger the invoice flow
                    snippet_lower = snippet.lower()
                    is_invoice_request = any(keyword in snippet_lower for keyword in ['invoice', 'bill', 'payment', 'charge', 'billing'])

                    # 8. Contact Classification
                    contact_type = self.contacts.classify_contact(chat_name)
                    sentiment = self.analyze_sentiment(snippet)

                    item_id = hashlib.md5(f"{chat_name}_{snippet}".encode()).hexdigest()[:10]

                    status = "pending_reply"

                    # If it's an invoice request, set a special status
                    if is_invoice_request:
                        status = "invoice_request"

                    detected_items.append({
                        "id": f"WA_{item_id}",
                        "subject": f"WhatsApp from {chat_name}",
                        "snippet": snippet,
                        "is_invoice_request": is_invoice_request,
                        "metadata": {
                            "chat_name": chat_name,
                            "contact_type": contact_type,
                            "sentiment": sentiment,
                            "is_business_hours": self.is_business_hours(),
                            "automation_status": status,
                            "is_invoice_request": is_invoice_request
                        }
                    })
                except Exception as e:
                    self.logger.warning(f"Error processing a chat item: {e}")
                    continue

            # Clear filter if we applied it
            try:
                if unread_filter:
                    unread = self.page.query_selector('button[aria-label="Unread chats filter"], [data-testid="filter-unread"]')
                    if unread: unread.click()
            except:
                pass

        except Exception as e:
            self.logger.error(f"WhatsApp scan error: {e}")
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Sanitize sender name for filename
        safe_sender = "".join([c if c.isalnum() else "_" for c in item['metadata']['chat_name']])

        # Determine priority based on keywords
        snippet_lower = item['snippet'].lower()
        high_priority_keywords = ['urgent', 'asap', 'invoice', 'payment', 'help', 'emergency', 'immediately', 'today', 'now']
        priority = "high" if any(keyword in snippet_lower for keyword in high_priority_keywords) else "medium"

        # Determine if this is an invoice request
        is_invoice_request = any(keyword in snippet_lower for keyword in ['invoice', 'bill', 'payment', 'charge', 'billing'])

        # Create filename based on type
        if is_invoice_request:
            filename = f"WHATSAPP_{safe_sender}_{timestamp}.md"
            target_path = Config.NEEDS_ACTION / "whatsapp" / filename
        else:
            filename = f"WHATSAPP_{safe_sender}_{timestamp}.md"
            target_path = Config.NEEDS_ACTION / "whatsapp" / filename

        # Determine keywords detected
        keywords_detected = [kw for kw in self.keywords if kw in snippet_lower]

        content = f"""---
type: whatsapp
from: "{item['metadata']['chat_name']}"
chat: "{item['metadata']['chat_name']}"
received: "{datetime.now().isoformat()}"
priority: {priority}
keywords_detected: {keywords_detected}
---

# WhatsApp Message from {item['metadata']['chat_name']}

**Original Message:** {item['snippet']}

**Contact Type:** {item['metadata']['contact_type']}
**Sentiment:** {item['metadata']['sentiment']}
**Business Hours:** {item['metadata']['is_business_hours']}

---

## Suggested Actions
{self.generate_suggested_actions(item['snippet'], item['metadata'])}

"""

        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(content, encoding='utf-8')
        return target_path

    def generate_suggested_actions(self, message: str, metadata: dict) -> str:
        """Generate suggested actions based on message content."""
        message_lower = message.lower()

        actions = []

        # Check for invoice/payment requests
        if any(keyword in message_lower for keyword in ['invoice', 'bill', 'payment']):
            actions.append("- [ ] **Generate Invoice**: Create invoice in Odoo via odoo_create_draft_invoice tool")
            actions.append("- [ ] **Create Approval File**: Generate approval file in Pending_Approval/Odoo/")

        # Check for urgent requests
        if any(keyword in message_lower for keyword in ['urgent', 'asap', 'help']):
            actions.append("- [ ] **Priority Response**: Draft urgent response")

        # Check for pricing requests
        if any(keyword in message_lower for keyword in ['pricing', 'rate', 'cost']):
            actions.append("- [ ] **Pricing Response**: Draft pricing information")

        # Default action
        if not actions:
            actions.append("- [ ] **Reply**: Draft appropriate response to WhatsApp message")
            actions.append("- [ ] **Create Approval**: Generate approval file in Pending_Approval/WhatsApp/")

        return "\n".join(actions)

    def process_approved(self):
        """Send WhatsApp messages that the human has moved to Approved/WhatsApp/"""
        if not self._setup_browser(): return
        
        approved_dir = Config.VAULT_PATH / "Approved" / "WhatsApp"
        if not approved_dir.exists(): return
        
        for md_file in approved_dir.glob("*.md"):
            if md_file.name.lower() == "readme.md": continue
            try:
                content = md_file.read_text('utf-8')
                lines = content.split('\n')
                chat_name = ""
                message_text = ""
                body_start = 0

                # Extract chat_name from frontmatter
                for line in lines:
                    if line.startswith("chat_name:"):
                        chat_name = line.split(":", 1)[1].strip().strip('"').strip("'")
                        break

                if not chat_name:
                    self.logger.warning(f"Skipping {md_file.name}: Could not find chat_name in frontmatter.")
                    continue

                # Robust extraction of reply body
                # The reply is expected after the last '---' marker
                if "---" in content:
                    parts = content.split("---")
                    body = parts[-1].strip()
                else:
                    self.logger.warning(f"Skipping {md_file.name}: Could not find '---' separator for reply.")
                    continue
                
                if "[WRITE YOUR REPLY HERE]" in body or not body:
                    self.logger.warning(f"Skipping {md_file.name}: Reply placeholder not replaced or empty.")
                    continue
                
                if self.state.get('dry_run', Config.DRY_RUN):
                    self.logger.info(f"[DRY RUN] Would send WhatsApp to {chat_name}: {body[:30]}...")
                else:
                    self.logger.info(f"Sending approved WhatsApp to {chat_name}")
                    self.send_message(chat_name, body)
                    # Log the sent message for audit
                    self._log_message(chat_name, body, "OUT")

                done_dir = Config.VAULT_PATH / "Done" / "WhatsApp"
                done_dir.mkdir(parents=True, exist_ok=True)
                
                # Robust move with timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target_name = f"{md_file.stem}_{timestamp}{md_file.suffix}"
                target_path = done_dir / target_name
                
                try:
                    md_file.rename(target_path)
                except FileExistsError:
                    # Archive - Robust move with timestamp to avoid WinError 183
                    self.logger.warning(f"File {md_file.name} already exists at target, replacing with timestamped version.")
                    md_file.replace(target_path)
                    
                self.logger.info(f"Processed and moved {md_file.name} to Done/WhatsApp")
            except Exception as e:
                self.logger.error(f"Failed to send approved WhatsApp {md_file.name}: {e}")

    def run_once(self):
        super().run_once()
        self.process_approved()

    def stop(self):
        # Persistent contexts save on close automatically
        if self.page:
            try:
                context = self.page.context
                context.close()
            except:
                pass
        if self.playwright:
            try:
                self.playwright.stop()
            except:
                pass
        self.page = None
        self.browser = None
        self.playwright = None
        self.running = False

if __name__ == "__main__":
    WhatsAppWatcher().run()
