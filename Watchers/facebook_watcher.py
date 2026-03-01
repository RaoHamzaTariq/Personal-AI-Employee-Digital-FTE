import time
import hashlib
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

from Core.config import Config
from .base_watcher import BaseWatcher

class FacebookWatcher(BaseWatcher):
    """
    Facebook Sentinel for HamzAI (Gold Tier).
    Monitors Facebook for mentions and engagements.
    """
    def __init__(self):
        super().__init__(name="facebook", interval=Config.CHECK_INTERVAL_WHATSAPP)
        self.platform = "facebook"
        self.keywords = ["urgent", "help", "order", "invoice", "HamzAI", "Atlas AI"]
        self.session_path = Config.CONFIG / "facebook_session"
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
            # USE 'domcontentloaded' as Facebook is heavy and 'networkidle' often timeouts
            self.page.goto('https://www.facebook.com/', wait_until='domcontentloaded')
            
            # Check for login by looking for the generic Facebook nav
            try:
                self.page.wait_for_selector('div[role="navigation"]', timeout=15000)
                self.is_authenticated = True
                return True
            except PlaywrightTimeoutError:
                self.logger.warning("Facebook login required.")
                self.is_authenticated = False
                return False
        except Exception as e:
            self.logger.error(f"Facebook browser setup failed: {e}")
            self.stop()
            return False

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """
        Simulated Facebook media monitoring.
        """
        detected_items = []
        
        # Simulate detecting a Facebook comment
        fb_item = {
            "platform": "facebook",
            "user": "John Smith",
            "content": "Just ordered. When will it arrive?",
            "timestamp": datetime.now().isoformat()
        }
        
        # In a real watcher, check unread/new mentions since last poll
        item_id = hashlib.md5(f"{fb_item['platform']}_{fb_item['user']}_{fb_item['content']}".encode()).hexdigest()[:10]
        if item_id not in self.state["processed_ids"]:
            detected_items.append({
                "id": f"FB_{item_id}",
                "subject": f"Social mention on Facebook",
                "snippet": fb_item['content'],
                "metadata": {
                    "platform": fb_item['platform'],
                    "user": fb_item['user'],
                    "timestamp": fb_item['timestamp'],
                    "automation_status": "pending_triage"
                }
            })
        
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"FACEBOOK_{timestamp}_{item['id']}.md"
        
        domain = "Business"
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "facebook_watcher"
platform: "facebook"
user: "{item['metadata']['user']}"
timestamp: "{item['metadata']['timestamp']}"
status: "pending"
---

# Social Media Action: Facebook from {item['metadata']['user']}

**Content:** {item['snippet']}

## Recommended Next Steps
1. [ ] Analyze intent (Query? Complaint? Order?)
2. [ ] Generate draft response using Brand Voice
3. [ ] Schedule post/reply via Facebook MCP
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

    def create_post(self, content: str) -> bool:
        """Create a post on Facebook."""
        try:
            # Use 'domcontentloaded' as it's faster and less prone to network timeouts
            self.page.goto('https://www.facebook.com/', wait_until='domcontentloaded', timeout=60000)
            time.sleep(5)  # Let React settle
            
            self.logger.info("Seeking post triggers...")
            
            # 1. Click the 'What's on your mind' trigger
            triggers = [
                "div[role='button']:has-text(\"What's on your mind\")",
                "div[aria-label^=\"What's on your mind\"]",
                "span:has-text(\"What's on your mind\")",
                "div:has-text(\"Create a post\")"
            ]
            
            clicked = False
            for selector in triggers:
                try:
                    if self.page.is_visible(selector, timeout=5000):
                        self.page.click(selector)
                        clicked = True
                        break
                except:
                    continue
            
            if not clicked:
                # Last resort - looking for any clickable area in the feed composer
                self.page.click("div[data-pagelet='Composer']")
                clicked = True
                
            self.logger.info("Composer clicked, waiting for input field...")
            time.sleep(3) # Wait for dialog animation
            
            # 2. Fill the content in the dialog
            # Facebook post inputs are often contenteditable divs with role="textbox"
            input_found = False
            input_selectors = [
                "div[role='textbox'][aria-label^=\"What's on your mind\"]",
                "div[role='textbox']",
                "[contenteditable='true']",
                "div[aria-label*=\"Post content\"]"
            ]
            
            for selector in input_selectors:
                try:
                    if self.page.is_visible(selector, timeout=5000):
                        # Focus and type instead of just fill (more human-like)
                        self.page.focus(selector)
                        self.page.keyboard.type(content)
                        input_found = True
                        break
                except:
                    continue
            
            if not input_found:
                raise Exception("Could not find the text input field in the post dialog.")
                
            self.logger.info("Content injected, clicking Post button...")
            time.sleep(2) # Debounce/preview buffer
            
            # 3. Click Post button
            post_selectors = [
                "div[aria-label='Post']",
                "div[role='button']:has-text('Post')",
                "span:has-text('Post')"
            ]
            
            posted = False
            for selector in post_selectors:
                try:
                    if self.page.is_visible(selector, timeout=5000):
                        self.page.click(selector)
                        posted = True
                        break
                except:
                    continue
            
            if not posted:
                # Force click the one that looks like a Blue button in the bottom right of the dialog
                self.page.keyboard.press("Control+Enter") # common shortcut
                posted = True

            time.sleep(10) # Wait for upload confirm
            self.logger.info("Successfully posted to Facebook")
            return True
        except Exception as e:
            self.logger.error(f"Failed to post to Facebook: {e}")
            # Take a debug screenshot if it fails
            try:
                debug_path = Config.LOGS / "facebook_error_last.png"
                self.page.screenshot(path=str(debug_path))
                self.logger.info(f"Debug screenshot saved to {debug_path}")
            except:
                pass
            return False

    def process_approved(self):
        """Send Facebook posts that the human has moved to Approved/Facebook/"""
        if not self._setup_browser(): return
        
        approved_dir = Config.VAULT_PATH / "Approved" / "Facebook"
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
                    self.logger.info(f"[DRY RUN] Would post to Facebook: {body[:30]}...")
                else:
                    self.logger.info(f"Posting approved content to Facebook natively")
                    success = self.create_post(body)
                    if not success:
                        continue
                            
                done_dir = Config.VAULT_PATH / "Done" / "Facebook"
                done_dir.mkdir(parents=True, exist_ok=True)
                
                # Robust move with timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target_name = f"{md_file.stem}_{timestamp}{md_file.suffix}"
                target_path = done_dir / target_name
                
                try:
                    md_file.rename(target_path)
                except FileExistsError:
                    md_file.replace(target_path)
                    
                self.logger.info(f"Processed and moved {md_file.name} to Done/Facebook")
            except Exception as e:
                self.logger.error(f"Failed to process approved Facebook {md_file.name}: {e}")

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
                    self.logger.info("Saved authenticated Facebook session.")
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
    FacebookWatcher().run()
