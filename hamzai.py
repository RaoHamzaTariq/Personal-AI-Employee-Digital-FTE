"""
HamzAI Command Center
Bespoke CLI for managing HamzAI.
"""

import argparse
import sys
import os
from pathlib import Path
import json
from datetime import datetime
import time

from Core.config import Config

class HamzAICLI:
    def __init__(self):
        self.version = "2.0.0-gold"
        self.parser = argparse.ArgumentParser(description=f"HamzAI Command Center v{self.version}")
        self._setup_args()

    def _setup_args(self):
        subparsers = self.parser.add_subparsers(dest="command", help="HamzAI commands")

        # Pulse (Status/Health)
        pulse = subparsers.add_parser("pulse", help="Check system health and sentinel status")
        
        # Triage (Force scan)
        triage = subparsers.add_parser("triage", help="Trigger an immediate scan of all sentinels")

        # Report (Strategy)
        report = subparsers.add_parser("report", help="Generate a strategic status report")

        # Run (Targeted Sentinel)
        run = subparsers.add_parser("run", help="Run a specific sentinel once")
        run.add_argument("sentinel", choices=["gmail", "whatsapp", "linkedin", "facebook", "x", "file", "all"], help="The sentinel to run")

        # Login (Session Management)
        login = subparsers.add_parser("login", help="Interactively log in to a platform and save session")
        login.add_argument("platform", choices=["whatsapp", "facebook", "linkedin", "x"], help="The platform to log in to")

    def run(self):
        args = self.parser.parse_args()
        
        if not args.command:
            self.parser.print_help()
            return

        print(f"--- HamzAI Control Hub [v{self.version}] ---")
        
        if args.command == "pulse":
            self.do_pulse()
        elif args.command == "triage":
            self.do_triage()
        elif args.command == "report":
            self.do_report()
        elif args.command == "run":
            self.do_run(args.sentinel)
        elif args.command == "login":
            self.do_login(args.platform)

    def do_pulse(self):
        print("[*] Scanning Sentinel Pulse States...")
        sentinels = ["gmail", "whatsapp", "linkedin", "file"]
        now = time.time()
        
        for s in sentinels:
            state_file = Config.CONFIG / f"state_{s}.json"
            if state_file.exists():
                try:
                    state = json.loads(state_file.read_text())
                    last_check = state.get("last_check", 0)
                    diff = now - last_check
                    
                    status = "[SUCCESS]" if diff < 3600 else "[STALE]"
                    if diff > 86400: status = "[OFFLINE]"
                    
                    print(f" {status} {s.capitalize()} Sentinel (Last Seen: {int(diff/60)}m ago)")
                except:
                    print(f" [ERROR] reading {s} state.")
            else:
                print(f" [MISSING] {s.capitalize()} Sentinel: NOT CONFIGURED")
        
        print(f"[*] Context Engine: ACTIVE (Vault: {Config.VAULT_PATH})")
        print(f"[*] Current Tier: {Config.TIER.upper()}")

    def do_triage(self):
        print("[*] Initiating full system triage via Orchestrator...")
        os.system("python orchestrator.py --once")

    def do_report(self):
        print(f"[*] Generating Strategic Report for {datetime.now().strftime('%Y-%m-%d')}...")
        os.system("python orchestrator.py --once") 
        print(f"[SUCCESS] Report trigger sent. Check {Config.PLANS}/PROMPT_daily_briefing.md")

    def do_run(self, sentinel):
        print(f"[*] Launching {sentinel} Sentinel Execution...")
        if sentinel == "all":
            os.system("python orchestrator.py --once")
        else:
            os.system(f"python Watchers/{sentinel}_watcher.py")

    def do_login(self, platform):
        from Core.session_manager import SessionManager
        SessionManager.login(platform)

if __name__ == "__main__":
    cli = HamzAICLI()
    cli.run()
