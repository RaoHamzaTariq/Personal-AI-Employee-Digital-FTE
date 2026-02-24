"""
StructAI WhatsApp Sentinel
Standardized WhatsApp watcher for StructAI.
"""

import time
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from Core.config import Config
from .base_watcher import BaseWatcher

class WhatsAppWatcher(BaseWatcher):
    """
    WhatsApp Sentinel for StructAI.
    Monitors for messages with keywords and emits detection events.
    """
    def __init__(self):
        # WhatsApp interval is usually shorter for responsiveness
        super().__init__(name="whatsapp", interval=Config.CHECK_INTERVAL_WHATSAPP)
        self.session_path = Config.CONFIG / "whatsapp_session"
        self.keywords = ['urgent', 'invoice', 'payment', 'pricing', 'help', 'asap']
        self.playwright = None
        self.browser = None
        self.page = None

    def _setup_browser(self):
        """Initialize Playwright and navigate to WhatsApp Web."""
        if self.page:
            return True
        
        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=False)
            
            # Load storage state if it exists
            state_file = self.session_path / "storage_state.json"
            context_args = {}
            if state_file.exists():
                context_args['storage_state'] = str(state_file)
            
            context = self.browser.new_context(**context_args)
            self.page = context.new_page()
            self.page.goto('https://web.whatsapp.com/', wait_until='networkidle')
            
            # Check for login (Wait for the chat list)
            try:
                self.page.wait_for_selector('div[data-testid="chat-list"]', timeout=15000)
                self.logger.info("WhatsApp Web active")
                return True
            except PlaywrightTimeoutError:
                self.logger.warning("QR Code detection required or network slow.")
                return False
        except Exception as e:
            self.logger.error(f"Browser setup failed: {e}")
            return False

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Scan for chats with matching keywords in snippets."""
        if not self._setup_browser():
            return []

        detected_items = []
        try:
            # Look for conversation snippets
            chats = self.page.query_selector_all('div[data-testid="conversation"]')
            for chat in chats:
                try:
                    chat_name_el = chat.query_selector('div[data-testid="cell-frame-title"]')
                    snippet_el = chat.query_selector('div[data-testid="conversation-snippet"]')
                    
                    if not chat_name_el or not snippet_el:
                        continue
                        
                    chat_name = chat_name_el.text_content().strip()
                    snippet = snippet_el.text_content().strip().lower()
                    
                    matches = [kw for kw in self.keywords if kw in snippet]
                    if matches:
                        # Create unique ID for the snippet to avoid duplicates
                        msg_hash = hashlib.md5(f"{chat_name}_{snippet}".encode()).hexdigest()[:10]
                        detected_items.append({
                            "id": f"WA_{msg_hash}",
                            "subject": f"Message from {chat_name}",
                            "snippet": snippet,
                            "metadata": {
                                "chat_name": chat_name,
                                "keywords": matches
                            }
                        })
                except:
                    continue
        except Exception as e:
            self.logger.error(f"WhatsApp scan error: {e}")
        
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        """Create the .md file in the vault."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"WHATSAPP_{timestamp}_{item['metadata']['chat_name'][:10]}.md"
        
        # Determine domain (keyword based)
        domain = "Business" if any(x in item['snippet'] for x in ['invoice', 'payment', 'pricing']) else "General"
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "whatsapp"
subject: "{item['subject']}"
chat_name: "{item['metadata']['chat_name']}"
domain: "{domain.lower()}"
status: "pending"
---

# WhatsApp Action: {item['metadata']['chat_name']}

**Summary:** {item['snippet']}
**Keywords:** {', '.join(item['metadata']['keywords'])}

## Suggested Actions
- [ ] Open WhatsApp and reply
- [ ] Log contact details in Context Engine
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

    def stop(self):
        """Cleanup browser resources."""
        if self.browser:
            try:
                # Save session state before closing
                self.session_path.mkdir(parents=True, exist_ok=True)
                self.page.context.storage_state(path=str(self.session_path / "storage_state.json"))
                self.browser.close()
            except:
                pass
        if self.playwright:
            self.playwright.stop()
        self.running = False

if __name__ == "__main__":
    WhatsAppWatcher().run()