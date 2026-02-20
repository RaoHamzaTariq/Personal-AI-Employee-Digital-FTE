import abc
import time
import json
import logging
import threading
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Set
from datetime import datetime
import copy

@dataclass
class WatcherItem:
    """Represents a detected item from a watcher source"""
    id: str
    source: str
    content: Dict[str, Any]
    timestamp: float
    metadata: Dict[str, Any]
    domain: Optional[str] = None  # Personal, Business, General
    priority: Optional[str] = "normal"  # urgent, high, normal, low

class HealthMonitor:
    """Health monitoring for individual watchers"""
    def __init__(self):
        self.last_check = time.time()
        self.success_count = 0
        self.error_count = 0
        self.restart_count = 0
        self.status = "healthy"
        self.last_error = None
        self.last_error_time = None
        self.lock = threading.Lock()

    def is_healthy(self) -> bool:
        """Check if the watcher is healthy based on error rate"""
        with self.lock:
            # Calculate error rate over last 10 minutes
            current_time = time.time()
            if current_time - self.last_check > 300:  # 5 minutes
                self.status = "unhealthy"  # Not checked recently
            elif self.error_count > 0 and self.success_count == 0:
                # If no successes but errors, unhealthy
                if self.error_count >= 5:
                    self.status = "unhealthy"
            elif self.error_count > 10:  # More than 10 consecutive errors
                self.status = "unhealthy"
            else:
                self.status = "healthy"
            return self.status == "healthy"

    def record_success(self):
        with self.lock:
            self.success_count += 1
            self.error_count = max(0, self.error_count - 1)  # Reduce error count on success
            self.last_check = time.time()
            self.status = "healthy"

    def record_error(self, error: Exception = None):
        with self.lock:
            self.error_count += 1
            self.last_check = time.time()
            if error:
                self.last_error = str(error)
                self.last_error_time = time.time()
            # Health status will be recalculated on next is_healthy() call

    def get_status(self) -> Dict[str, Any]:
        """Get detailed health status"""
        with self.lock:
            return {
                "status": self.status,
                "success_count": self.success_count,
                "error_count": self.error_count,
                "restart_count": self.restart_count,
                "last_check": datetime.fromtimestamp(self.last_check).isoformat(),
                "last_error": self.last_error,
                "last_error_time": datetime.fromtimestamp(self.last_error_time).isoformat() if self.last_error_time else None
            }

