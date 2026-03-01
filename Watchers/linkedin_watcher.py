"""
HamzAI LinkedIn Sentinel
Standardized LinkedIn watcher for HamzAI.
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

class LinkedInWatcher(BaseWatcher):
    """
    LinkedIn Sentinel for HamzAI.
    Monitors for messages, notifications, and connection requests.
    """
    def __init__(self):
        super().__init__(name="linkedin", interval=Config.CHECK_INTERVAL_LINKEDIN)
        self.session_path = Config.CONFIG / "linkedin_session"
        self.playwright = None
        self.browser = None
        self.page = None

    def _setup_browser(self):
        if self.page:
            return True
        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=False)
            
            state_file = self.session_path / "storage_state.json"
            context_args = {}
            if state_file.exists():
                context_args['storage_state'] = str(state_file)
            
            context = self.browser.new_context(
                **context_args,
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
                viewport={'width': 1280, 'height': 720}
            )
            self.page = context.new_page()
            self.page.goto('https://www.linkedin.com/feed/', wait_until='domcontentloaded')
            
            # Check for login (Wait for the nav bar)
            try:
                self.page.wait_for_selector('.global-nav', timeout=20000)
                self.logger.info("LinkedIn active")
                self.is_authenticated = True
                return True
            except PlaywrightTimeoutError:
                self.logger.warning("LinkedIn login required.")
                self.is_authenticated = False
                return False
        except Exception as e:
            self.logger.error(f"LinkedIn browser setup failed: {e}")
            return False

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Consolidates LinkedIn discovery into a list of update items."""
        if not self._setup_browser():
            return []

        updates = []
        # 1. Check Messages
        updates.extend(self._check_messages())
        # 2. Check Notifications (Simple count/badge for now)
        updates.extend(self._check_notifications())
        
        return updates

    def _check_messages(self) -> List[Dict[str, Any]]:
        msg_items = []
        try:
            self.page.goto('https://www.linkedin.com/messaging/', wait_until='networkidle')
            # Look for unread message indicators
            unread_chats = self.page.query_selector_all('.msg-conversation-listitem--unread')
            for chat in unread_chats:
                name_el = chat.query_selector('.msg-conversation-listitem__participant-names')
                snippet_el = chat.query_selector('.msg-conversation-listitem__subtitle')
                if name_el and snippet_el:
                    name = name_el.text_content().strip()
                    snippet = snippet_el.text_content().strip()
                    msg_id = hashlib.md5(f"LI_MSG_{name}_{snippet}".encode()).hexdigest()[:10]
                    msg_items.append({
                        "id": msg_id,
                        "type": "message",
                        "subject": f"LinkedIn Message: {name}",
                        "content": snippet,
                        "metadata": {"sender": name, "platform": "linkedin"}
                    })
        except Exception as e:
            self.logger.debug(f"LinkedIn message check failed: {e}")
        return msg_items

    def _check_notifications(self) -> List[Dict[str, Any]]:
        # For MVP, we just look for the notification badge count
        notif_items = []
        try:
            badge = self.page.query_selector('.global-nav__nav-item--notifications .notification-badge--show')
            if badge:
                count = badge.text_content().strip()
                notif_items.append({
                    "id": f"LI_NOTIF_{datetime.now().strftime('%Y%m%d%H')}",
                    "type": "notification",
                    "subject": "LinkedIn Notifications Pending",
                    "content": f"You have {count} new notifications on LinkedIn.",
                    "metadata": {"count": count, "platform": "linkedin"}
                })
        except:
            pass
        return notif_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"LINKEDIN_{item['type'].upper()}_{timestamp}.md"
        
        # All LinkedIn items currently go to Business or General
        domain = "Business"
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "linkedin"
type: "{item['type']}"
subject: "{item['subject']}"
domain: "{domain.lower()}"
status: "pending"
---

# LinkedIn {item['type'].capitalize()}: {item['subject']}

**Content:** {item['content']}

## Suggested Actions
- [ ] View on LinkedIn
- [ ] Draft response if it's a lead
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

    def create_post(self, content: str) -> bool:
        """Create a post on LinkedIn feed."""
        try:
            self.page.goto('https://www.linkedin.com/feed/', wait_until='networkidle')
            self.page.click('button:has-text("Start a post")')
            self.page.wait_for_selector('.ql-editor[contenteditable="true"]')
            self.page.fill('.ql-editor[contenteditable="true"]', content)
            time.sleep(1) # Give it a second to validate input
            self.page.click('button:has-text("Post")')
            time.sleep(3) # Wait for upload
            self.logger.info("Successfully posted to LinkedIn")
            return True
        except Exception as e:
            self.logger.error(f"Failed to post to LinkedIn: {e}")
            return False

    def process_approved(self):
        """Post content that the human has moved to Approved/LinkedIn/"""
        if not self._setup_browser(): return
        
        approved_dir = Config.VAULT_PATH / "Approved" / "LinkedIn"
        if not approved_dir.exists(): return
        
        for md_file in approved_dir.glob("*.md"):
            if md_file.name.lower() == "readme.md": continue
            try:
                content = md_file.read_text('utf-8')
                lines = content.split('\n')
                
                body_start = 0
                for i, line in enumerate(lines):
                    if line == "---" and i > 0:
                        body_start = i + 1
                        break
                        
                body = "\n".join(lines[body_start:]).strip()
                if "Content:" in body:
                    body = body.split("Content:")[1].strip()

                if not body:
                    self.logger.warning(f"Skipping {md_file.name}: Could not parse body.")
                    continue
                
                if self.state.get('dry_run', Config.DRY_RUN):
                    self.logger.info(f"[DRY RUN] Would post to LinkedIn: {body[:30]}...")
                else:
                    self.logger.info(f"Posting approved content to LinkedIn")
                    success = self.create_post(body)
                    if not success:
                        continue

                done_dir = Config.VAULT_PATH / "Done" / "LinkedIn"
                done_dir.mkdir(parents=True, exist_ok=True)
                md_file.rename(done_dir / md_file.name)
            except Exception as e:
                self.logger.error(f"Failed to process approved LinkedIn {md_file.name}: {e}")

    def run_once(self):
        super().run_once()
        self.process_approved()

    def stop(self):
        if self.browser:
            try:
                # ONLY save state if we actually reached an authenticated state
                if getattr(self, 'is_authenticated', False):
                    self.session_path.mkdir(parents=True, exist_ok=True)
                    self.page.context.storage_state(path=str(self.session_path / "storage_state.json"))
                    self.logger.info("Saved authenticated LinkedIn session.")
                self.browser.close()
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
    LinkedInWatcher().run()