import signal
import sys
import threading
import time
import logging
import yaml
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
    Main controller for HamzAI (Gold Tier).
    Coordinates sentinel threads and the autonomous reasoning loop.
    """
    def __init__(self, dry_run: bool = False):
        self.running = True
        self.dry_run = dry_run or Config.DRY_RUN
        
        # Initialize Core Intelligence
        Config.ensure_vault_structure()
        from .intelligence_engine import IntelligenceEngine
        from .dashboard_generator import DashboardGenerator
        
        self.ce = ContextEngine(Config.VAULT_PATH)
        self.ie = IntelligenceEngine(Config.VAULT_PATH, self.ce)
        self.dg = DashboardGenerator(Config.VAULT_PATH)
        
        self.threads = []
        self.watchers = []
        
        # Load Gold Tier Config
        self.gold_config = self._load_gold_config()
        self.logger = self._setup_logging()
        
        # Subscribe to Core Events
        self._subscribe_events()
        
        # Setup signals
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _load_gold_config(self) -> dict:
        config_path = Path("Core/orchestrator.yaml")
        if config_path.exists():
            return yaml.safe_load(config_path.read_text())
        return {"orchestrator": {"autonomous_loop": {"enabled": False}}}

    def _setup_logging(self) -> logging.Logger:
        Config.LOGS.mkdir(exist_ok=True)
        log_level = getattr(logging, self.gold_config["orchestrator"].get("log_level", Config.LOG_LEVEL))
        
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
        bus.subscribe("new_item_detected", self.handle_new_item)
        bus.subscribe("plan_created", self.handle_plan_created)
        self.logger.info("Event subscriptions established")

    def _signal_handler(self, sig, frame):
        self.logger.info("Shutdown signal received. Closing HamzAI...")
        self.running = False

    def handle_new_item(self, event: Event):
        item_path = Path(event.data.get("path"))
        self.logger.info(f"Handling new item event: {item_path.name}")
        self.context.add_reference(
            source_id=event.data.get("id"),
            descriptor=f"New {event.data.get('source')} item: {event.data.get('subject')}",
            metadata=event.data
        )

    def handle_plan_created(self, event: Event):
        self.logger.info(f"New plan registered: {event.data.get('plan_id')}")

    def ralph_wiggum_loop(self):
        """
        The Autonomous Reasoning Loop (Ralph Wiggum).
        Periodically checks for pending tasks and initiates agent cycles.
        """
        from .ralph_loop import RalphLoopManager
        
        loop_config = self.gold_config["orchestrator"]["autonomous_loop"]
        if not loop_config.get("enabled", False):
            self.logger.info("Ralph Wiggum loop disabled.")
            return

        self.logger.info("Ralph Wiggum Autonomous Loop ACTIVE.")
        
        ralph = RalphLoopManager(
            vault_path=Config.VAULT_PATH,
            max_iterations=loop_config.get("max_iterations", 10),
            timeout_minutes=loop_config.get("timeout_minutes", 5),
            max_cost=loop_config.get("max_cost_limit", 10.0)
        )
        
        while self.running:
            try:
                # 1. Look for pending items in Needs_Action
                pending_items = list(Config.NEEDS_ACTION.glob("**/*.md"))
                for item in pending_items:
                    if not self.running: break
                    
                    task_id = item.stem
                    self.logger.info(f"Autonomous Loop: Starting task {task_id}")
                    
                    # Read prompt from file
                    prompt = item.read_text(encoding='utf-8')
                    
                    # Execute via Ralph Loop
                    success = ralph.execute_task(task_id, prompt)
                    
                    if success:
                        # Move original file to Done (or archive)
                        done_path = Config.VAULT_PATH / "Done" / item.name
                        item.rename(done_path)
                        self.logger.info(f"Task {task_id} moved to Done.")
                
                # Wait for next heartbeat
                time.sleep(loop_config.get("interval", 60))
            except Exception as e:
                self.logger.error(f"Error in Ralph Wiggum loop: {e}")
                time.sleep(10)

    def run_daemon(self):
        self.logger.info("="*40)
        self.logger.info(f"HamzAI Orchestrator - {self.gold_config['orchestrator'].get('tier', 'SILVER').upper()} ACTIVE")
        self.logger.info(f"Dry Run: {self.dry_run}")
        self.logger.info("="*40)

        # Start Watchers
        from Watchers.social_watcher import SocialWatcher
        from Watchers.slack_watcher import SlackWatcher
        from Watchers.calendar_watcher import CalendarWatcher
        from Watchers.banking_sentinel import BankingSentinel
        
        self.watchers = [
            GmailWatcher(), WhatsAppWatcher(), LinkedInWatcher(), 
            FileWatcher(), SocialWatcher(), SlackWatcher(), 
            CalendarWatcher(), BankingSentinel()
        ]
        for watcher in self.watchers:
            thread = threading.Thread(target=watcher.run, daemon=True)
            thread.start()
            self.threads.append(thread)
            self.logger.info(f"Started {watcher.name} sentinel thread")

        # Start Autonomous Loop in Gold Tier
        if self.gold_config["orchestrator"].get("tier") == "gold":
            wiggum_thread = threading.Thread(target=self.ralph_wiggum_loop, daemon=True)
            wiggum_thread.start()
            self.threads.append(wiggum_thread)

        while self.running:
            try:
                now = datetime.now()
                # 1. Daily Briefing Trigger (8 AM)
                if now.hour == 8 and now.minute == 0 and now.second < 10:
                    self.generate_briefing(recurring_type="daily")
                
                # 2. Weekly CEO Briefing Trigger (Sunday 11 PM)
                if now.weekday() == 6 and now.hour == 23 and now.minute == 0 and now.second < 10:
                    self.generate_briefing(recurring_type="weekly")
                
                if now.minute % 15 == 0 and now.second < 10:
                    self.logger.info("HamzAI Heartbeat: Syncing intelligence and dashboard.")
                    self.ie.analyze_and_suggest()
                    self.dg.update_dashboard()
                    self.logger.info("Intelligence sync complete.")
                
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"Error in main loop: {e}")
                time.sleep(5)

        self._cleanup()

    def run_once(self):
        self.logger.info("Performing single system scan...")
        self.generate_briefing()
        watchers = [GmailWatcher(), WhatsAppWatcher(), LinkedInWatcher(), FileWatcher()]
        for watcher in watchers:
            self.logger.info(f"Running {watcher.name} cycle...")
            watcher.run_once()
        self.logger.info("Single scan completed.")

    def generate_briefing(self, recurring_type: str = "daily"):
        """
        Trigger briefing generation. 
        Daily briefings are prompts for the CEO, weekly briefings are autonomous reports.
        """
        if recurring_type == "weekly":
            from .briefing_manager import BriefingManager
            self.logger.info("Triggering Autonomous Weekly CEO Briefing...")
            bm = BriefingManager(Config.VAULT_PATH)
            report_path = bm.generate_weekly_report()
            
            # Simulated Email Delivery
            self.logger.info(f"Delivering Weekly Briefing summary via Email MCP: {report_path.name}")
        else:
            briefing_path = Config.PLANS / "PROMPT_daily_briefing.md"
            if not briefing_path.exists():
                content = f"""---
type: strategic_briefing
created: {datetime.now().isoformat()}
status: pending
---
# HamzAI Strategic Briefing Task
Analyze vault state and generate report in `AI_Employee_Vault/Briefings/`.
"""
                briefing_path.write_text(content)
                self.logger.info("Daily Strategic Briefing prompt generated.")

    def _cleanup(self):
        for watcher in self.watchers:
            if hasattr(watcher, 'stop'):
                watcher.stop()
        self.logger.info("HamzAI Orchestrator stopped cleanly.")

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
