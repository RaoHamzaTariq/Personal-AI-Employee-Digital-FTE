"""
HamzAI Orchestrator
Modular, event-driven runner for HamzAI.
"""

import signal
import sys
import threading
import time
import logging
from datetime import datetime
from pathlib import Path

from Core.config import Config
from Core.events import bus, Event
from Core.context import ContextEngine

from Watchers.gmail_watcher import GmailWatcher
from Watchers.whatsapp_watcher import WhatsAppWatcher
from Watchers.linkedin_watcher import LinkedInWatcher
from Watchers.file_watcher import FileWatcher

class HamzOrchestrator:
    """
    Main controller for HamzAI.
    Coordinates sentinel threads and reacts to system events.
    """
    def __init__(self, dry_run: bool = False):
        self.running = True
        self.dry_run = dry_run or Config.DRY_RUN
        
        # Initialize Core Intelligence
        Config.ensure_vault_structure()
        self.context = ContextEngine(Config.VAULT_PATH)
        self.threads = []
        self.watchers = []
        
        # Setup Logging
        self.logger = self._setup_logging()
        
        # Subscribe to Core Events
        self._subscribe_events()
        
        # Setup signals
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _setup_logging(self) -> logging.Logger:
        Config.LOGS.mkdir(exist_ok=True)
        log_level = getattr(logging, Config.LOG_LEVEL)
        
        logging.basicConfig(
            level=log_level,
            format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(Config.LOGS / "hamz_orchestrator.log"),
            ],
        )
        return logging.getLogger("HamzAI.Orchestrator")

    def _subscribe_events(self):
        """Register handlers for system-wide events."""
        bus.subscribe("new_item_detected", self.handle_new_item)
        bus.subscribe("plan_created", self.handle_plan_created)
        self.logger.info("Event subscriptions established")

    def _signal_handler(self, sig, frame):
        self.logger.info("Shutdown signal received. Closing HamzAI...")
        self.running = False

    # ── Event Handlers ────────────────────────────────────────────────── #

    def handle_new_item(self, event: Event):
        """Reaction to a new item being found by a Sentinel."""
        item_path = Path(event.data.get("path"))
        self.logger.info(f"Handling new item event: {item_path.name}")
        
        # Update context engine
        self.context.add_reference(
            source_id=event.data.get("id"),
            descriptor=f"New {event.data.get('source')} item: {event.data.get('subject')}",
            metadata=event.data
        )

    def handle_plan_created(self, event: Event):
        """Reaction to a new execution plan being generated."""
        self.logger.info(f"New plan registered: {event.data.get('plan_id')}")

    # ── Operational Loops ────────────────────────────────────────────── #

    def run_daemon(self):
        """Main heartbeat loop."""
        self.logger.info("="*40)
        self.logger.info("HamzAI Orchestrator v2.0 - DAEMON ACTIVE")
        self.logger.info(f"Dry Run: {self.dry_run}")
        self.logger.info("="*40)

        # Initialize and start watchers
        self.watchers = [
            GmailWatcher(),
            WhatsAppWatcher(),
            LinkedInWatcher(),
            FileWatcher()
        ]

        for watcher in self.watchers:
            thread = threading.Thread(target=watcher.run, daemon=True)
            thread.start()
            self.threads.append(thread)
            self.logger.info(f"Started {watcher.name} sentinel thread")

        while self.running:
            try:
                # 1. Check for scheduled tasks (Briefing at 8am)
                now = datetime.now()
                if now.hour == 8 and now.minute == 0:
                    self.generate_briefing()
                
                # 2. Maintenance Pulse
                if now.minute % 15 == 0 and now.second < 10:
                    self.logger.info("HamzAI Heartbeat: All systems healthy.")
                
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}")
                time.sleep(5)

        self.logger.info("HamzAI Orchestrator stopped cleanly.")

    def run_once(self):
        """Run a single maintenance and sentinel cycle."""
        self.logger.info("Performing single system scan...")
        self.generate_briefing()
        
        watchers = [GmailWatcher(), WhatsAppWatcher(), LinkedInWatcher(), FileWatcher()]
        for watcher in watchers:
            self.logger.info(f"Running {watcher.name} cycle...")
            watcher.run_once()
        
        self.logger.info("Single scan completed.")

    def generate_briefing(self):
        """Proactive strategic briefing trigger."""
        briefing_path = Config.PLANS / "PROMPT_daily_briefing.md"
        if not briefing_path.exists():
            content = f"""---
type: strategic_briefing
created: {datetime.now().isoformat()}
status: pending
---

# HamzAI Strategic Briefing Task

Analyze the current vault state and generate a daily report in `AI_Employee_Vault/Briefings/`.
Focus on:
- Pending Actions
- Recent Links (Context Engine)
- Proactive suggestions based on Playbooks.
"""
            briefing_path.write_text(content)
            self.logger.info("Daily Strategic Briefing prompt generated.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="HamzAI Orchestrator")
    parser.add_argument("--daemon", action="store_true", help="Run indefinitely")
    parser.add_argument("--once", action="store_true", help="Run a single maintenance cycle")
    args = parser.parse_args()

    orchestrator = HamzOrchestrator()
    if args.once:
        orchestrator.run_once()
    else:
        orchestrator.run_daemon()