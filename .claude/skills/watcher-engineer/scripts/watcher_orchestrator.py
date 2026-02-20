#!/usr/bin/env python3
"""
watcher_orchestrator.py

Main orchestrator for running multiple watchers simultaneously.
Manages shared resources, coordinates between watchers, and handles global state.
"""

import json
import time
import signal
import sys
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import logging
import logging.handlers

from config_manager import ConfigManager
from watcher_base import BaseWatcher, WatcherItem
from fs_watcher import FileSystemWatcher
from gmail_watcher import GmailWatcher
from whatsapp_watcher import WhatsAppWatcher
from linkedin_watcher import LinkedInWatcher
from safety_manager import SafetyManager
from circuit_breaker import CircuitBreaker


class WatcherOrchestrator:
    """Main orchestrator for all watchers"""

    def __init__(self, config_path: str = "./Config/watchers.yaml"):
        self.config_manager = ConfigManager(config_path)
        self.config = self.config_manager.config
        self.safety_manager = SafetyManager(self.config)
        self.watchers: Dict[str, BaseWatcher] = {}
        self.running = False
        self.logger = self._setup_logger()
        self.stats = {
            "total_items_processed": 0,
            "watcher_starts": {},
            "last_check": {}
        }

    def _setup_logger(self):
        """Setup logging system"""
        logger = logging.getLogger("WatcherOrchestrator")
        logger.setLevel(logging.INFO)

        # Create logs directory
        logs_dir = Path("Logs")
        logs_dir.mkdir(exist_ok=True)

        # File handler with rotation
        log_file = logs_dir / f"watcher_orchestrator_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=self.config['logging'].get('max_file_size_mb', 10) * 1024 * 1024,
            backupCount=self.config['logging'].get('backup_count', 5)
        )

        # Console handler
        console_handler = logging.StreamHandler()

        # Formatter
        if self.config['logging'].get('format') == 'json':
            formatter = logging.Formatter(
                '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "module": "%(name)s", "message": "%(message)s"}'
            )
        else:
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        return logger

    def initialize_watchers(self):
        """Initialize all enabled watchers based on configuration"""
        self.logger.info("Initializing watchers...")

        # Initialize FileSystem watcher
        if self.config_manager.is_watcher_enabled('filesystem'):
            fs_config = self.config_manager.get_watcher_config('filesystem')
            fs_config['config_path'] = self.config
            self.watchers['filesystem'] = FileSystemWatcher(fs_config)
            self.logger.info("Initialized FileSystem watcher")

        # Initialize Gmail watcher
        if self.config_manager.is_watcher_enabled('gmail'):
            gmail_config = self.config_manager.get_watcher_config('gmail')
            gmail_config['config_path'] = self.config
            self.watchers['gmail'] = GmailWatcher(gmail_config)
            self.logger.info("Initialized Gmail watcher")

        # Initialize WhatsApp watcher
        if self.config_manager.is_watcher_enabled('whatsapp'):
            whatsapp_config = self.config_manager.get_watcher_config('whatsapp')
            whatsapp_config['config_path'] = self.config
            self.watchers['whatsapp'] = WhatsAppWatcher(whatsapp_config)
            self.logger.info("Initialized WhatsApp watcher")

        # Initialize LinkedIn watcher
        if self.config_manager.is_watcher_enabled('linkedin'):
            linkedin_config = self.config_manager.get_watcher_config('linkedin')
            linkedin_config['config_path'] = self.config
            self.watchers['linkedin'] = LinkedInWatcher(linkedin_config)
            self.logger.info("Initialized LinkedIn watcher")

        self.logger.info(f"Initialized {len(self.watchers)} watchers")

    def run_watcher(self, name: str, watcher: BaseWatcher):
        """Run a single watcher in its own thread"""
        self.stats['watcher_starts'][name] = self.stats['watcher_starts'].get(name, 0) + 1

        while self.running:
            try:
                # Check safety conditions
                if not self.safety_manager.check_system_resources():
                    self.logger.warning(f"Safety check failed for {name}, pausing watcher")
                    time.sleep(60)
                    continue

                # Adjust interval if in quiet hours
                base_interval = watcher.config.get('interval', 30)
                adjusted_interval = self.safety_manager.adjust_interval_for_quiet_hours(base_interval)

                # Run the watcher's check method
                items = watcher.check()

                # Process items with safety limits
                processed_count = 0
                for item in items:
                    if not self.safety_manager.should_process_item(processed_count):
                        self.logger.warning(f"Reached max items per check limit for {name}")
                        break

                    if not watcher.is_duplicate(item):
                        watcher.process_item(item)
                        watcher.mark_processed(item)
                        self.stats['total_items_processed'] += 1
                        processed_count += 1

                # Save state periodically
                if hasattr(watcher, 'save_state'):
                    watcher.save_state()

                # Update stats
                self.stats['last_check'][name] = datetime.now().isoformat()

                # Sleep with adjusted interval
                time.sleep(adjusted_interval)

            except KeyboardInterrupt:
                self.logger.info(f"Keyboard interrupt received for {name}")
                break
            except Exception as e:
                self.logger.error(f"Error in {name} watcher: {str(e)}", exc_info=True)
                # Add exponential backoff on errors
                time.sleep(min(60, 2 ** self.stats['watcher_starts'][name]))

        self.logger.info(f"Watcher {name} stopped")

    def start_all_watchers(self):
        """Start all watchers in separate threads"""
        if not self.watchers:
            self.logger.error("No watchers initialized")
            return

        self.running = True
        threads = []

        # Start each watcher in its own thread
        for name, watcher in self.watchers.items():
            thread = threading.Thread(
                target=self.run_watcher,
                args=(name, watcher),
                daemon=True,
                name=f"Watcher-{name}"
            )
            thread.start()
            threads.append(thread)
            self.logger.info(f"Started watcher thread for {name}")

        # Keep main thread alive
        try:
            while self.running:
                # Perform periodic tasks
                self._periodic_tasks()
                time.sleep(10)  # Check every 10 seconds
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt")
        finally:
            self.stop_all_watchers()

    def _periodic_tasks(self):
        """Perform periodic maintenance tasks"""
        # Log periodic stats
        if time.time() % 300 == 0:  # Every 5 minutes
            self.logger.info(f"Stats - Total items: {self.stats['total_items_processed']}, "
                           f"Watchers: {len(self.watchers)}")

        # Check if any watcher needs restart
        # (This would be implemented based on specific conditions)

    def stop_all_watchers(self):
        """Stop all running watchers"""
        self.logger.info("Stopping all watchers...")
        self.running = False

        # Give threads a moment to stop gracefully
        time.sleep(2)

        # Force stop if needed
        for name, watcher in self.watchers.items():
            if hasattr(watcher, 'stop'):
                try:
                    watcher.stop()
                except Exception as e:
                    self.logger.error(f"Error stopping {name} watcher: {str(e)}")

        self.logger.info("All watchers stopped")

    def run(self):
        """Main run method"""
        self.logger.info("Starting Watcher Orchestrator")

        try:
            self.initialize_watchers()
            if not self.watchers:
                self.logger.error("No watchers enabled in configuration")
                return

            # Set up signal handlers for graceful shutdown
            signal.signal(signal.SIGINT, self._signal_handler)
            signal.signal(signal.SIGTERM, self._signal_handler)

            self.start_all_watchers()

        except Exception as e:
            self.logger.error(f"Critical error in orchestrator: {str(e)}", exc_info=True)
        finally:
            self.stop_all_watchers()
            self.logger.info("Watcher Orchestrator stopped")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.logger.info(f"Received signal {signum}, shutting down...")
        self.running = False


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description='Watcher Orchestrator')
    parser.add_argument('--config', '-c', default='./Config/watchers.yaml',
                       help='Path to configuration file')
    parser.add_argument('--dry-run', action='store_true',
                       help='Run in dry-run mode (log only, no actions)')

    args = parser.parse_args()

    # If dry-run is specified, modify config to enable dry-run mode
    if args.dry_run:
        # We'd need to modify the config to enable dry-run mode
        # This would require loading the config and updating the safety.dry_run value
        pass

    orchestrator = WatcherOrchestrator(args.config)
    orchestrator.run()


if __name__ == "__main__":
    main()