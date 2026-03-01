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
            # Launch browser in headful mode for user interaction
            browser = p.chromium.launch(headless=False)
            
            # Load existing state if it exists
            context_args = {}
            if state_file.exists():
                context_args["storage_state"] = str(state_file)
            
            context = browser.new_context(**context_args)
            page = context.new_page()
            
            try:
                page.goto(platform["url"])
                
                print("\n" + "="*50)
                print(f"PLEASE LOG IN TO {platform_name.upper()} IN THE OPENED BROWSER.")
                print("Once you are logged in and seeing your feed/messages,")
                print("come back here and press [ENTER] to save the session.")
                print("="*50 + "\n")
                
                input("Press [ENTER] to save the session and close the browser...")
                
                # Save the state
                context.storage_state(path=str(state_file))
                print(f"[+] SUCCESS: Session saved for {platform_name.capitalize()}!")
                
                browser.close()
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
