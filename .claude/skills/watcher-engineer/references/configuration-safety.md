# Watcher Configuration and Safety Patterns

## Configuration Management

### YAML Configuration Schema
```yaml
# watchers.yaml - Complete configuration for all watchers
watchers:
  filesystem:
    enabled: true
    path: "./Inbox"
    recursive: false
    interval: 5  # seconds
    file_types: [".txt", ".pdf", ".docx", ".xlsx", ".png", ".jpg"]
    debounce_time: 1.0  # seconds to wait before processing file

  gmail:
    enabled: true
    query: "is:unread is:important"  # Gmail search query
    interval: 120  # seconds between checks
    batch_size: 50  # max items per API call
    credentials_path: "./Config/gmail_credentials.json"
    max_results: 100  # max results to fetch
    process_only_unread: true

  whatsapp:
    enabled: true
    keywords: ["urgent", "invoice", "payment", "asap", "meeting", "help"]
    interval: 30  # seconds
    session_path: "./Config/whatsapp_session"
    headless: true
    screenshot_on_error: true

  linkedin:
    enabled: true
    check_messages: true
    check_notifications: true
    check_connection_requests: false
    interval: 300  # 5 minutes to avoid rate limiting
    session_path: "./Config/linkedin_session"
    max_scrolls: 5  # for loading more content

rate_limiting:
  enabled: true
  strategy: "token_bucket"  # token_bucket, fixed_window, sliding_window
  max_requests_per_minute: 60
  backoff_strategy: "exponential"
  max_backoff_seconds: 300  # 5 minutes
  token_bucket_capacity: 10
  token_refill_rate: 1  # tokens per second
  retry_attempts: 3

health_check:
  enabled: true
  interval: 60  # seconds
  restart_on_failure: true
  max_restarts: 5
  memory_limit_mb: 500
  disk_space_limit_gb: 1
  cpu_threshold_percent: 80
  timeout_seconds: 30

safety:
  dry_run: false  # if true, only log actions without creating items
  quiet_hours:
    enabled: true
    start_hour: 22  # 10 PM - start of quiet period
    end_hour: 7     # 7 AM - end of quiet period
    reduce_frequency: true  # reduce check frequency during quiet hours
    quiet_interval_multiplier: 3  # multiply intervals by this during quiet hours
  max_items_per_check: 10  # maximum items to process per check cycle
  max_processing_time_minutes: 10  # maximum time to spend processing items
  session_timeout_hours: 24  # how often to refresh sessions

logging:
  level: "INFO"
  format: "json"  # json or text
  max_file_size_mb: 10
  backup_count: 5
  log_sensitive_data: false  # whether to log potentially sensitive information

state_management:
  persist_interval: 30  # seconds between state saves
  checkpoint_enabled: true
  checkpoint_frequency: 100  # items processed between checkpoints
  state_ttl_days: 30  # how long to keep state before cleanup
  cleanup_on_start: true
```

## Configuration Loading Pattern

```python
import yaml
from pathlib import Path
from typing import Dict, Any, Optional

class ConfigManager:
    def __init__(self, config_path: str = "./Config/watchers.yaml"):
        self.config_path = Path(config_path)
        self.config = self.load_config()

    def load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")

        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)

        # Validate configuration
        self.validate_config(config)
        return config

    def validate_config(self, config: Dict[str, Any]):
        """Validate configuration values"""
        # Check required sections
        required_sections = ['watchers', 'rate_limiting', 'health_check']
        for section in required_sections:
            if section not in config:
                raise ValueError(f"Missing required configuration section: {section}")

        # Validate intervals are positive
        for watcher_name, watcher_config in config['watchers'].items():
            if 'interval' in watcher_config:
                interval = watcher_config['interval']
                if not isinstance(interval, (int, float)) or interval <= 0:
                    raise ValueError(f"Invalid interval for {watcher_name}: {interval}")

    def get_watcher_config(self, watcher_name: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific watcher"""
        return self.config['watchers'].get(watcher_name, {})

    def is_watcher_enabled(self, watcher_name: str) -> bool:
        """Check if a watcher is enabled"""
        watcher_config = self.get_watcher_config(watcher_name)
        return watcher_config.get('enabled', False)

    def get_rate_limit_config(self) -> Dict[str, Any]:
        """Get rate limiting configuration"""
        return self.config['rate_limiting']

    def get_safety_config(self) -> Dict[str, Any]:
        """Get safety configuration"""
        return self.config['safety']
```

## Rate Limiting Implementation

