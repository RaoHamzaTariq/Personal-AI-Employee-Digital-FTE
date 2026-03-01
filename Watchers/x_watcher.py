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
            
            # Start navigation
            self.page.goto('https://x.com/home', wait_until='domcontentloaded', timeout=60000)
            time.sleep(5) # Let dynamic elements load
            
            # Check for login via multiple indicators
            login_indicators = [
                'div[data-testid="SideNav_NewTweet_Button"]',
                'nav[role="navigation"]',
                '[data-testid="AppTabBar_Home_Link"]',
                'div[data-testid="primaryColumn"]'
            ]
            
            is_logged_in = False
            for selector in login_indicators:
                try:
                    if self.page.is_visible(selector, timeout=5000):
                        is_logged_in = True
                        break
                except:
                    continue
            
            if is_logged_in:
                self.is_authenticated = True
                self.logger.info("X (Twitter) session authenticated.")
                return True
            else:
                self.logger.warning("X (Twitter) login required or page failed to load.")
                # Capture for debug
                debug_path = Config.LOGS / "x_auth_failure.png"
                self.page.screenshot(path=str(debug_path))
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
            self.page.goto('https://x.com/compose/post', wait_until='domcontentloaded', timeout=60000)
            time.sleep(5)  # Let dynamic elements settle
            
            # 1. Seek the text area
            input_selectors = [
                "[data-testid='tweetTextarea_0']",
                "div[role='textbox'][aria-label^='Post text']",
                "div[contenteditable='true']"
            ]
            
            input_found = False
            for selector in input_selectors:
                try:
                    if self.page.is_visible(selector, timeout=5000):
                        self.page.focus(selector)
                        self.page.keyboard.type(content)
                        input_found = True
                        break
                except:
                    continue
            
            if not input_found:
                raise Exception("Could not find the tweet text area.")
                
            self.logger.info("Content successfully injected into X composer.")
            time.sleep(3) # Let the 'Post' button enable itself
            
            # 2. Click the Post button
            post_selectors = [
                "[data-testid='tweetButton']",
                "[data-testid='tweetButtonInline']",
                "div[aria-label='Post']",
                "div[role='button']:has-text('Post')",
                "span:has-text('Post')"
            ]
            
            posted = False
            self.logger.info("Scanning for active Post button...")
            
            # X sometimes needs 2-3 clicks if React is busy
            for attempt in range(3):
                for selector in post_selectors:
                    try:
                        buttons = self.page.query_selector_all(selector)
                        for button in buttons:
                            if button and button.is_visible():
                                is_disabled = button.get_attribute("aria-disabled") == "true"
                                if not is_disabled:
                                    self.logger.info(f"Clicking Post button (Attempt {attempt+1}): {selector}")
                                    button.click(force=True)
                                    posted = True
                                    time.sleep(2) # Wait to see if it closes
                                    break
                                else:
                                    self.logger.debug(f"Post button {selector} is still disabled.")
                        if posted: break
                    except:
                        continue
                if posted: break
                time.sleep(2)
            
            if not posted:
                self.logger.info("Standard clicks failed/disabled, attempting keyboard shortcut Ctrl+Enter.")
                self.page.keyboard.press("Control+Enter")
                posted = True 
                
            # 3. VERIFICATION
            self.logger.info("Verifying post submission...")
            time.sleep(5)
            
            # Final check - composer should be gone or URL changed
            is_composer_visible = False
            try:
                is_composer_visible = self.page.is_visible("[data-testid='tweetTextarea_0']", timeout=2000)
            except:
                pass

            if not is_composer_visible or "/compose/post" not in self.page.url:
                self.logger.info("Composer closed or URL changed. Post presumed successful.")
                time.sleep(5) # Final buffer for success
                return True
            else:
                self.logger.error("Post verification failed: Composer is still visible.")
                res_path = Config.LOGS / f"x_post_fail_debug_{int(time.time())}.png"
                self.page.screenshot(path=str(res_path))
                # Last resort - extreme force
                try:
                    self.page.get_by_text("Post", exact=True).first.click(force=True)
                    time.sleep(5)
                    if not self.page.is_visible("[data-testid='tweetTextarea_0']", timeout=2000):
                        return True
                except:
                    pass
                return False

        except Exception as e:
            self.logger.error(f"Failed to post to X: {e}")
            try:
                debug_path = Config.LOGS / "x_post_exception.png"
                self.page.screenshot(path=str(debug_path))
            except:
                pass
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
                
                # Robust move with timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                target_name = f"{md_file.stem}_{timestamp}{md_file.suffix}"
                target_path = done_dir / target_name
                
                try:
                    md_file.rename(target_path)
                except FileExistsError:
                    md_file.replace(target_path)
                
                self.logger.info(f"Processed and moved {md_file.name} to Done/X")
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
