"""
HamzAI Gold Tier Orchestrator
Single entry point — runs ALL watchers and the autonomous loop together.
Usage:
    python orchestrator.py --daemon    # Run forever (production)
    python orchestrator.py --once      # Single scan and exit (testing)
"""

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

# ─── All Watchers imported here — no need to run separately ───────────────────
from Watchers.gmail_watcher import GmailWatcher
from Watchers.whatsapp_watcher import WhatsAppWatcher
from Watchers.linkedin_watcher import LinkedInWatcher
from Watchers.file_watcher import FileWatcher
from Watchers.facebook_watcher import FacebookWatcher
from Watchers.x_watcher import XWatcher


class HamzOrchestrator:
    """
    Gold Tier Orchestrator for HamzAI.
    Starts ALL watchers as daemon threads and manages the autonomous reasoning loop.
    You only need to run: python orchestrator.py --daemon
    """

    # ── Watcher Registry ──────────────────────────────────────────────────────
    # Add or remove watchers here. All entries are auto-started in daemon threads.
    WATCHER_CLASSES = [
        GmailWatcher,
        WhatsAppWatcher,
        LinkedInWatcher,
        FileWatcher,
        FacebookWatcher,
        XWatcher,
    ]

    def __init__(self, dry_run: bool = False):
        self.running = True
        self.dry_run = dry_run or Config.DRY_RUN

        # Initialize Core Intelligence
        Config.ensure_vault_structure()
        from Core.intelligence_engine import IntelligenceEngine
        from Core.dashboard_generator import DashboardGenerator

        self.ce = ContextEngine(Config.VAULT_PATH)
        self.ie = IntelligenceEngine(Config.VAULT_PATH, self.ce)
        self.dg = DashboardGenerator(Config.VAULT_PATH)

        self.threads: list[threading.Thread] = []
        self.watchers: list = []

        # Load Gold Tier Config
        self.gold_config = self._load_gold_config()
        self.logger = self._setup_logging()

        self._subscribe_events()

        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    # ──────────────────────────────────────────────────────────────────────────
    # Internal Setup
    # ──────────────────────────────────────────────────────────────────────────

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

    # ──────────────────────────────────────────────────────────────────────────
    # Event Handlers
    # ──────────────────────────────────────────────────────────────────────────

    def handle_new_item(self, event: Event):
        item_path = Path(event.data.get("path", "."))
        self.logger.info(f"New item detected: {item_path.name} (source: {event.data.get('source')})")
        self.ce.add_reference(
            source_id=event.data.get("id"),
            descriptor=f"New {event.data.get('source')} item: {event.data.get('subject')}",
            metadata=event.data
        )

    def handle_plan_created(self, event: Event):
        self.logger.info(f"New plan registered: {event.data.get('plan_id')}")

    # ──────────────────────────────────────────────────────────────────────────
    # Watcher Management (Central Registry)
    # ──────────────────────────────────────────────────────────────────────────

    def _build_watchers(self) -> list:
        """Instantiate all registered watchers from WATCHER_CLASSES."""
        watchers = []
        for cls in self.WATCHER_CLASSES:
            try:
                w = cls()
                watchers.append(w)
                self.logger.info(f"[OK] Watcher registered: {cls.__name__}")
            except Exception as e:
                self.logger.warning(f"[WARN] Could not initialize {cls.__name__}: {e}")
        return watchers

    def _start_watcher_threads(self):
        """Start all registered watchers as background daemon threads."""
        self.logger.info("-" * 50)
        self.logger.info("Starting all Sentinels (Watchers)...")
        for watcher in self.watchers:
            thread = threading.Thread(
                target=watcher.run,
                name=f"Sentinel-{watcher.name}",
                daemon=True
            )
            thread.start()
            self.threads.append(thread)
            self.logger.info(f"[RUN] {watcher.name} sentinel is now running")
        self.logger.info(f"Total sentinels active: {len(self.watchers)}")
        self.logger.info("-" * 50)

    # ──────────────────────────────────────────────────────────────────────────
    # Autonomous Loop (Ralph Wiggum)
    # ──────────────────────────────────────────────────────────────────────────

    def ralph_wiggum_loop(self):
        """
        The Autonomous Reasoning Loop (Ralph Wiggum).
        Periodically checks for task files written by watchers/briefing_manager
        and runs the AI agent to process them.
        """
        from Core.ralph_loop import RalphLoopManager

        loop_config = self.gold_config["orchestrator"]["autonomous_loop"]
        if not loop_config.get("enabled", False):
            self.logger.info("Ralph Wiggum loop disabled (set enabled: true in orchestrator.yaml to activate).")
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
                pending_items = list(Config.NEEDS_ACTION.glob("**/*.md"))
                for item in pending_items:
                    if not self.running:
                        break
                    task_id = item.stem
                    self.logger.info(f"Ralph Loop: Processing task {task_id}")
                    prompt = item.read_text(encoding='utf-8')
                    success = ralph.execute_task(task_id, prompt)
                    if success:
                        done_path = Config.VAULT_PATH / "Done" / item.name
                        item.rename(done_path)
                        self.logger.info(f"Task {task_id} → Done")

                time.sleep(loop_config.get("interval", 60))
            except Exception as e:
                self.logger.error(f"Error in Ralph Wiggum loop: {e}")
                time.sleep(10)

    # ──────────────────────────────────────────────────────────────────────────
    # Scheduled Triggers
    # ──────────────────────────────────────────────────────────────────────────

    def _check_scheduled_triggers(self):
        """Check time-based triggers — called every second from the main loop."""
        now = datetime.now()

        # Daily Briefing prompt — 8:00 AM every day
        if now.hour == 8 and now.minute == 0 and now.second < 10:
            self.generate_briefing(recurring_type="daily")

        # Weekly CEO Briefing — Sunday 11:00 PM
        if now.weekday() == 6 and now.hour == 23 and now.minute == 0 and now.second < 10:
            self.generate_briefing(recurring_type="weekly")

        # Heartbeat — every 15 minutes
        if now.minute % 15 == 0 and now.second < 10:
            self.logger.info("Heartbeat: syncing intelligence and dashboard...")
            try:
                self.ie.analyze_and_suggest()
                self.dg.update_dashboard()
            except Exception as e:
                self.logger.warning(f"Heartbeat sync error: {e}")

    def generate_briefing(self, recurring_type: str = "daily"):
        """Generate a briefing task file for the Ralph Loop or daily summary."""
        if recurring_type == "weekly":
            from Core.briefing_manager import BriefingManager
            self.logger.info("Triggering Weekly CEO Briefing task generation...")
            bm = BriefingManager(Config.VAULT_PATH)
            task_path = bm.generate_weekly_report()
            self.logger.info(f"CEO Briefing task ready for Ralph Loop: {task_path.name}")
        else:
            briefing_path = Config.PLANS / "DAILY_BRIEFING_TASK__prompt.md"
            if not briefing_path.exists():
                briefing_path.write_text(
                    f"---\ntype: daily_briefing\ncreated: {datetime.now().isoformat()}\n---\n"
                    f"# Daily Briefing Task\nAnalyze vault state and generate summary in AI_Employee_Vault/Briefings/.\n"
                )
                self.logger.info("Daily briefing task prompt written.")

    # ──────────────────────────────────────────────────────────────────────────
    # Main Entry Points
    # ──────────────────────────────────────────────────────────────────────────

    def run_daemon(self):
        """
        PRODUCTION MODE: Starts all watchers + autonomous loop + scheduled triggers.
        Runs indefinitely until Ctrl+C or SIGTERM.
        """
        self.logger.info("=" * 50)
        self.logger.info("  HamzAI Gold Tier Digital FTE -- DAEMON MODE")
        self.logger.info(f"  Dry Run: {self.dry_run}")
        self.logger.info(f"  Vault:   {Config.VAULT_PATH}")
        self.logger.info("=" * 50)

        # 1. Build and start all watchers
        self.watchers = self._build_watchers()
        self._start_watcher_threads()

        # 2. Start Ralph Wiggum Autonomous Loop
        wiggum_thread = threading.Thread(
            target=self.ralph_wiggum_loop,
            name="Ralph-Wiggum-Loop",
            daemon=True
        )
        wiggum_thread.start()
        self.threads.append(wiggum_thread)

        # 3. Main loop — keep alive + scheduled triggers
        self.logger.info("HamzAI is fully operational. Press Ctrl+C to stop.")
        while self.running:
            try:
                self._check_scheduled_triggers()
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"Error in main scheduler: {e}")
                time.sleep(5)

        self._cleanup()

    def run_once(self):
        """
        SINGLE SCAN MODE: Run one cycle of all watchers and exit.
        Useful for testing and --once cron jobs.
        """
        self.logger.info("HamzAI Single Scan — running all watchers once...")

        self.watchers = self._build_watchers()

        for watcher in self.watchers:
            try:
                self.logger.info(f"Running {watcher.name} cycle...")
                watcher.run_once()
            except Exception as e:
                self.logger.warning(f"Watcher {watcher.name} error: {e}")
            finally:
                if hasattr(watcher, 'stop'):
                    try:
                        watcher.stop()
                    except:
                        pass

        self.logger.info("Single scan completed. All watcher states saved.")

    def _cleanup(self):
        for watcher in self.watchers:
            if hasattr(watcher, 'running'):
                watcher.running = False
        self.logger.info("HamzAI Orchestrator stopped cleanly. Goodbye.")


# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="HamzAI Gold Tier Orchestrator — runs ALL watchers in one process",
        epilog="Example: python orchestrator.py --daemon"
    )
    parser.add_argument("--daemon", action="store_true", help="Run all watchers forever (production)")
    parser.add_argument("--once", action="store_true", help="Run one scan cycle and exit (testing)")
    parser.add_argument("--dry-run", action="store_true", help="Simulate actions without executing")
    args = parser.parse_args()

    orchestrator = HamzOrchestrator(dry_run=args.dry_run)

    if args.once:
        orchestrator.run_once()
    else:
        orchestrator.run_daemon()
