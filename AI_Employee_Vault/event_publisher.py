"""
Event Publisher for Silver Tier Task Planning System
Handles publishing of events for the orchestration system
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Callable
import threading
import queue
from enum import Enum


class EventType(Enum):
    PLAN_CREATED = "PLAN_CREATED"
    STEP_COMPLETED = "STEP_COMPLETED"
    MCP_ACTION_REQUIRED = "MCP_ACTION_REQUIRED"
    APPROVAL_GRANTED = "APPROVAL_GRANTED"
    APPROVAL_DENIED = "APPROVAL_DENIED"
    EXECUTION_COMPLETED = "EXECUTION_COMPLETED"
    ERROR_OCCURRED = "ERROR_OCCURRED"


class Event:
    def __init__(self, event_type: EventType, data: Dict[str, Any], source: str = "SilverTaskPlanner"):
        self.event_type = event_type
        self.data = data
        self.source = source
        self.timestamp = datetime.now().isoformat() + "Z"
        self.event_id = f"{event_type.value}_{self.timestamp}"

    def to_dict(self):
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "source": self.source,
            "timestamp": self.timestamp,
            "data": self.data
        }

    def to_json(self):
        return json.dumps(self.to_dict())


class EventPublisher:
    def __init__(self, vault_path: str = "./AI_Employee_Vault"):
        self.vault_path = Path(vault_path)
        self.subscribers = {}
        self.event_queue = queue.Queue()
        self.running = True
        self.worker_thread = threading.Thread(target=self._event_worker)
        self.worker_thread.start()

        # Create logs directory
        self.logs_dir = self.vault_path / "Logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def subscribe(self, event_type: EventType, handler: Callable[[Event], None]):
        """Subscribe to a specific event type."""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: EventType, handler: Callable[[Event], None]):
        """Unsubscribe from a specific event type."""
        if event_type in self.subscribers:
            if handler in self.subscribers[event_type]:
                self.subscribers[event_type].remove(handler)

    def publish(self, event: Event):
        """Publish an event to the queue for processing."""
        self.event_queue.put(event)

    def publish_event(self, event_type: EventType, data: Dict[str, Any], source: str = "SilverTaskPlanner"):
        """Helper method to create and publish an event."""
        event = Event(event_type, data, source)
        self.publish(event)
        return event.event_id

    def _event_worker(self):
        """Background worker to process events from the queue."""
        while self.running:
            try:
                event = self.event_queue.get(timeout=1)
                self._process_event(event)
                self.event_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing event: {str(e)}")

    def _process_event(self, event: Event):
        """Process an event by calling all subscribed handlers."""
        # Call all subscribers for this event type
        if event.event_type in self.subscribers:
            for handler in self.subscribers[event.event_type]:
                try:
                    handler(event)
                except Exception as e:
                    print(f"Error in event handler: {str(e)}")

        # Log the event to the event log
        self._log_event(event)

    def _log_event(self, event: Event):
        """Log the event to a persistent store."""
        try:
            # Create today's event log file
            today = datetime.now().strftime("%Y-%m-%d")
            log_filename = f"events_{today}.log"
            log_path = self.logs_dir / log_filename

            with open(log_path, 'a', encoding='utf-8') as f:
                f.write(event.to_json() + '\n')
        except Exception as e:
            print(f"Error logging event: {str(e)}")

    def stop(self):
        """Stop the event publisher."""
        self.running = False
        self.worker_thread.join()


# Global event publisher instance
_event_publisher = None


def get_event_publisher(vault_path: str = "./AI_Employee_Vault") -> EventPublisher:
    """Get the global event publisher instance."""
    global _event_publisher
    if _event_publisher is None:
        _event_publisher = EventPublisher(vault_path)
    return _event_publisher


def publish_event(event_type: EventType, data: Dict[str, Any], source: str = "SilverTaskPlanner") -> str:
    """Publish an event using the global publisher."""
    publisher = get_event_publisher()
    return publisher.publish_event(event_type, data, source)


def subscribe_to_event(event_type: EventType, handler: Callable[[Event], None]):
    """Subscribe to an event type using the global publisher."""
    publisher = get_event_publisher()
    publisher.subscribe(event_type, handler)


def unsubscribe_from_event(event_type: EventType, handler: Callable[[Event], None]):
    """Unsubscribe from an event type using the global publisher."""
    publisher = get_event_publisher()
    publisher.unsubscribe(event_type, handler)


# Predefined event handlers
def handle_approval_granted(event: Event):
    """Handle approval granted events."""
    print(f"Handling approval for: {event.data.get('approval_id')}")
    # In a real implementation, this would trigger execution of the approved action


def handle_mcp_action_required(event: Event):
    """Handle MCP action required events."""
    print(f"MCP action required: {event.data.get('action_type')}")
    # In a real implementation, this would call the appropriate MCP server


# Register default handlers
def init_event_handlers():
    """Initialize default event handlers."""
    subscribe_to_event(EventType.APPROVAL_GRANTED, handle_approval_granted)
    subscribe_to_event(EventType.MCP_ACTION_REQUIRED, handle_mcp_action_required)


# Initialize default handlers when module is loaded
init_event_handlers()


if __name__ == "__main__":
    # Example usage
    publisher = EventPublisher()

    # Test event publishing
    test_data = {
        "plan_id": "PLAN_20260218_120000_test",
        "action_type": "email_send",
        "source": "gmail"
    }

    event_id = publisher.publish_event(EventType.PLAN_CREATED, test_data)
    print(f"Published event with ID: {event_id}")

    # Publish different event types
    publisher.publish_event(EventType.STEP_COMPLETED, {
        "plan_id": "PLAN_20260218_120000_test",
        "step_id": "domain_classification",
        "status": "completed"
    })

    publisher.publish_event(EventType.MCP_ACTION_REQUIRED, {
        "plan_id": "PLAN_20260218_120000_test",
        "action_type": "email_send",
        "content": "Test email content"
    })

    # Simulate an approval granted event
    publisher.publish_event(EventType.APPROVAL_GRANTED, {
        "approval_id": "APPR_12345",
        "related_action": "email_send",
        "approved_by": "user"
    })

    # Let events process
    import time
    time.sleep(2)

    publisher.stop()