import time
import json
import logging
import threading
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime
import yaml
from base_watcher import BaseWatcher
from filesystem_watcher import FileSystemWatcher
from gmail_watcher import GmailWatcher
from whatsapp_watcher import WhatsAppWatcher
from linkedin_watcher import LinkedInWatcher


class WatcherOrchestrator:
    """Orchestrates multiple watchers with thread safety and health monitoring"""

    def __init__(self, config_path: str = "./Config/orchestrator.yaml"):
        self.config_path = Path(config_path)
        self.config = self.load_config()
        self.logger = self.setup_logging()
        self.watchers: Dict[str, BaseWatcher] = {}
        self.threads: Dict[str, threading.Thread] = {}
        self.running = False
        self.health_status = {}
        self.domain_classifier = self._initialize_domain_classifier()

        # Thread safety
        self.lock = threading.Lock()
        self.event_bus = []  # Simple event bus for watcher coordination
        self.priority_queue = []  # Priority queue for action items

    def _initialize_domain_classifier(self):
        """Initialize domain classifier if available"""
        try:
            from Skills.Skill_07_DomainClassification import DomainClassifier
            return DomainClassifier()
        except ImportError:
            self.logger.warning("DomainClassifier not available, using fallback classification")
            return None

    def load_config(self) -> Dict[str, Any]:
        """Load orchestrator configuration"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    return yaml.safe_load(f)
        except Exception as e:
            self.logger.error(f"Could not load configuration {self.config_path}: {e}")

        # Return default configuration
        return {
            "watchers": {
                "filesystem": {"enabled": True, "interval": 5},
                "gmail": {"enabled": True, "interval": 120},
                "whatsapp": {"enabled": True, "interval": 300},
                "linkedin": {"enabled": True, "interval": 600}
            },
            "components": {
                "domain_classifier": {"enabled": True}
            }
        }

    def setup_logging(self):
        """Setup logging for the orchestrator"""
        logger = logging.getLogger('WatcherOrchestrator')
        logger.setLevel(logging.INFO)

        # Create logs directory
        logs_path = Path("./AI_Employee_Vault/Logs")
        logs_path.mkdir(parents=True, exist_ok=True)

        # File handler for orchestrator logs
        log_filename = logs_path / f"orchestrator_{datetime.now().strftime('%Y-%m-%d')}.log"
        file_handler = logging.FileHandler(log_filename)
        file_handler.setLevel(logging.INFO)

        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        return logger

    def initialize_watchers(self):
        """Initialize all configured watchers"""
        watcher_configs = self.config.get("watchers", {})

        # Initialize each watcher based on configuration
        if watcher_configs.get("filesystem", {}).get("enabled", True):
            fs_config = watcher_configs.get("filesystem", {})
            fs_config["interval"] = fs_config.get("interval", 5)
            self.watchers["filesystem"] = FileSystemWatcher(fs_config)

        if watcher_configs.get("gmail", {}).get("enabled", True):
            gmail_config = watcher_configs.get("gmail", {})
            gmail_config["interval"] = gmail_config.get("interval", 120)
            self.watchers["gmail"] = GmailWatcher(gmail_config)

        if watcher_configs.get("whatsapp", {}).get("enabled", True):
            whatsapp_config = watcher_configs.get("whatsapp", {})
            whatsapp_config["interval"] = whatsapp_config.get("interval", 300)
            self.watchers["whatsapp"] = WhatsAppWatcher(whatsapp_config)

        if watcher_configs.get("linkedin", {}).get("enabled", True):
            linkedin_config = watcher_configs.get("linkedin", {})
            linkedin_config["interval"] = linkedin_config.get("interval", 600)
            self.watchers["linkedin"] = LinkedInWatcher(linkedin_config)

        # Set domain classifier for each watcher
        for watcher in self.watchers.values():
            watcher.domain_classifier = self.domain_classifier

        self.logger.info(f"Initialized {len(self.watchers)} watchers: {list(self.watchers.keys())}")

    def start_watcher(self, name: str, watcher: BaseWatcher):
        """Start a single watcher in its own thread"""
        def run_watcher():
            self.logger.info(f"Starting watcher: {name}")
            try:
                watcher.run()
            except Exception as e:
                self.logger.error(f"Error in {name} watcher: {e}")
            finally:
                self.logger.info(f"Watcher {name} stopped")

        thread = threading.Thread(target=run_watcher, name=f"{name}_watcher_thread")
        thread.daemon = True
        thread.start()

        self.threads[name] = thread
        self.logger.info(f"Started watcher thread: {name}")

    def start_all_watchers(self):
        """Start all initialized watchers"""
        for name, watcher in self.watchers.items():
            self.start_watcher(name, watcher)

    def monitor_health(self):
        """Monitor health of all watchers"""
        while self.running:
            with self.lock:
                for name, watcher in self.watchers.items():
                    try:
                        health_status = watcher.get_health_status()
                        self.health_status[name] = health_status

                        # Log health status if there are changes
                        if not health_status.get("health", {}).get("status") == "healthy":
                            self.logger.warning(f"Unhealthy watcher: {name} - {health_status}")

                    except Exception as e:
                        self.logger.error(f"Error getting health status for {name}: {e}")
                        self.health_status[name] = {
                            "status": "error",
                            "error": str(e)
                        }

            # Update dashboard with health status
            self.update_dashboard()

            # Sleep before next check
            time.sleep(30)  # Check health every 30 seconds

    def update_dashboard(self):
        """Update dashboard with multi-source status"""
        try:
            dashboard_path = Path("./AI_Employee_Vault/Dashboard.md")
            if dashboard_path.exists():
                with open(dashboard_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Update status for each watcher based on health
                for watcher_name, health_data in self.health_status.items():
                    status = health_data.get("health", {}).get("status", "unknown")
                    last_check = health_data.get("health", {}).get("last_check", {}).get("last_check", time.time())

                    # Format timestamp
                    from datetime import datetime
                    last_check_str = datetime.fromtimestamp(last_check).strftime('%Y-%m-%dT%H:%M:%S') + 'Z'

                    # Update status based on watcher type
                    if watcher_name == "filesystem":
                        pattern = r"(### 📁 File System Watcher \(Legacy\)\n- \*\*Status:\*\* ).*"
                        content = content.replace(
                            pattern,
                            f"\\g<1>{status.title()}\n- **Last Check:** {last_check_str}"
                        )
                    elif watcher_name == "gmail":
                        pattern = r"(### 📧 Gmail Watcher\n- \*\*Status:\*\* ).*"
                        content = content.replace(
                            pattern,
                            f"\\g<1>{status.title()}\n- **Last Check:** {last_check_str}"
                        )
                    elif watcher_name == "whatsapp":
                        pattern = r"(### 📱 WhatsApp Watcher\n- \*\*Status:\*\* ).*"
                        content = content.replace(
                            pattern,
                            f"\\g<1>{status.title()}\n- **Last Check:** {last_check_str}"
                        )
                    elif watcher_name == "linkedin":
                        pattern = r"(### 💼 LinkedIn Watcher\n- \*\*Status:\*\* ).*"
                        content = content.replace(
                            pattern,
                            f"\\g<1>{status.title()}\n- **Last Check:** {last_check_str}"
                        )

                with open(dashboard_path, 'w', encoding='utf-8') as f:
                    f.write(content)
        except Exception as e:
            self.logger.warning(f"Could not update dashboard: {e}")

    def graceful_shutdown(self):
        """Perform graceful shutdown of all watchers"""
        self.logger.info("Starting graceful shutdown of watchers...")

        # Stop all watcher threads
        for name, watcher in self.watchers.items():
            try:
                watcher.stop()
                self.logger.info(f"Stopped watcher: {name}")
            except Exception as e:
                self.logger.error(f"Error stopping watcher {name}: {e}")

        # Wait for threads to finish (with timeout)
        for name, thread in self.threads.items():
            try:
                thread.join(timeout=5)  # Wait up to 5 seconds
                if thread.is_alive():
                    self.logger.warning(f"Thread for {name} did not stop gracefully")
            except Exception as e:
                self.logger.error(f"Error joining thread for {name}: {e}")

        self.logger.info("All watchers shut down")

    def run(self):
        """Main orchestrator loop"""
        self.logger.info("Starting Watcher Orchestrator")

        try:
            # Initialize all watchers
            self.initialize_watchers()

            # Start all watchers
            self.start_all_watchers()

            # Start health monitoring thread
            health_thread = threading.Thread(target=self.monitor_health, name="health_monitor_thread")
            health_thread.daemon = True
            health_thread.start()

            self.running = True

            self.logger.info("Watcher Orchestrator started successfully")

            # Main loop - just keep the orchestrator alive
            while self.running:
                time.sleep(1)

        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal")
        except Exception as e:
            self.logger.error(f"Error in orchestrator: {e}")
        finally:
            self.running = False
            self.graceful_shutdown()
            self.logger.info("Watcher Orchestrator stopped")

    def get_status(self) -> Dict[str, Any]:
        """Get current orchestrator status"""
        return {
            "running": self.running,
            "watcher_count": len(self.watchers),
            "watchers": list(self.watchers.keys()),
            "health_status": self.health_status,
            "timestamp": datetime.now().isoformat()
        }


def main():
    """Main function to start the orchestrator"""
    print("=" * 60)
    print("🤖 Atlas Watcher Orchestrator v2.0 - Silver Tier")
    print("   Coordinating multi-source monitoring...")
    print("   Press Ctrl+C to stop")
    print("=" * 60)

    # Create orchestrator instance
    orchestrator = WatcherOrchestrator()

    # Run the orchestrator
    orchestrator.run()


if __name__ == "__main__":
    main()