```python
import time
import threading
from collections import deque
from typing import Dict, Optional

class RateLimiter:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.enabled = config.get('enabled', True)
        self.strategy = config.get('strategy', 'token_bucket')
        self.max_requests = config.get('max_requests_per_minute', 60)

        # Token bucket implementation
        self.capacity = config.get('token_bucket_capacity', 10)
        self.fill_rate = config.get('token_refill_rate', 1)  # tokens per second
        self.tokens = self.capacity
        self.last_refill = time.time()

        # Fixed window implementation
        self.window_start = time.time()
        self.window_requests = 0
        self.window_size = 60  # 1 minute window

        self._lock = threading.Lock()

    def is_allowed(self) -> bool:
        """Check if a request is allowed under rate limiting"""
        if not self.enabled:
            return True

        with self._lock:
            if self.strategy == 'token_bucket':
                return self._is_allowed_token_bucket()
            elif self.strategy == 'fixed_window':
                return self._is_allowed_fixed_window()
            else:
                # Default to sliding window
                return self._is_allowed_sliding_window()

    def _is_allowed_token_bucket(self) -> bool:
        """Token bucket rate limiting algorithm"""
        now = time.time()
        # Refill tokens based on time passed
        tokens_to_add = (now - self.last_refill) * self.fill_rate
        self.tokens = min(self.capacity, self.tokens + tokens_to_add)
        self.last_refill = now

        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False

    def _is_allowed_fixed_window(self) -> bool:
        """Fixed window rate limiting"""
        now = time.time()
        if now - self.window_start >= self.window_size:
            # Reset window
            self.window_start = now
            self.window_requests = 0

        if self.window_requests < self.max_requests:
            self.window_requests += 1
            return True
        return False

    def _is_allowed_sliding_window(self) -> bool:
        """Sliding window rate limiting"""
        now = time.time()

        # This would use a sliding window log to track requests
        # For simplicity, using token bucket as fallback
        return self._is_allowed_token_bucket()

class ExponentialBackoff:
    def __init__(self, config: Dict[str, Any]):
        self.initial_delay = 1
        self.max_delay = config.get('max_backoff_seconds', 300)
        self.multiplier = 2
        self.current_delay = self.initial_delay
        self.max_attempts = config.get('retry_attempts', 5)
        self.attempt_count = 0

    def should_retry(self) -> bool:
        """Check if we should attempt a retry"""
        return self.attempt_count < self.max_attempts

    def next_delay(self) -> float:
        """Calculate the next delay time"""
        delay = min(self.current_delay, self.max_delay)
        self.current_delay *= self.multiplier
        self.attempt_count += 1
        return delay

    def reset(self):
        """Reset the backoff counter"""
        self.current_delay = self.initial_delay
        self.attempt_count = 0
```

## Safety Features Implementation

```python
import psutil
import shutil
from datetime import datetime, timedelta
from pathlib import Path

class SafetyManager:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.dry_run = config['safety'].get('dry_run', False)
        self.quiet_hours = config['safety']['quiet_hours']
        self.max_items = config['safety'].get('max_items_per_check', 10)

    def is_quiet_time(self) -> bool:
        """Check if it's currently quiet hours"""
        if not self.quiet_hours.get('enabled', False):
            return False

        now = datetime.now()
        current_hour = now.hour

        start_hour = self.quiet_hours['start_hour']
        end_hour = self.quiet_hours['end_hour']

        # Handle overnight quiet hours (e.g., 22:00 to 07:00)
        if start_hour > end_hour:
            return current_hour >= start_hour or current_hour < end_hour
        else:
            return start_hour <= current_hour < end_hour

    def adjust_interval_for_quiet_hours(self, interval: float) -> float:
        """Adjust interval during quiet hours if configured"""
        if self.is_quiet_time() and self.quiet_hours.get('reduce_frequency', False):
            multiplier = self.quiet_hours.get('quiet_interval_multiplier', 3)
            return interval * multiplier
        return interval

    def check_system_resources(self) -> bool:
        """Check if system resources are within safe limits"""
        # Check memory usage
        memory_percent = psutil.virtual_memory().percent
        memory_limit = self.config['health_check'].get('memory_limit_mb', 500)
        if memory_percent > memory_limit:
            return False

        # Check disk space
        disk_usage = shutil.disk_usage(Path('.').resolve())
        free_gb = disk_usage.free / (1024**3)  # Convert to GB
        disk_limit = self.config['safety'].get('disk_space_limit_gb', 1)
        if free_gb < disk_limit:
            return False

        # Check CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_limit = self.config['health_check'].get('cpu_threshold_percent', 80)
        if cpu_percent > cpu_limit:
            return False

        return True

    def should_process_item(self, item_count: int) -> bool:
        """Check if we should process another item"""
        return item_count < self.max_items

class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, recovery_timeout: int = 300):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout  # seconds
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN

    def call(self, func, *args, **kwargs):
        """Execute a function with circuit breaker protection"""
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "HALF_OPEN"
            else:
                raise Exception("Circuit breaker OPEN - not executing call")

        try:
            result = func(*args, **kwargs)
            self.on_success()
            return result
        except Exception as e:
            self.on_failure()
            raise e

    def on_success(self):
        """Called when operation succeeds"""
        self.failure_count = 0
        self.state = "CLOSED"

    def on_failure(self):
        """Called when operation fails"""
        self.failure_count += 1
        self.last_failure_time = time.time()

        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
```

## State Management

