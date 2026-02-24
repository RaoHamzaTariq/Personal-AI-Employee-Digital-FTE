"""
StructAI Event Bus
Unified communication layer for watchers, orchestrators, and responders.
"""

import threading
from typing import Dict, List, Callable, Any
from datetime import datetime
import logging

class Event:
    """Represents a single event in the StructAI ecosystem."""
    def __init__(self, event_type: str, source: str, data: Dict[str, Any]):
        self.event_type = event_type
        self.source = source
        self.data = data
        self.timestamp = datetime.now().isoformat()

class EventBus:
    """
    Thread-safe Event Bus for StructAI.
    Allows watchers to 'emit' events and handlers to 'subscribe'.
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(EventBus, cls).__new__(cls)
                cls._instance._subscribers: Dict[str, List[Callable]] = {}
                cls._instance.logger = logging.getLogger("StructAI.EventBus")
            return cls._instance

    def subscribe(self, event_type: str, handler: Callable[[Event], None]):
        """Subscribe a handler to a specific event type."""
        with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(handler)
            self.logger.debug(f"Subscribed handler to {event_type}")

    def emit(self, event_type: str, source: str, data: Dict[str, Any]):
        """Emit an event to all interested subscribers."""
        event = Event(event_type, source, data)
        self.logger.info(f"Event Emitted: [{event_type}] from {source}")
        
        handlers = []
        with self._lock:
            handlers = self._subscribers.get(event_type, []).copy()
            # Also notify universal subscribers if any (marked with '*')
            handlers.extend(self._subscribers.get('*', []))

        for handler in handlers:
            try:
                # Run handler in a separate thread to keep the bus non-blocking
                threading.Thread(target=handler, args=(event,), daemon=True).start()
            except Exception as e:
                self.logger.error(f"Error in event handler: {str(e)}")

# Global instance
bus = EventBus()
