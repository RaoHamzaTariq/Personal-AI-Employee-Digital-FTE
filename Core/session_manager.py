import os
import sys
import logging
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from Core.config import Config

logger = logging.getLogger("HamzAI.SessionManager")

class SessionManager:
    """
    Handles interactive browser logins and persistent session storage
    for 5 engagement platforms.
    """
    PLATFORMS = {
        "whatsapp": {
            "url": "https://web.whatsapp.com/",
            "session_path": Config.CONFIG / "whatsapp_session",
            "login_selector": "canvas" # QR code canvas
        },
        "facebook": {
            "url": "https://www.facebook.com/",
            "session_path": Config.CONFIG / "facebook_session",
            "login_selector": 'div[role="navigation"]'
        },
        "linkedin": {
            "url": "https://www.linkedin.com/feed/",
            "session_path": Config.CONFIG / "linkedin_session",
            "login_selector": ".global-nav"
        },
        "x": {
            "url": "https://x.com/home",
            "session_path": Config.CONFIG / "x_session",
            "login_selector": 'div[data-testid="SideNav_NewTweet_Button"]'
        }
    }

    @classmethod
    def login(cls, platform_name: str):
        if platform_name not in cls.PLATFORMS:
            print(f"[-] Error: Unsupported platform '{platform_name}'")
            return False

        platform = cls.PLATFORMS[platform_name]
        session_dir = platform["session_path"]
        session_dir.mkdir(parents=True, exist_ok=True)
        state_file = session_dir / "storage_state.json"

        print(f"[*] Launching interactive login for {platform_name.capitalize()}...")
        print(f"[*] URL: {platform['url']}")
        print(f"[*] Session will be saved to: {state_file}")
        
        with sync_playwright() as p:
            # SWITCH TO PERSISTENT CONTEXT (Essential for WhatsApp IndexedDB)
            print(f"[*] Launching persistent browser for {platform_name.capitalize()}...")
            
            context = p.chromium.launch_persistent_context(
                user_data_dir=str(session_dir),
                headless=False,
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
                viewport={'width': 1280, 'height': 720}
            )
            
            # CRITICAL: Hide automation fingerprint
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            page = context.pages[0] if context.pages else context.new_page()
            
            try:
                page.goto(platform["url"], wait_until='domcontentloaded')
                
                print("\n" + "="*50)
                print(f"PLEASE LOG IN TO {platform_name.upper()} IN THE OPENED BROWSER.")
                print("Once you are logged in and seeing your feed/messages,")
                print("come back here and press [ENTER] to save and exit.")
                print("="*50 + "\n")
                
                input("Press [ENTER] to save the session and close the browser...")
                
                # Context saves automatically on close
                print(f"[+] SUCCESS: {platform_name.capitalize()} profile updated!")
                context.close()
                return True
                
            except Exception as e:
                print(f"[-] Error during login: {e}")
                browser.close()
                return False

if __name__ == "__main__":
    # Test stub
    if len(sys.argv) > 1:
        SessionManager.login(sys.argv[1].lower())
    else:
        print("Usage: python session_manager.py <platform>")
