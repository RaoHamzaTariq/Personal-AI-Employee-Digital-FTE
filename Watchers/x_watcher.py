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
            # Revert to standard launch as persistent context interferes with X's login buttons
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
            
            # Hide automation fingerprint
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.page = context.new_page()
            
            self.page.goto('https://x.com/home', wait_until='domcontentloaded', timeout=60000)
            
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
                    if self.page.is_visible(selector, timeout=2000):
                        is_logged_in = True
                        break
                except:
                    continue
            
            if not is_logged_in:
                self.logger.warning("X (Twitter) session not found. Please log in manually now. Waiting 60s...")
                try:
                    # Wait for any of the home indicators
                    self.page.wait_for_selector('div[data-testid="SideNav_NewTweet_Button"], nav[role="navigation"]', timeout=60000)
                    is_logged_in = True
                    self.logger.info("Manual login detected for X!")
                except PlaywrightTimeoutError:
                    self.logger.error("X manual login timeout after 60s.")
                    is_logged_in = False

            if is_logged_in:
                self.is_authenticated = True
                self.logger.info("X (Twitter) session authenticated.")
                return True
            else:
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
        """Create a post on X using resilient keyboard-driven logic."""
        try:
            self.logger.info("Navigating to X Home for resilient posting...")
            self.page.goto('https://x.com/home', wait_until='domcontentloaded', timeout=60000)
            time.sleep(5)
            
            # 1. Open Composer via Keyboard Shortcut 'n'
            self.logger.info("Opening composer via shortcut 'n'...")
            self.page.keyboard.press("n")
            time.sleep(3)
            
            # Ensure the modal is actually there
            input_found = False
            for selector in ["[data-testid='tweetTextarea_0']", "div[role='textbox']"]:
                if self.page.is_visible(selector, timeout=5000):
                    self.page.focus(selector)
                    # Clear any residue
                    self.page.keyboard.press("Control+a")
                    self.page.keyboard.press("Backspace")
                    # Type content
                    self.page.keyboard.type(content)
                    input_found = True
                    break
            
            if not input_found:
                # Fallback to direct navigation if shortcut failed
                self.logger.warning("Shortcut 'n' failed, falling back to direct compose URL.")
                self.page.goto('https://x.com/compose/post', wait_until='domcontentloaded')
                time.sleep(5)
                self.page.keyboard.type(content)

            self.logger.info("Content injected. Waiting for UI state to stabilize...")
            time.sleep(3)
            
            # 2. Submit via Ctrl+Enter
            self.logger.info("Submitting post via Ctrl+Enter...")
            self.page.keyboard.press("Control+Enter")
            
            # 3. VERIFICATION LOOP
            self.logger.info("Waiting for X submission to process...")
            time.sleep(5)
            
            # Check for immediate success toast/duplicate error
            success_verified = False
            try:
                # X's common success selectors
                toast = self.page.query_selector("[data-testid='toast']")
                if toast:
                    text = toast.text_content().lower()
                    if any(term in text for term in ["sent", "tweeted", "posted"]):
                        self.logger.info(f"X Post Confirmed via toast: {text}")
                        success_verified = True
                    elif "already posted" in text or "duplicate" in text:
                        self.logger.warning("Post appears to be a duplicate, marking as handled.")
                        success_verified = True
                    elif "something went wrong" in text or "couldn't send" in text:
                        self.logger.error("X Reported an error during posting.")
                        return False
            except:
                pass

            if not success_verified:
                # REFRESH CHECK: If it sent, the composer will be gone after refresh.
                self.logger.info("Performing Refresh-Verification...")
                self.page.reload(wait_until='domcontentloaded')
                time.sleep(5)
                
                # Check for error indicators in the content
                error_indicators = ["something went wrong", "couldn't send"]
                content_text = self.page.content().lower()
                if any(err in content_text for err in error_indicators):
                    self.logger.error("X reported an error after refresh.")
                    return False

                # If we are on Home and no composer is visible, it's a win
                is_home = "/home" in self.page.url
                is_composer_active = self.page.is_visible("[data-testid='tweetTextarea_0']", timeout=2000)
                
                if is_home and not is_composer_active:
                    self.logger.info("Verification Success: Composer cleared and home feed visible.")
                    success_verified = True
                else:
                    self.logger.warning("Verification inconclusive. Checking for text residue...")
                    # If the content we tried to post is still visible in a dialog/modal, it definitely failed
                    snippet = content[:30].lower()
                    if self.page.is_visible(f"div[role='dialog']:has-text('{snippet}')", timeout=2000):
                        self.logger.error("X Post Failure: Text still found in compose dialog.")
                        success_verified = False
                    else:
                        # Success fallback: If we are on Home and the text is NOT in a recovered draft
                        self.logger.info("No residue found. Concluding post was successful.")
                        success_verified = True

            if success_verified:
                self.logger.info("X post submission confirmed.")
                return True
            else:
                self.logger.error("X post verification failed.")
                debug_path = Config.LOGS / f"x_final_fail_{int(time.time())}.png"
                self.page.screenshot(path=str(debug_path))
                return False

        except Exception as e:
            self.logger.error(f"X Post Exception: {e}")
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

                # Extract post details from frontmatter
                frontmatter_start = -1
                frontmatter_end = -1

                for i, line in enumerate(lines):
                    if line.strip() == '---':
                        if frontmatter_start == -1:
                            frontmatter_start = i
                        elif frontmatter_end == -1:
                            frontmatter_end = i
                            break

                # Extract the actual post content (after frontmatter and content section header)
                body = ""
                if frontmatter_end != -1:
                    # Look for the "## Content" section
                    content_start = -1
                    content_lines = lines[frontmatter_end+1:]
                    for i, line in enumerate(content_lines):
                        if line.strip() == "## Content":
                            content_start = i + 1
                            break

                    if content_start != -1:
                        # Extract everything after "## Content" until the next header
                        for line in content_lines[content_start:]:
                            if line.strip().startswith("## "):
                                break
                            body += line + "\n"

                body = body.strip()

                if not body:
                    self.logger.warning(f"Skipping {md_file.name}: Could not parse body.")
                    continue
                
                if self.state.get('dry_run', Config.DRY_RUN):
                    self.logger.info(f"[DRY RUN] Would post to X: {body[:30]}...")
                    # For dry run, still move to Done since it's just simulation
                    success = True
                else:
                    self.logger.info(f"Posting approved content to X natively")
                    success = self.create_post(body)

                if success:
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

                    self.logger.info(f"POST SUCCESSFUL: Published content from {md_file.name} to X and moved to Done/X")
                else:
                    self.logger.error(f"POST FAILED: Could not publish {md_file.name} to X. File kept in Approved/X for retry.")
            except Exception as e:
                self.logger.error(f"Failed to process approved X {md_file.name}: {e}")

    def run_once(self):
        super().run_once()
        self.process_approved()

    def stop(self):
        if self.browser:
            try:
                # Save state if authenticated
                if getattr(self, 'is_authenticated', False) and self.page:
                    self.session_path.mkdir(parents=True, exist_ok=True)
                    self.page.context.storage_state(path=str(self.session_path / "storage_state.json"))
                    self.logger.info("Saved authenticated X session.")
                self.browser.close()
                self.logger.info("X browser closed.")
            except Exception as e:
                self.logger.error(f"Error closing X browser: {e}")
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