class BaseWatcher(abc.ABC):
    """Abstract base class for all watchers"""

    def __init__(self, config: Dict[str, Any], vault_path: str = "./AI_Employee_Vault"):
        self.config = config
        self.vault_path = Path(vault_path)
        self.name = self.__class__.__name__.lower().replace("watcher", "")
        self.state_path = self.vault_path / "Config" / f"state_{self.name}.json"
        self.state = self.load_state()
        self.health = HealthMonitor()
        self.logger = logging.getLogger(f"{self.__class__.__name__}")
        self.running = False
        self.thread = None
        self.event_bus = None  # Will be set by orchestrator

        # Initialize logging
        self._setup_logging()

        # Exponential backoff parameters
        self.backoff_base = 2
        self.backoff_max = config.get("max_backoff_seconds", 300)
        self.backoff_multiplier = 1

    def _setup_logging(self):
        """Setup logging configuration for the watcher"""
        log_path = self.vault_path / "Logs" / f"watcher_{self.name}.log"
        handler = logging.FileHandler(log_path)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
        self.logger.setLevel(logging.INFO)

    def load_state(self) -> Dict[str, Any]:
        """Load persisted state from disk"""
        if self.state_path.exists():
            try:
                with open(self.state_path, 'r') as f:
                    state = json.load(f)
                    # Convert lists back to sets if needed
                    if "processed_ids" in state:
                        state["processed_ids"] = set(state["processed_ids"])
                    return state
            except (json.JSONDecodeError, IOError) as e:
                self.logger.warning(f"Could not load state from {self.state_path}: {e}")
        return {"processed_ids": set(), "last_check": 0, "last_processed_time": 0}

    def save_state(self):
        """Save current state to disk"""
        try:
            # Ensure directory exists
            self.state_path.parent.mkdir(parents=True, exist_ok=True)

            state_to_save = copy.deepcopy(self.state)
            if "processed_ids" in state_to_save:
                state_to_save["processed_ids"] = list(state_to_save["processed_ids"])

            with open(self.state_path, 'w') as f:
                json.dump(state_to_save, f, indent=2, default=str)
        except IOError as e:
            self.logger.error(f"Could not save state to {self.state_path}: {e}")

    def is_duplicate(self, item: WatcherItem) -> bool:
        """Check if an item has already been processed"""
        return item.id in self.state.get("processed_ids", set())

    def mark_processed(self, item: WatcherItem):
        """Mark an item as processed"""
        if "processed_ids" not in self.state:
            self.state["processed_ids"] = set()
        self.state["processed_ids"].add(item.id)
        self.state["last_processed_time"] = time.time()

    @abc.abstractmethod
    def check(self) -> List[WatcherItem]:
        """Return list of new items detected since last check"""
        pass

    @abc.abstractmethod
    def process_item(self, item: WatcherItem):
        """Process a detected item - to be implemented by subclasses"""
        pass

    def exponential_backoff(self):
        """Implement exponential backoff after errors"""
        backoff_time = min(self.backoff_base ** self.backoff_multiplier, self.backoff_max)
        self.logger.info(f"Backing off for {backoff_time} seconds")
        time.sleep(backoff_time)
        self.backoff_multiplier = min(self.backoff_multiplier + 1, 8)  # Cap at 2^8 = 256s

    def reset_backoff(self):
        """Reset backoff after successful operation"""
        self.backoff_multiplier = 1

    def handle_error(self, error: Exception):
        """Handle errors with appropriate logging and recovery"""
        self.logger.error(f"Error in {self.__class__.__name__}: {str(error)}")
        self.health.record_error(error)

        # Implement circuit breaker logic
        if self.health.error_count >= 5:
            self.logger.warning(f"Too many errors in {self.__class__.__name__}, implementing circuit breaker")
            self.exponential_backoff()
            # Reset error count after backoff
            self.health.error_count = max(0, self.health.error_count - 3)

    def run_once(self):
        """Run one iteration of the watcher"""
        if not self.health.is_healthy():
            self.logger.warning(f"{self.__class__.__name__} is not healthy, skipping check")
            return

        try:
            items = self.check()
            for item in items:
                if not self.is_duplicate(item):
                    self.process_item(item)
                    self.mark_processed(item)
            self.save_state()
            self.health.record_success()
            self.reset_backoff()
        except Exception as e:
            self.handle_error(e)

    def run(self):
        """Main execution loop"""
        self.logger.info(f"Starting {self.__class__.__name__}")
        self.running = True

        interval = self.config.get("interval", 30)

        while self.running and self.health.is_healthy():
            try:
                self.run_once()
            except Exception as e:
                self.handle_error(e)

            # Sleep for the configured interval, but check running status periodically
            sleep_time = interval
            sleep_interval = min(5, sleep_time)  # Check every 5 seconds or less

            while sleep_time > 0 and self.running:
                time.sleep(sleep_interval)
                sleep_time -= sleep_interval

        self.logger.info(f"Stopping {self.__class__.__name__}")

    def stop(self):
        """Stop the watcher gracefully"""
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=10)  # Wait up to 10 seconds for graceful shutdown
        self.logger.info(f"{self.__class__.__name__} stopped")

    def get_health_status(self) -> Dict[str, Any]:
        """Get health status for monitoring"""
        return {
            "watcher": self.name,
            "health": self.health.get_status(),
            "processed_count": len(self.state.get("processed_ids", set())),
            "last_check": self.state.get("last_check", 0),
            "running": self.running
        }