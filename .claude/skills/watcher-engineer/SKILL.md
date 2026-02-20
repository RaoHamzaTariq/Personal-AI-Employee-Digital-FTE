---
name: watcher-engineer
description: Design and implement robust, resilient monitoring systems that create "digital senses" to detect changes across files, emails, messages, and APIs without overwhelming the system or hitting rate limits. Use when building watcher scripts for external sources (Gmail, WhatsApp, LinkedIn, File System) that convert detected events into structured action items for the Digital FTE. Handles event detection patterns, rate limiting, state management, error resilience, and multi-source orchestration.
---

# Watcher Engineer

Design and implement watcher scripts that monitor external sources (Gmail, WhatsApp, LinkedIn, File System) and convert detected events into structured action items for the Digital FTE. Create "digital senses" that detect changes without overwhelming the system or hitting rate limits.

## When to Use This Skill

Use this skill when you need to:
- Build robust monitoring systems for external sources
- Implement event detection with appropriate patterns (polling, webhooks, push)
- Design rate limiting and throttling mechanisms
- Create state management for processed items
- Implement error resilience and circuit breakers
- Design multi-source orchestration systems
- Build health monitoring for watcher processes

## Core Capabilities

### 1. Event Detection Patterns
- **Polling**: Periodic checking with configurable intervals
- **Webhook Simulation**: Long-polling where APIs support it
- **Push Notification**: WebSocket or streaming connections
- **Hybrid**: Intelligent switching based on source capabilities

### 2. Rate Limiting & Throttling
- Implement token bucket algorithms for API calls
- Design exponential backoff for failures (1s, 2s, 4s, 8s, max 60s)
- Create request queuing to smooth traffic spikes
- Design "quiet hours" to respect human schedules

### 3. State Management
- Persist processed item IDs to disk (avoid duplicates)
- Design checkpoint/resume capabilities
- Implement "last seen" timestamps per source
- Create idempotency keys for safe retries

### 4. Error Resilience
- Design circuit breakers (stop calling failing APIs)
- Implement health checks and self-restart
- Create graceful degradation (reduce frequency if errors)
- Design "dead letter" queues for unprocessable items

### 5. Multi-Source Orchestration
- Design shared state between watchers (avoid conflicts)
- Implement resource pooling (shared browser instances)
- Create priority queues (urgent sources get more frequent checks)
- Design watcher interdependence (Gmail auth required before Calendar)

## Implementation Patterns

### Base Watcher Pattern
```python
import abc
import time
import json
import logging
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

@dataclass
class WatcherItem:
    """Represents a detected item from a watcher source"""
    id: str
    source: str
    content: Dict[str, Any]
    timestamp: float
    metadata: Dict[str, Any]

class HealthMonitor:
    def __init__(self):
        self.last_check = time.time()
        self.success_count = 0
        self.error_count = 0
        self.restart_count = 0
        self.status = "healthy"

    def is_healthy(self):
        # Implement health check logic
        return self.status == "healthy"

    def record_success(self):
        self.success_count += 1
        self.last_check = time.time()

    def record_error(self):
        self.error_count += 1
        self.last_check = time.time()
        # Implement logic to detect when to switch to "degraded" or "unhealthy"

class BaseWatcher(abc.ABC):
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.state_path = Path(config.get("state_path", f"state_{self.__class__.__name__.lower()}.json"))
        self.state = self.load_state()
        self.health = HealthMonitor()
        self.logger = logging.getLogger(self.__class__.__name__)

    @abc.abstractmethod
    def check(self) -> List[WatcherItem]:
        """Return list of new items detected since last check"""
        pass

    def is_duplicate(self, item: WatcherItem) -> bool:
        """Check if an item has already been processed"""
        return item.id in self.state.get("processed_ids", set())

    def mark_processed(self, item: WatcherItem):
        """Mark an item as processed"""
        if "processed_ids" not in self.state:
            self.state["processed_ids"] = set()
        self.state["processed_ids"].add(item.id)

    def load_state(self) -> Dict[str, Any]:
        """Load persisted state from disk"""
        if self.state_path.exists():
            with open(self.state_path, 'r') as f:
                state = json.load(f)
                # Convert sets back from lists if needed
                if "processed_ids" in state:
                    state["processed_ids"] = set(state["processed_ids"])
                return state
        return {}

    def save_state(self):
        """Save current state to disk"""
        state_to_save = self.state.copy()
        if "processed_ids" in state_to_save:
            state_to_save["processed_ids"] = list(state_to_save["processed_ids"])
        with open(self.state_path, 'w') as f:
            json.dump(state_to_save, f, indent=2)

    def handle_error(self, error: Exception):
        """Handle errors with appropriate logging and recovery"""
        self.logger.error(f"Error in {self.__class__.__name__}: {str(error)}")
        self.health.record_error()

        # Implement error recovery logic
        if self.health.error_count > 5:
            self.logger.warning("Too many errors, implementing circuit breaker")
            time.sleep(300)  # Wait 5 minutes before continuing

    def run(self):
        """Main execution loop"""
        self.logger.info(f"Starting {self.__class__.__name__}")

        while self.health.is_healthy():
            try:
                items = self.check()
                for item in items:
                    if not self.is_duplicate(item):
                        self.process_item(item)
                        self.mark_processed(item)
                self.save_state()
                self.health.record_success()
            except Exception as e:
                self.handle_error(e)

            time.sleep(self.config.get("interval", 30))

    def process_item(self, item: WatcherItem):
        """Process a detected item - to be implemented by subclasses"""
        # This should convert the item into a structured action for the Digital FTE
        pass
```

