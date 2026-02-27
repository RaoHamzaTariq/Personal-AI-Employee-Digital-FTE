import time
import logging
from enum import Enum, auto
from typing import Dict, Any, List, Optional, Callable
from datetime import datetime
from pathlib import Path

logger = logging.getLogger("HamzAI.SafetyManager")

class ErrorCategory(Enum):
    TRANSIENT = auto()  # Network timeout, rate limit
    AUTH = auto()       # Expired token, revoked access
    LOGIC = auto()      # Misinterpretation, invalid data
    SYSTEM = auto()     # Crash, disk full, memory error

class SafetyManager:
    """
    The shield of HamzAI. 
    Manages error recovery, circuit breakers, and component isolation.
    """
    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}
        self.failure_threshold = 5
        self.pause_duration = 15 * 60 # 15 minutes

    def handle_error(self, component_id: str, error: Exception, context: Dict[str, Any] = None) -> bool:
        """
        Categorizes error and determines recovery path.
        Returns True if the operation should be retried.
        """
        category = self._categorize_error(error)
        logger.error(f"Component {component_id} failed. Category: {category.name}. Error: {error}")

        if category == ErrorCategory.TRANSIENT:
            return self._handle_transient(component_id)
        
        if category == ErrorCategory.AUTH:
            self._handle_auth_failure(component_id)
            return False
            
        if category == ErrorCategory.SYSTEM:
            self._handle_system_error(component_id, error)
            return False
            
        return False # Logic errors should be quarantined

    def _categorize_error(self, error: Exception) -> ErrorCategory:
        err_msg = str(error).lower()
        if any(kw in err_msg for kw in ["timeout", "connection", "rate limit", "retry"]):
            return ErrorCategory.TRANSIENT
        if any(kw in err_msg for kw in ["auth", "token", "unauthorized", "login", "password"]):
            return ErrorCategory.AUTH
        if any(kw in err_msg for kw in ["disk full", "memory", "recursion", "segmentation"]):
            return ErrorCategory.SYSTEM
        return ErrorCategory.LOGIC

    def _handle_transient(self, component_id: str) -> bool:
        """Implements circuit breaker and retry signal."""
        state = self.circuit_breakers.get(component_id, {"failures": 0, "last_failure": 0})
        
        state["failures"] += 1
        state["last_failure"] = time.time()
        self.circuit_breakers[component_id] = state

        if state["failures"] >= self.failure_threshold:
            logger.warning(f"CIRCUIT BREAKER TRIGGERED for {component_id}. Pausing for 15 mins.")
            return False 
        
        # Exponential backoff would be managed by the caller based on this signal
        return True

    def _handle_auth_failure(self, component_id: str):
        logger.critical(f"AUTH FAILURE in {component_id}. Human intervention required.")
        # Trigger notification logic here

    def _handle_system_error(self, component_id: str, error: Exception):
        logger.critical(f"SYSTEM ERROR in {component_id}: {error}. Initiating graceful degradation.")
        # Isolate component or restart logic

    def can_execute(self, component_id: str) -> bool:
        """Check if circuit breaker is open."""
        state = self.circuit_breakers.get(component_id)
        if not state: return True
        
        if state["failures"] >= self.failure_threshold:
            if time.time() - state["last_failure"] > self.pause_duration:
                # Reset breaker after timeout
                state["failures"] = 0
                return True
            return False
        return True