```python
import json
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, Set

class StateManager:
    def __init__(self, state_file: str, config: Dict[str, Any]):
        self.state_file = Path(state_file)
        self.config = config
        self.state = self.load_state()
        self.persist_interval = config['state_management'].get('persist_interval', 30)
        self.last_persist = time.time()
        self.checkpoint_enabled = config['state_management'].get('checkpoint_enabled', True)
        self.checkpoint_freq = config['state_management'].get('checkpoint_frequency', 100)
        self.item_count = 0
        self.state_ttl_days = config['state_management'].get('state_ttl_days', 30)

    def load_state(self) -> Dict[str, Any]:
        """Load state from file"""
        if self.state_file.exists():
            with open(self.state_file, 'r') as f:
                try:
                    state = json.load(f)
                    # Convert processed IDs back to set
                    if 'processed_ids' in state:
                        state['processed_ids'] = set(state['processed_ids'])
                    return state
                except json.JSONDecodeError:
                    # If there's an error, return empty state
                    return {'processed_ids': set()}
        return {'processed_ids': set()}

    def save_state(self):
        """Save state to file"""
        # Convert sets to lists for JSON serialization
        state_to_save = self.state.copy()
        if 'processed_ids' in state_to_save:
            state_to_save['processed_ids'] = list(state_to_save['processed_ids'])

        with open(self.state_file, 'w') as f:
            json.dump(state_to_save, f, indent=2)

        self.last_persist = time.time()

    def is_processed(self, item_id: str) -> bool:
        """Check if an item has been processed"""
        return item_id in self.state.get('processed_ids', set())

    def mark_processed(self, item_id: str):
        """Mark an item as processed"""
        if 'processed_ids' not in self.state:
            self.state['processed_ids'] = set()
        self.state['processed_ids'].add(item_id)

        # Increment counter for checkpointing
        self.item_count += 1

    def needs_persist(self) -> bool:
        """Check if state needs to be persisted"""
        time_since_persist = time.time() - self.last_persist
        return time_since_persist >= self.persist_interval

    def persist_if_needed(self):
        """Persist state if needed"""
        if self.needs_persist():
            self.save_state()

    def cleanup_old_state(self):
        """Clean up old state entries"""
        if 'processed_ids' in self.state:
            # For now, we keep all processed IDs
            # In a real implementation, you might want to remove very old IDs
            pass

    def periodic_cleanup(self):
        """Perform periodic cleanup tasks"""
        if time.time() - self.last_persist > 3600:  # Every hour
            self.cleanup_old_state()
            self.save_state()
```

## Health Monitoring

```python
import time
import psutil
import threading
from datetime import datetime
from typing import Dict, Any

class HealthMonitor:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.health_config = config['health_check']
        self.enabled = self.health_config.get('enabled', True)

        # Health metrics
        self.status = "healthy"  # healthy, degraded, unhealthy
        self.last_check = time.time()
        self.success_count = 0
        self.error_count = 0
        self.restart_count = 0
        self.last_error = None
        self.last_error_time = None

        # Resource monitoring
        self.memory_limit = self.health_config.get('memory_limit_mb', 500)
        self.cpu_threshold = self.health_config.get('cpu_threshold_percent', 80)
        self.timeout_seconds = self.health_config.get('timeout_seconds', 30)

        # Restart management
        self.restart_on_failure = self.health_config.get('restart_on_failure', True)
        self.max_restarts = self.health_config.get('max_restarts', 5)

        # Monitoring thread
        self.monitoring = False
        self.monitor_thread = None

    def start_monitoring(self):
        """Start health monitoring in background thread"""
        if not self.enabled:
            return

        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def _monitor_loop(self):
        """Background monitoring loop"""
        while self.monitoring:
            self.check_resources()
            time.sleep(self.health_config.get('interval', 60))

    def check_resources(self):
        """Check system resources and update health status"""
        # Check memory usage
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024

        # Check CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)

        # Update health status based on resources
        if memory_mb > self.memory_limit or cpu_percent > self.cpu_threshold:
            self.status = "degraded"
        else:
            # If we have too many errors, stay in degraded state
            if self.error_count > self.success_count * 0.1:  # 10% error rate
                self.status = "degraded"
            else:
                self.status = "healthy"

    def record_success(self):
        """Record successful operation"""
        self.success_count += 1
        self.last_check = time.time()

        # If we were in degraded state and have had enough successes, improve status
        if self.status == "degraded" and self.success_count > self.error_count * 2:
            self.status = "healthy"

    def record_error(self, error: Exception = None):
        """Record failed operation"""
        self.error_count += 1
        self.last_error = str(error) if error else "Unknown error"
        self.last_error_time = datetime.now()

    def is_healthy(self) -> bool:
        """Check if the system is healthy"""
        if not self.enabled:
            return True

        # Check if we're in an unhealthy state
        if self.status == "unhealthy":
            return False

        # Check error rate
        total_ops = self.success_count + self.error_count
        if total_ops > 0:
            error_rate = self.error_count / total_ops
            if error_rate > 0.5:  # 50% error rate
                self.status = "unhealthy"
                return False

        return True

    def needs_restart(self) -> bool:
        """Check if system needs to restart"""
        if not self.restart_on_failure:
            return False

        # Restart if too many errors in a short period
        if self.error_count > self.max_restarts:
            return True

        # Or if system is unhealthy
        if not self.is_healthy():
            return True

        return False
```