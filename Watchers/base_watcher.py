"""
HamzAI Base Sentinel
Standardized template for all watchers (Sentinels).
"""

import abc
import time
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from Core.config import Config
from Core.events import bus

class HealthMonitor:
    """Health monitoring for HamzAI Sentinels."""
    def __init__(self):
        self.success_count = 0
        self.error_count = 0
        self.status = "healthy"
        self.last_check = time.time()

    def record_success(self):
        self.success_count += 1
        self.error_count = 0
        self.status = "healthy"
        self.last_check = time.time()

    def record_error(self):
        self.error_count += 1
        self.last_check = time.time()
        if self.error_count > 5:
            self.status = "unhealthy"

class BaseWatcher(abc.ABC):
    """
    Base Sentinel class for HamzAI.
    Automatically handles logging, state, and event emission.
    """
    def __init__(self, name: str, interval: int = 60):
        self.name = name
        self.interval = interval
        self.running = False
        
        # Paths
        self.vault_path = Config.VAULT_PATH
        self.state_path = Config.CONFIG / f"state_{self.name}.json"
        
        # State & Health
        self.state = self.load_state()
        self.health = HealthMonitor()
        
        # Setup Logging
        self.logger = self._setup_logging()

    def _setup_logging(self) -> logging.Logger:
        logger = logging.getLogger(f"HamzAI.Sentinel.{self.name.capitalize()}")
        logger.setLevel(getattr(logging, Config.LOG_LEVEL))
        return logger

    def load_state(self) -> Dict[str, Any]:
        if self.state_path.exists():
            try:
                state = json.loads(self.state_path.read_text())
                state["processed_ids"] = set(state.get("processed_ids", []))
                return state
            except:
                pass
        return {"processed_ids": set(), "last_check": 0}

    def save_state(self):
        state_to_save = self.state.copy()
        state_to_save["processed_ids"] = list(self.state["processed_ids"])
        self.state_path.write_text(json.dumps(state_to_save, indent=2))

    def emit_new_item(self, item_id: str, source: str, subject: str, path: str, metadata: Dict[str, Any]):
        """Standardized event emission for the HamzAI bus."""
        bus.emit(
            event_type="new_item_detected",
            source=self.name,
            data={
                "id": item_id,
                "source": source,
                "subject": subject,
                "path": str(path),
                **metadata
            }
        )

    @abc.abstractmethod
    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Implementation-specific update check."""
        pass

    @abc.abstractmethod
    def create_action_file(self, item: Dict[str, Any]) -> Path:
        """Create the .md file in the vault."""
        pass

    def run_once(self):
        """Single iteration logic."""
        try:
            items = self.check_for_updates()
            for item in items:
                item_id = str(item.get('id'))
                if item_id not in self.state["processed_ids"]:
                    path = self.create_action_file(item)
                    self.emit_new_item(
                        item_id=item_id,
                        source=self.name,
                        subject=item.get('subject', 'No Subject'),
                        path=path,
                        metadata=item.get('metadata', {})
                    )
                    self.state["processed_ids"].add(item_id)
            
            self.state["last_check"] = time.time()
            self.save_state()
            self.health.record_success()
        except Exception as e:
            self.logger.error(f"Error in {self.name}: {e}")
            self.health.record_error()

    def run(self):
        """Main execution loop for all watchers with safety gates."""
        from Core.safety_manager import SafetyManager
        sm = SafetyManager(Config.VAULT_PATH)
        
        self.logger.info(f"Sentinel {self.__class__.__name__} starting...")
        self.running = True
        while self.running:
            # Check Emergency Stop
            if (Config.VAULT_PATH / "Config" / "EMERGENCY_STOP").exists():
                self.logger.critical("EMERGENCY STOP SIGNAL RECEIVED. SHUTTING DOWN.")
                self.running = False
                break
            
            # Check Circuit Breaker
            if not sm.can_execute(self.__class__.__name__):
                self.logger.warning(f"Circuit breaker open for {self.__class__.__name__}. Skipping check.")
                time.sleep(60)
                continue

            try:
                self.run_once()
                self.health.success_count += 1
            except Exception as e:
                self.health.error_count += 1
                should_retry = sm.handle_error(self.__class__.__name__, e)
                if not should_retry:
                    self.logger.error(f"Critical error in {self.__class__.__name__}. Suspending loop.")
                    time.sleep(self.interval * 5) # Slow down on failure

            time.sleep(self.interval)