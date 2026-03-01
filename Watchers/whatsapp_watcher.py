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
                self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=45000)
                self.is_authenticated = True
                return True
            except PlaywrightTimeoutError:
                self.logger.warning("WhatsApp login pending...")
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

    def generate_reply(self, chat_name: str, message: str) -> Optional[str]:
        """Generate response based on Company Handbook rules."""
        message = message.lower()
        if "pricing" in message or "rate" in message:
            return "Our standard rate is $50/hour. I can draft a formal proposal for you if you'd like? - Atlas AI"
        if "hours" in message or "available" in message:
            return "We are available 9 AM to 6 PM PKT, Monday through Friday. - Atlas AI"
        if "invoice" in message or "payment" in message:
            # Integration with Odoo MCP
            try:
                from mcp_servers.odoo_mcp.client import OdooClient
                client = OdooClient(
                    url=os.getenv("ODOO_URL", "http://localhost:8069"),
                    db=os.getenv("ODOO_DB", "postgres"),
                    username=os.getenv("ODOO_USERNAME", "odoo"),
                    api_key=os.getenv("ODOO_API_KEY", "")
                )
                # Simulated check for now
                return "I'll check your payment status in our Odoo system right away. (Querying Odoo...) - Atlas AI"
            except Exception as e:
                self.logger.error(f"Odoo integration error: {e}")
                return "I'm checking your account details in our system. Please bear with me. - Atlas AI"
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

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Scan and process messages with Gold Tier logic."""
        if not self._setup_browser(): return []
        detected_items = []
        try:
            chats = self.page.query_selector_all('div[data-testid="conversation"]')
            for chat in chats:
                try:
                    chat_name_el = chat.query_selector('div[data-testid="cell-frame-title"]')
                    snippet_el = chat.query_selector('div[data-testid="conversation-snippet"]')
                    unread_el = chat.query_selector('span[aria-label*="unread"]')
                    
                    if not chat_name_el or not snippet_el or not unread_el:
                        continue
                        
                    chat_name = chat_name_el.text_content().strip()
                    snippet = snippet_el.text_content().strip()
                    
                    # 1. Contact Classification
                    contact_type = self.contacts.classify_contact(chat_name)
                    sentiment = self.analyze_sentiment(snippet)
                    
                    # 2. Automation Logic
                    item_id = hashlib.md5(f"{chat_name}_{snippet}".encode()).hexdigest()[:10]
                    
                    if (self.contacts.can_auto_reply(chat_name) and 
                        sentiment == "low_risk" and 
                        self.is_business_hours()):
                        
                        # Gold Tier: Check for complex workflows first
                        if any(kw in snippet.lower() for kw in ["invoice", "pricing", "payment"]):
                            from Core.workflows import WorkflowManager
                            wm = WorkflowManager(Config.VAULT_PATH)
                            # Assume customer_id for now (in real case, lookup from contact mapping)
                            wm.trigger_invoice_workflow(chat_name, snippet, customer_id=123)
                            reply = "I've started our automated invoicing workflow for you. I'll get back to you with the details shortly! - Atlas AI"
                        else:
                            reply = self.generate_reply(chat_name, snippet)
                            
                        if reply:
                            self.send_message(chat_name, reply)
                            status = "auto_replied"
                        else:
                            status = "pending_manual"
                    else:
                        status = "pending_hitl"

                    detected_items.append({
                        "id": f"WA_{item_id}",
                        "subject": f"WhatsApp from {chat_name}",
                        "snippet": snippet,
                        "metadata": {
                            "chat_name": chat_name,
                            "contact_type": contact_type,
                            "sentiment": sentiment,
                            "is_business_hours": self.is_business_hours(),
                            "automation_status": status
                        }
                    })
                except: continue
        except Exception as e:
            self.logger.error(f"WhatsApp scan error: {e}")
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"WA_{timestamp}_{item['metadata']['chat_name'][:10]}.md"
        
        status = item['metadata']['automation_status']
        domain = "Business" if item['metadata']['contact_type'] == "business" else "General"
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "whatsapp"
chat_name: "{item['metadata']['chat_name']}"
contact_type: "{item['metadata']['contact_type']}"
sentiment: "{item['metadata']['sentiment']}"
status: "{status}"
---

# WhatsApp Action: {item['metadata']['chat_name']}

**Message:** {item['snippet']}
**Automation Status:** {status.upper()}

## Logic Trace
- Contact Type: {item['metadata']['contact_type']}
- Sentiment: {item['metadata']['sentiment']}
- Business Hours: {item['metadata']['is_business_hours']}

## Recommended Next Steps
- [ ] {'Review auto-reply context' if status == "auto_replied" else 'Reply manually after reviewing sentiment'}
- [ ] Link to Odoo if regarding invoices
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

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
                
                for i, line in enumerate(lines):
                    if line.startswith("Chat:") or line.startswith("**Chat:**"):
                        chat_name = line.replace("Chat:", "").replace("**Chat:**", "").strip()
                    elif line == "---" and chat_name:
                        body_start = i + 1
                        break
                        
                body = "\n".join(lines[body_start:]).strip()
                if not body and "Message:" in content:
                    body = content.split("Message:")[1].strip()

                # Fallback: Maybe the chat_name is in the frontmatter if they copied an action file
                if not chat_name and "chat_name:" in content:
                    for line in lines:
                        if line.startswith("chat_name:"):
                            chat_name = line.split(":", 1)[1].strip().strip('"').strip("'")
                            break

                if not chat_name or not body:
                    self.logger.warning(f"Skipping {md_file.name}: Could not parse 'Chat:' or 'Message:' body.")
                    continue
                
                if self.state.get('dry_run', Config.DRY_RUN):
                    self.logger.info(f"[DRY RUN] Would send WhatsApp to {chat_name}: {body[:30]}...")
                else:
                    self.logger.info(f"Sending approved WhatsApp to {chat_name}")
                    self.send_message(chat_name, body)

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