### File System Watcher Implementation
For file system monitoring, use the `watchdog` library which provides native OS event support:
- Handle rapid successive writes (debouncing)
- Support recursive and non-recursive monitoring
- Cross-platform path handling

### Gmail Watcher Implementation
For Gmail monitoring, use the `google-api-python-client`:
- OAuth2 authentication with token refresh
- Query optimization (is:unread is:important)
- Batch API calls for efficiency
- Handle pagination for large inboxes

### WhatsApp Watcher Implementation
For WhatsApp monitoring, use Playwright for browser automation:
- Persistent browser context (save session)
- QR code handling for initial auth
- DOM mutation observation (not just polling)
- Handle "phone disconnected" scenarios

### LinkedIn Watcher Implementation
For LinkedIn monitoring, implement both API and browser automation approaches:
- Rotate user agents and headers
- Handle JavaScript-rendered content
- Respect robots.txt and terms of service
- Implement stealth mode to avoid detection

## Configuration Schema

The skill includes a comprehensive configuration schema that allows fine-tuning of all watcher parameters:

```yaml
watchers:
  filesystem:
    enabled: true
    path: "./Inbox"
    recursive: false
    interval: 5  # seconds
    file_types: [".txt", ".pdf", ".docx", ".xlsx"]

  gmail:
    enabled: true
    query: "is:unread is:important"
    interval: 120  # seconds
    batch_size: 50
    credentials_path: "./Config/gmail_credentials.json"
    max_results: 100

  whatsapp:
    enabled: true
    keywords: ["urgent", "invoice", "payment", "asap"]
    interval: 30
    session_path: "./Config/whatsapp_session"
    headless: true

  linkedin:
    enabled: true
    check_messages: true
    check_notifications: true
    check_connection_requests: false
    interval: 300  # 5 minutes to avoid API bans
    session_path: "./Config/linkedin_session"

rate_limiting:
  max_requests_per_minute: 60
  backoff_strategy: exponential
  max_backoff_seconds: 300
  token_bucket_capacity: 10
  token_refill_rate: 1  # tokens per second

health_check:
  enabled: true
  interval: 60
  restart_on_failure: true
  max_restarts: 5
  memory_limit_mb: 500
  disk_space_limit_gb: 1

safety:
  dry_run: false
  quiet_hours:
    enabled: true
    start_hour: 22  # 10 PM
    end_hour: 7     # 7 AM
  max_items_per_check: 10
```

## Safety Features

### Dry Run Mode
Log what would be done without creating action items

### Circuit Breaker
Stop after 5 consecutive errors, wait 5 minutes

### Memory Limits
Restart if memory usage >500MB (prevent leaks)

### Disk Space
Pause if <1GB free space available

## Integration Points

### Orchestrator
Watcher calls orchestrator.notify_new_item(item)

### Vault
Watcher writes action items to /Needs_Action/ with proper naming conventions

### Logs
All detections logged to /Logs/watcher_*.json with structured format

### Dashboard
Watcher updates "Last Check" timestamps in dashboard

## Best Practices

### 1. Resource Management
- Always implement proper cleanup of connections and resources
- Use context managers where possible
- Monitor memory and CPU usage
- Implement graceful shutdown handlers

### 2. Error Handling
- Distinguish between transient and permanent errors
- Log errors with sufficient context for debugging
- Implement appropriate retry strategies
- Set upper bounds on retry attempts

### 3. Performance
- Minimize API calls through efficient querying
- Batch operations where possible
- Cache results when appropriate
- Use async operations when available

### 4. Security
- Never hardcode credentials in code
- Encrypt sensitive session data at rest
- Validate all inputs to prevent injection attacks
- Follow the principle of least privilege

## Validation Checklist

When implementing a watcher, verify:
- [ ] Event detection works as expected
- [ ] Rate limiting prevents excessive API usage
- [ ] State management prevents duplicate processing
- [ ] Error handling is robust
- [ ] Health monitoring functions properly
- [ ] Configuration is flexible and well-documented
- [ ] Safety features are implemented
- [ ] Integration with vault/orchestrator works
- [ ] Logging is comprehensive and informative
- [ ] Resource usage is within acceptable bounds