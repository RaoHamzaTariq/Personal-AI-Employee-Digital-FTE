import time
import hashlib
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from Core.config import Config
from .base_watcher import BaseWatcher

class XWatcher(BaseWatcher):
    """
    X (Twitter) Sentinel for HamzAI (Gold Tier).
    Monitors X for mentions and engagements.
    """
    def __init__(self):
        super().__init__(name="x", interval=Config.CHECK_INTERVAL_WHATSAPP)
        self.platform = "x"
        self.keywords = ["urgent", "help", "order", "invoice", "HamzAI", "Atlas AI"]
        self.session_path = Config.CONFIG / "x_session"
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
            # CRITICAL: Hide automation fingerprint
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.page = context.new_page()
            # USE x.com directly and domcontentloaded
            self.page.goto('https://x.com/home', wait_until='domcontentloaded')
            
            # Check for login by looking for the post textarea
            try:
                self.page.wait_for_selector('div[data-testid="SideNav_NewTweet_Button"]', timeout=20000)
                self.is_authenticated = True
                return True
            except PlaywrightTimeoutError:
                self.logger.warning("X (Twitter) login required.")
                self.is_authenticated = False
                return False
        except Exception as e:
            self.logger.error(f"X browser setup failed: {e}")
            self.stop()
            return False

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """
        Simulated X media monitoring. 
        """
        detected_items = []
        # Simulate detecting a mention on Twitter (X)
        x_item = {
            "platform": "x",
            "user": "@TechCEO",
            "content": "Need an update on invoice #1234. @HamzAI help me out!",
            "timestamp": datetime.now().isoformat()
        }
        
        item_id = hashlib.md5(f"{x_item['platform']}_{x_item['user']}_{x_item['content']}".encode()).hexdigest()[:10]
        if item_id not in self.state["processed_ids"]:
            detected_items.append({
                "id": f"X_{item_id}",
                "subject": f"Social mention on X",
                "snippet": x_item['content'],
                "metadata": {
                    "platform": x_item['platform'],
                    "user": x_item['user'],
                    "timestamp": x_item['timestamp'],
                    "automation_status": "pending_triage"
                }
            })
        
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"X_{timestamp}_{item['id']}.md"
        
        domain = "Business" 
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "x_watcher"
platform: "x"
user: "{item['metadata']['user']}"
timestamp: "{item['metadata']['timestamp']}"
status: "pending"
---

# Social Media Action: X from {item['metadata']['user']}

**Content:** {item['snippet']}

## Recommended Next Steps
1. [ ] Analyze intent (Query? Complaint? Order?)
2. [ ] Generate draft response using Brand Voice
3. [ ] If invoice-related, trigger Odoo lookup
4. [ ] Schedule post/reply via X MCP
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

    def create_post(self, content: str) -> bool:
        """Create a post on X."""
        try:
            self.page.goto('https://x.com/compose/post', wait_until='domcontentloaded')
            self.page.wait_for_selector("[data-testid='tweetTextarea_0']", timeout=10000)
            
            # Fill content
            self.page.fill("[data-testid='tweetTextarea_0']", content)
            time.sleep(1)
            
            # Click Post
            self.page.click("[data-testid='tweetButton']")
            time.sleep(3) # Wait for UI confirmation
            
            self.logger.info("Successfully posted to X")
            return True
        except Exception as e:
            self.logger.error(f"Failed to post to X: {e}")
            return False

    def process_approved(self):
        """Send X posts that the human has moved to Approved/X/"""
        if not self._setup_browser(): return
        
        approved_dir = Config.VAULT_PATH / "Approved" / "X"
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
                if not body and "Content:" in content:
                    body = content.split("Content:")[1].strip()

                if not body:
                    self.logger.warning(f"Skipping {md_file.name}: Could not parse body.")
                    continue
                
                if self.state.get('dry_run', Config.DRY_RUN):
                    self.logger.info(f"[DRY RUN] Would post to X: {body[:30]}...")
                else:
                    self.logger.info(f"Posting approved content to X natively")
                    success = self.create_post(body)
                    if not success:
                        continue
                            
                done_dir = Config.VAULT_PATH / "Done" / "X"
                done_dir.mkdir(parents=True, exist_ok=True)
                md_file.rename(done_dir / md_file.name)
            except Exception as e:
                self.logger.error(f"Failed to process approved X {md_file.name}: {e}")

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
                    self.logger.info("Saved authenticated X session.")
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
    XWatcher().run()
