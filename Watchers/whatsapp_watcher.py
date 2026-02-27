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
            self.browser = self.playwright.chromium.launch(headless=False)
            state_file = self.session_path / "storage_state.json"
            context_args = {}
            if state_file.exists():
                context_args['storage_state'] = str(state_file)
            context = self.browser.new_context(**context_args)
            self.page = context.new_page()
            self.page.goto('https://web.whatsapp.com/', wait_until='networkidle')
            try:
                self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=30000)
                return True
            except PlaywrightTimeoutError:
                self.logger.warning("WhatsApp login pending...")
                return False
        except Exception as e:
            self.logger.error(f"Browser setup failed: {e}")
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

if __name__ == "__main__":
    WhatsAppWatcher().run()
