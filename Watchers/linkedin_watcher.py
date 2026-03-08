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
            # CRITICAL: Hide automation fingerprint
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.page = context.new_page()
            
            # Start navigation
            self.page.goto('https://www.linkedin.com/feed/', wait_until='domcontentloaded', timeout=60000)
            time.sleep(5) # Let dynamic elements settle
            
            # Check for login via multiple indicators
            login_indicators = [
                '.global-nav',
                '[data-test-global-nav-search-v2-input]',
                'li.global-nav__nav-item',
                '.feed-identity-module'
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
                self.logger.info("LinkedIn session authenticated.")
                return True
            else:
                self.logger.warning("LinkedIn login required or page failed to load.")
                # Capture for debug
                debug_path = Config.LOGS / "linkedin_auth_failure.png"
                self.page.screenshot(path=str(debug_path))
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
            self.page.goto('https://www.linkedin.com/feed/', wait_until='domcontentloaded', timeout=60000)
            time.sleep(5)  # Let dynamic elements settle
            
            # 1. Trigger the composer
            trigger_selectors = [
                "button:has-text('Start a post')",
                ".share-box-feed-entry__trigger",
                "button.artdeco-button--tertiary.share-box-feed-entry__trigger"
            ]
            
            triggered = False
            for selector in trigger_selectors:
                try:
                    if self.page.is_visible(selector, timeout=5000):
                        self.page.click(selector)
                        triggered = True
                        break
                except:
                    continue
                    
            if not triggered:
                raise Exception("Could not find/trigger the LinkedIn post composer.")
            
            self.logger.info("LinkedIn composer triggered, waiting for editor to load...")

            # 2. Seek the text area with a robust loop
            input_selectors = [
                ".ql-editor[contenteditable='true']",
                "div.editor-content",
                ".editor-container",
                "div[role='textbox'][aria-label^='Post text']"
            ]
            
            input_found = False
            # LinkedIn often shows a centered spinner, we need to wait for it.
            for attempt in range(3):
                for selector in input_selectors:
                    try:
                        if self.page.is_visible(selector, timeout=10000):
                            self.logger.info(f"Found LinkedIn editor: {selector}")
                            self.page.click(selector) # Click specifically to focus
                            # Sometimes fill() is better for large chunks, but type() triggers events
                            self.page.keyboard.type(content)
                            
                            # CRITICAL: Trigger input events to enable the 'Post' button
                            time.sleep(1)
                            self.page.keyboard.press(" ")
                            self.page.keyboard.press("Backspace")
                            time.sleep(1)
                            
                            # FINAL ATTEMPT to focus
                            self.page.click(selector)
                            
                            input_found = True
                            break
                    except:
                        continue
                if input_found: break
                self.logger.info(f"Retrying editor find (Attempt {attempt+1})...")
                time.sleep(3)
            
            if not input_found:
                # Capture for debug before failing
                res_path = Config.LOGS / f"linkedin_editor_not_found_{int(time.time())}.png"
                self.page.screenshot(path=str(res_path))
                raise Exception("Could not find the LinkedIn post editor after retries.")
                
            self.logger.info("Content injected into LinkedIn composer.")
            time.sleep(3) # Let the 'Post' button enable itself
            
            # 3. Click the Post button
            post_selectors = [
                 # Be very specific with button types
                "button.share-actions__primary-action",
                "button:has-text('Post')",
                ".share-actions__primary-action",
                "div.share-box_actions button",
                "[data-test-share-box-post-button]"
            ]
            
            posted = False
            self.logger.info("Scanning for active LinkedIn Post button...")
            
            for attempt in range(4):
                for selector in post_selectors:
                    try:
                        # Re-scan every time to catch enabled button
                        button = self.page.wait_for_selector(selector, state="visible", timeout=3000)
                        if button:
                            # Check aria-disabled
                            is_disabled = button.get_attribute("aria-disabled") == "true"
                            if not is_disabled:
                                self.logger.info(f"Clicking LinkedIn Post button (Attempt {attempt+1}): {selector}")
                                button.click(force=True)
                                posted = True
                                break
                            else:
                                self.logger.debug(f"LinkedIn button {selector} is found but aria-disabled=true.")
                        if posted: break
                    except:
                        pass # Continue to next selector or retry
                if posted: break
                self.logger.info(f"Retrying Post button search/enable (Attempt {attempt+1})...")
                # Try clicking the editor again to re-enable things
                try: self.page.click(".ql-editor[contenteditable='true']", timeout=2000)
                except: pass
                time.sleep(3)
            
            if not posted:
                # Last resort Ctrl+Enter
                self.logger.info("Clicks failed to find active button, attempting Ctrl+Enter fallback.")
                try:
                    self.page.focus(".ql-editor[contenteditable='true']")
                    self.page.keyboard.press("Control+Enter")
                    posted = True 
                    time.sleep(2)
                except:
                    pass

            # 4. VERIFICATION - Wait for transition and check for BOTH success toast and composer hidden
            self.logger.info("Verifying LinkedIn post submission...")
            
            # Primary success indicators:
            # 1. Composer hidden
            # 2. Success toast appears
            # 3. URL might change (though LinkedIn often stays on /feed/)
            
            success_verified = False
            for i in range(10): # 10 seconds total
                try:
                    # Check for success toast
                    toast = self.page.query_selector(".artdeco-toast-item--success, .artdeco-inline-feedback--success")
                    if toast:
                        self.logger.info("LinkedIn success toast detected!")
                        success_verified = True
                        break
                        
                    # Check if composer is still visible
                    is_visible = self.page.is_visible(".ql-editor[contenteditable='true']", timeout=1000)
                    if not is_visible:
                        self.logger.info("LinkedIn composer is now hidden.")
                        success_verified = True
                        break
                except:
                    pass
                time.sleep(1)

            if success_verified:
                self.logger.info("LinkedIn post submission confirmed.")
                return True
            else:
                self.logger.error("LinkedIn post verification failed: No success indicators found.")
                res_path = Config.LOGS / f"linkedin_verify_fail_{int(time.time())}.png"
                self.page.screenshot(path=str(res_path))
                return False

        except Exception as e:
            self.logger.error(f"Failed to post to LinkedIn: {e}")
            try:
                debug_path = Config.LOGS / "linkedin_post_exception.png"
                self.page.screenshot(path=str(debug_path))
            except:
                pass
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
                    self.logger.info(f"[DRY RUN] Would post to LinkedIn: {body[:30]}...")
                    # For dry run, still move to Done since it's just simulation
                    success = True
                else:
                    self.logger.info(f"Posting approved content to LinkedIn")
                    success = self.create_post(body)

                if success:
                    done_dir = Config.VAULT_PATH / "Done" / "LinkedIn"
                    done_dir.mkdir(parents=True, exist_ok=True)

                    # Robust move with timestamp
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    target_name = f"{md_file.stem}_{timestamp}{md_file.suffix}"
                    target_path = done_dir / target_name

                    try:
                        md_file.rename(target_path)
                    except FileExistsError:
                        md_file.replace(target_path)

                    self.logger.info(f"Processed and moved {md_file.name} to Done/LinkedIn")
                else:
                    self.logger.error(f"Failed to post to LinkedIn: {md_file.name}. File kept in Approved/LinkedIn for retry.")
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