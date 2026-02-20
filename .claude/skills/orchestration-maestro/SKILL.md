---
name: orchestration-maestro
description: Design and implement the master orchestrator that coordinates all Digital FTE components, manages scheduling, handles inter-component communication, and ensures 24/7 operational continuity. Use when creating central coordination systems that conduct the symphony of watchers, planners, MCP servers, and human interactions into a harmonious, reliable, and self-healing Digital FTE. Handles component lifecycle management, event-driven coordination, scheduling & timing, state management, and resource management.
---

# Orchestration Maestro

Design and implement the master orchestrator that coordinates all Digital FTE components, manages scheduling, handles inter-component communication, and ensures 24/7 operational continuity. Conduct the symphony of watchers, planners, MCP servers, and human interactions into a harmonious, reliable, and self-healing Digital FTE.

## When to Use This Skill

Use this skill when you need to:
- Create a central coordination system for all Digital FTE components
- Implement component lifecycle management with startup sequences and health monitoring
- Design event-driven coordination between watchers, planners, and MCP servers
- Build scheduling systems with quiet hours and adaptive polling
- Implement state management for system continuity
- Create resource management systems for memory, disk, and CPU usage

## Core Capabilities

### 1. Component Lifecycle Management
- **Startup Sequence**: Orderly initialization (config → watchers → MCP → planner)
- **Health Monitoring**: Heartbeats, resource usage, error rates
- **Graceful Degradation**: Continue with reduced functionality if components fail
- **Auto-Recovery**: Restart failed components, circuit breakers for unstable ones

### 2. Event-Driven Coordination
- **Event Bus**: Decoupled communication between components
- **Priority Queues**: Urgent items processed before routine
- **Dependency Management**: Ensure prerequisites before execution
- **Parallel Execution**: Run independent tasks concurrently

### 3. Scheduling & Timing
- **Cron Integration**: Time-based triggers (daily briefings, weekly audits)
- **Adaptive Polling**: Dynamic intervals based on activity
- **Quiet Hours**: Respect human sleep schedules
- **Timezone Awareness**: Handle DST, multiple zones (future)

### 4. State Management
- **Global State**: System mode (bronze/silver/gold), health status
- **Workflow State**: Where each item is in processing pipeline
- **Checkpoint/Resume**: Recover from crashes without data loss
- **State Migration**: Upgrade state format between versions

### 5. Resource Management
- **Memory Limits**: Prevent OOM crashes
- **Disk Monitoring**: Pause if storage full
- **CPU Throttling**: Back off if system overloaded
- **Network Awareness**: Handle offline mode gracefully

## Architecture Patterns

### Event-Driven Architecture

```python
from queue import PriorityQueue
from collections import defaultdict
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

@dataclass
class Event:
    type: str
    timestamp: float
    data: Dict[str, Any]
    priority: int = 5

class EventBus:
    def __init__(self, max_queue_size: int = 1000):
        self.subscribers = defaultdict(list)
        self.event_queue = PriorityQueue(maxsize=max_queue_size)
        self.max_queue_size = max_queue_size

    def subscribe(self, event_type: str, handler: Callable, priority: int = 5):
        self.subscribers[event_type].append((priority, handler))

    def publish(self, event: Event):
        try:
            self.event_queue.put((event.priority, time.time(), event), block=False)
        except:
            # Queue is full, log and continue
            print(f"Event queue full, dropping event: {event.type}")

    def process_events(self):
        processed_count = 0
        while processed_count < 10 and not self.event_queue.empty():  # Process up to 10 events per cycle
            try:
                _, _, event = self.event_queue.get(block=False)
                handlers = sorted(self.subscribers.get(event.type, []))

                for priority, handler in handlers:
                    try:
                        handler(event)
                    except Exception as e:
                        self.handle_handler_error(e, event, handler)

                processed_count += 1
            except:
                break  # No more events to process

    def handle_handler_error(self, error: Exception, event: Event, handler: Callable):
        print(f"Error in handler {handler} for event {event.type}: {error}")

    def has_pending(self) -> bool:
        return not self.event_queue.empty()
```

### Component Health Monitor

```python
import psutil
import threading
from datetime import datetime
from typing import Any, Dict

class HealthMonitor:
    def __init__(self, config: Dict[str, Any]):
        self.components = {}
        self.failure_counts = defaultdict(int)
        self.config = config
        self.check_interval = config.get('health_check', {}).get('interval', 30)
        self.heartbeat_timeout = config.get('health_check', {}).get('heartbeat_timeout', 60)
        self.max_failures = config.get('health_check', {}).get('max_failures', 5)
        self.auto_restart = config.get('health_check', {}).get('auto_restart', True)
        self.monitoring = True
        self.monitor_thread = None

    def register(self, name: str, component: Any, critical: bool = True):
        self.components[name] = {
            'instance': component,
            'critical': critical,
            'last_heartbeat': time.time(),
            'status': 'healthy',
            'restart_count': 0
        }

    def heartbeat(self, name: str):
        if name in self.components:
            self.components[name]['last_heartbeat'] = time.time()
            self.components[name]['status'] = 'healthy'

    def check_heartbeat(self, name: str):
        comp = self.components[name]
        time_since_heartbeat = time.time() - comp['last_heartbeat']

        if time_since_heartbeat > self.heartbeat_timeout:
            comp['status'] = 'unresponsive'
            self.failure_counts[name] += 1

            # Log the issue
            print(f"Component {name} is unresponsive for {time_since_heartbeat:.1f}s")

            if self.failure_counts[name] > self.max_failures:
                if comp['critical']:
                    print(f"CRITICAL: Component {name} is unresponsive, initiating emergency procedures")
                    self.emergency_shutdown()
                else:
                    print(f"Component {name} is unresponsive, disabling")
                    self.disable_component(name)
                    if self.auto_restart:
                        self.restart_component(name)

    def check_resource_usage(self):
        """Check system resource usage"""
        memory_percent = psutil.virtual_memory().percent
        disk_percent = psutil.disk_usage('/').percent
        cpu_percent = psutil.cpu_percent(interval=1)

        resources = {
            'memory_percent': memory_percent,
            'disk_percent': disk_percent,
            'cpu_percent': cpu_percent
        }

        # Check if resources are too high
        if memory_percent > 90:
            print(f"WARNING: Memory usage is high: {memory_percent}%")

        if disk_percent > 95:
            print(f"CRITICAL: Disk usage is high: {disk_percent}%")
            # Trigger disk cleanup
            self.trigger_disk_cleanup()

        if cpu_percent > 90:
            print(f"WARNING: CPU usage is high: {cpu_percent}%")

        return resources

    def check_all(self):
        """Check all components and resources"""
        # Check heartbeats for all components
        for name in list(self.components.keys()):
            self.check_heartbeat(name)

        # Check system resources
        self.check_resource_usage()

    def restart_component(self, name: str):
        """Gracefully restart a failed component"""
        comp = self.components[name]

        if comp['restart_count'] > 5:  # Max restart attempts
            print(f"Component {name} has been restarted 5 times, marking as permanently failed")
            comp['status'] = 'failed'
            return

        print(f"Restarting component {name}")

        try:
            # Try to get current state if component supports it
            old_state = None
            if hasattr(comp['instance'], 'get_state'):
                old_state = comp['instance'].get_state()

            # Create new instance (this would need to be implemented based on the component type)
            # new_instance = self.create_component(name)

            # Restore state if available
            # if old_state and hasattr(new_instance, 'restore_state'):
            #     new_instance.restore_state(old_state)

            # Update component reference
            # self.components[name]['instance'] = new_instance
            self.components[name]['restart_count'] += 1
            self.failure_counts[name] = 0  # Reset failure count

            print(f"Component {name} restarted successfully")
        except Exception as e:
            print(f"Failed to restart component {name}: {e}")

    def disable_component(self, name: str):
        """Disable a non-critical component"""
        print(f"Disabling component {name}")
        # This would involve stopping the component's operations
        if hasattr(self.components[name]['instance'], 'stop'):
            try:
                self.components[name]['instance'].stop()
            except Exception as e:
                print(f"Error stopping component {name}: {e}")

        self.components[name]['status'] = 'disabled'

    def emergency_shutdown(self):
        """Emergency shutdown procedure for critical failures"""
        print("EMERGENCY: Initiating system shutdown due to critical component failures")
        # This would trigger a controlled shutdown
        # Send emergency events, save state, stop services, etc.
        return True

    def trigger_disk_cleanup(self):
        """Trigger disk cleanup if needed"""
        print("Initiating disk cleanup procedures")
        # Implementation would remove old logs, temporary files, etc.
```

### Scheduler (Cron-like)

```python
from datetime import datetime, timedelta
import time
import re
from typing import Callable, Dict, Any, List

class Scheduler:
    def __init__(self, config: Dict[str, Any]):
        self.jobs = []
        self.running = False
        self.timezone = config.get('scheduler', {}).get('timezone', 'UTC')
        self.quiet_hours = config.get('scheduler', {}).get('quiet_hours', {})
        self.config = config

    def add_job(self, func: Callable, trigger: str, args=None, kwargs=None, name: str = None):
        """
        trigger formats:
        - "every 60" (seconds)
        - "daily at 09:00"
        - "weekly on monday at 08:00"
        - "cron */5 * * * *" (standard cron)
        """
        job = {
            'name': name or f"job_{len(self.jobs)}",
            'func': func,
            'trigger': self.parse_trigger(trigger),
            'args': args or [],
            'kwargs': kwargs or {},
            'next_run': self.calculate_next_run(trigger),
            'trigger_string': trigger
        }
        self.jobs.append(job)
        return job['name']

    def parse_trigger(self, trigger: str) -> Dict[str, Any]:
        """Parse trigger string into a structured format"""
        trigger_lower = trigger.lower().strip()

        if trigger_lower.startswith('every '):
            # "every 60" -> every 60 seconds
            parts = trigger_lower.split(' ')
            if len(parts) >= 2:
                interval = int(parts[1])
                return {'type': 'interval', 'interval': interval}

        # More complex parsing for other formats would go here
        # For now, we'll just return the original string
        return {'type': 'raw', 'raw': trigger}

    def calculate_next_run(self, trigger: str) -> datetime:
        """Calculate the next run time for a trigger"""
        trigger_lower = trigger.lower().strip()

        if trigger_lower.startswith('every '):
            parts = trigger_lower.split(' ')
            if len(parts) >= 2:
                interval = int(parts[1])
                return datetime.now() + timedelta(seconds=interval)

        # Placeholder for more complex scheduling
        return datetime.now()

    def run_pending(self):
        """Run pending scheduled jobs"""
        now = datetime.now()
        for job in self.jobs:
            if job['next_run'] <= now:
                # Check quiet hours if configured
                if self.is_in_quiet_hours() and self.quiet_hours.get('pause_non_urgent', False):
                    # Skip non-urgent jobs during quiet hours
                    continue

                try:
                    job['func'](*job['args'], **job['kwargs'])
                    print(f"Executed scheduled job: {job['name']}")
                except Exception as e:
                    print(f"Error executing job {job['name']}: {e}")
                finally:
                    job['next_run'] = self.calculate_next_run(job['trigger_string'])

    def is_in_quiet_hours(self) -> bool:
        """Check if current time is in quiet hours"""
        if not self.quiet_hours:
            return False

        start_str = self.quiet_hours.get('start', '22:00')
        end_str = self.quiet_hours.get('end', '08:00')

        try:
            start_hour, start_min = map(int, start_str.split(':'))
            end_hour, end_min = map(int, end_str.split(':'))

            current_time = datetime.now().time()
            start_time = datetime.now().replace(hour=start_hour, minute=start_min).time()
            end_time = datetime.now().replace(hour=end_hour, minute=end_min).time()

            if start_time <= end_time:  # Same day (e.g. 10 AM to 6 PM)
                return start_time <= current_time <= end_time
            else:  # Cross midnight (e.g. 10 PM to 6 AM)
                return current_time >= start_time or current_time <= end_time
        except:
            return False
```

### Event Types

```python
class EventTypes:
    # Watcher events
    NEW_ITEM_DETECTED = "new_item"
    WATCHER_ERROR = "watcher_error"
    WATCHER_STARTED = "watcher_started"
    WATCHER_STOPPED = "watcher_stopped"

    # Planning events
    PLAN_CREATED = "plan_created"
    PLAN_EXECUTED = "plan_executed"
    PLAN_FAILED = "plan_failed"
    PLAN_PAUSED = "plan_paused"

    # Approval events
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_REJECTED = "approval_rejected"
    APPROVAL_EXPIRED = "approval_expired"

    # MCP events
    MCP_ACTION_SUCCESS = "mcp_success"
    MCP_ACTION_FAILURE = "mcp_failure"
    MCP_SERVER_DOWN = "mcp_down"
    MCP_SERVER_UP = "mcp_up"
    MCP_SERVER_CONNECTED = "mcp_connected"
    MCP_SERVER_DISCONNECTED = "mcp_disconnected"

    # System events
    STARTUP = "system_startup"
    SHUTDOWN = "system_shutdown"
    HEALTH_CHECK = "health_check"
    CONFIG_RELOAD = "config_reload"
    STATE_RESTORED = "state_restored"
    STATE_SAVED = "state_saved"

    # Scheduled events
    DAILY_BRIEFING = "daily_briefing"
    WEEKLY_AUDIT = "weekly_audit"
    MONTHLY_REPORT = "monthly_report"

    # Resource events
    HIGH_MEMORY_USAGE = "high_memory"
    HIGH_DISK_USAGE = "high_disk"
    RESOURCE_THRESHOLD_CROSSED = "resource_threshold_crossed"

    # Recovery events
    RECOVERY_STARTED = "recovery_started"
    RECOVERY_COMPLETED = "recovery_completed"
    RECOVERY_FAILED = "recovery_failed"
```

### Main Orchestrator Loop

```python
import asyncio
import json
from pathlib import Path
from typing import Dict, Any, Optional
import logging

class SystemState:
    def __init__(self, state_dir: str = "./State"):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(exist_ok=True)
        self.state_file = self.state_dir / "system_state.json"
        self.state = self.load()

    def load(self) -> Dict[str, Any]:
        """Load system state from file"""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading state: {e}, starting with empty state")
        return {}

    def save(self):
        """Save system state to file"""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2)
        except Exception as e:
            print(f"Error saving state: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        return self.state.get(key, default)

    def set(self, key: str, value: Any):
        self.state[key] = value
        self.save()

class Orchestrator:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.event_bus = EventBus(
            max_queue_size=config.get('event_bus', {}).get('max_queue_size', 1000)
        )
        self.health = HealthMonitor(config)
        self.scheduler = Scheduler(config)
        self.state = SystemState()

        # Component references
        self.watchers = {}
        self.mcp_servers = {}
        self.planner = None
        self.approval_manager = None

        self.running = False
        self.tier = config.get('tier', 'bronze')

        # Set up logging
        log_level = getattr(logging, config.get('log_level', 'INFO'))
        logging.basicConfig(level=log_level)
        self.logger = logging.getLogger(__name__)

    def initialize(self):
        """Startup sequence"""
        self.logger.info("Initializing orchestrator...")

        self.load_state()
        self.initialize_watchers()
        self.initialize_mcp_servers()
        self.initialize_planner()
        self.initialize_approval_manager()
        self.setup_scheduled_jobs()
        self.subscribe_to_events()

        self.event_bus.publish(Event(
            type=EventTypes.STARTUP,
            timestamp=time.time(),
            data={'tier': self.tier, 'timestamp': time.time()}
        ))

        self.logger.info("Orchestrator initialized successfully")

    def load_state(self):
        """Load system state at startup"""
        # This would load the state of various components
        recovery_file = Path("./State/recovery.json")
        if recovery_file.exists():
            # Handle recovery from crash
            self.logger.info("Recovery file found, attempting recovery")
            self.event_bus.publish(Event(
                type=EventTypes.RECOVERY_STARTED,
                timestamp=time.time(),
                data={'recovery_file': str(recovery_file)}
            ))
            # Additional recovery logic would go here

    def initialize_watchers(self):
        """Initialize watcher components"""
        watcher_config = self.config.get('components', {}).get('watchers', {})
        start_order = watcher_config.get('start_order', ['filesystem'])
        stagger_delay = watcher_config.get('stagger_delay', 5)

        for i, watcher_type in enumerate(start_order):
            # In a real implementation, we'd create actual watcher instances
            # For now, we'll simulate them with mock objects
            self.watchers[watcher_type] = {
                'name': watcher_type,
                'status': 'initialized',
                'start_time': time.time()
            }

            # Register with health monitor
            self.health.register(watcher_type, self.watchers[watcher_type], critical=True)

            # Simulate staggered startup
            if i < len(start_order) - 1:  # Don't delay after the last one
                time.sleep(stagger_delay)

    def initialize_mcp_servers(self):
        """Initialize MCP server components"""
        for name in ['email', 'linkedin']:  # Example servers
            self.mcp_servers[name] = {
                'name': name,
                'status': 'initialized',
                'start_time': time.time()
            }

            # Register with health monitor
            self.health.register(name, self.mcp_servers[name], critical=True)

    def initialize_planner(self):
        """Initialize planning component"""
        self.planner = {
            'status': 'initialized',
            'start_time': time.time()
        }
        self.health.register('planner', self.planner, critical=True)

    def initialize_approval_manager(self):
        """Initialize approval management component"""
        self.approval_manager = {
            'status': 'initialized',
            'start_time': time.time()
        }
        self.health.register('approval_manager', self.approval_manager, critical=True)

    def setup_scheduled_jobs(self):
        """Set up scheduled tasks"""
        # Add default jobs based on tier
        if self.tier in ['silver', 'gold', 'platinum']:
            self.scheduler.add_job(
                self.daily_briefing,
                "daily at 08:00",
                name="daily_briefing"
            )
            self.scheduler.add_job(
                self.weekly_audit,
                "weekly on monday at 08:00",
                name="weekly_audit"
            )

    def daily_briefing(self):
        """Generate daily system briefing"""
        self.logger.info("Generating daily briefing")
        self.event_bus.publish(Event(
            type=EventTypes.DAILY_BRIEFING,
            timestamp=time.time(),
            data={'date': datetime.now().strftime('%Y-%m-%d')}
        ))

    def weekly_audit(self):
        """Perform weekly system audit"""
        self.logger.info("Performing weekly audit")
        self.event_bus.publish(Event(
            type=EventTypes.WEEKLY_AUDIT,
            timestamp=time.time(),
            data={'date': datetime.now().strftime('%Y-%m-%d')}
        ))

    def subscribe_to_events(self):
        """Subscribe to relevant events"""
        # Subscribe to critical system events
        self.event_bus.subscribe(EventTypes.SHUTDOWN, self.handle_shutdown_request)
        self.event_bus.subscribe(EventTypes.HEALTH_CHECK, self.handle_health_check)
        self.event_bus.subscribe(EventTypes.NEW_ITEM_DETECTED, self.handle_new_item)
        self.event_bus.subscribe(EventTypes.APPROVAL_GRANTED, self.handle_approval_granted)
        self.event_bus.subscribe(EventTypes.WATCHER_ERROR, self.handle_watcher_error)
        self.event_bus.subscribe(EventTypes.MCP_ACTION_SUCCESS, self.handle_mcp_success)
        self.event_bus.subscribe(EventTypes.MCP_ACTION_FAILURE, self.handle_mcp_failure)

    def handle_new_item(self, event: Event):
        """Handle newly detected items"""
        item_data = event.data.get('item', {})
        self.logger.info(f"New item detected: {item_data.get('type', 'unknown')}")

        # In a real system, this would create a plan for the new item
        # For now, just log it

    def handle_approval_granted(self, event: Event):
        """Handle approved actions"""
        approval_data = event.data
        self.logger.info(f"Approval granted: {approval_data.get('approval_id')}")

        # Execute the approved action
        # This would typically involve calling an MCP server

    def handle_watcher_error(self, event: Event):
        """Handle watcher errors"""
        error_data = event.data
        watcher_name = error_data.get('watcher_name', 'unknown')
        self.logger.error(f"Watcher error in {watcher_name}: {error_data.get('error')}")

        # Log to health monitor and potentially restart watcher

    def handle_mcp_success(self, event: Event):
        """Handle successful MCP actions"""
        action_data = event.data
        self.logger.info(f"MCP action successful: {action_data.get('action_type')}")

    def handle_mcp_failure(self, event: Event):
        """Handle failed MCP actions"""
        action_data = event.data
        self.logger.error(f"MCP action failed: {action_data.get('action_type')}")
        self.logger.error(f"Error: {action_data.get('error')}")

    def handle_health_check(self, event: Event):
        """Handle health check requests"""
        # This could trigger a more detailed health assessment
        pass

    def handle_shutdown_request(self, event: Event):
        """Handle shutdown requests"""
        self.logger.info("Shutdown request received")
        self.running = False

    def run(self):
        """Main event loop"""
        self.logger.info("Starting orchestrator main loop")
        self.running = True

        while self.running:
            try:
                # Process events
                self.event_bus.process_events()

                # Check component health
                self.health.check_all()

                # Run scheduled jobs
                self.scheduler.run_pending()

                # Adaptive sleep (faster if events pending)
                if self.event_bus.has_pending():
                    time.sleep(0.1)
                else:
                    time.sleep(1)

            except KeyboardInterrupt:
                self.logger.info("Keyboard interrupt received")
                self.shutdown()
            except Exception as e:
                self.logger.error(f"Critical error in orchestrator: {e}")
                self.handle_critical_error(e)

    def shutdown(self):
        """Graceful shutdown"""
        self.logger.info("Initiating graceful shutdown")
        self.running = False

        self.event_bus.publish(Event(
            type=EventTypes.SHUTDOWN,
            timestamp=time.time(),
            data={'reason': 'graceful_shutdown', 'timestamp': time.time()}
        ))

        # Save all component states
        for name, comp in self.health.components.items():
            if hasattr(comp['instance'], 'get_state'):
                try:
                    state = comp['instance'].get_state()
                    self.state.set(f"component_{name}_state", state)
                except Exception as e:
                    self.logger.error(f"Error saving state for {name}: {e}")

        # Stop watchers
        for name, watcher in self.watchers.items():
            try:
                if hasattr(watcher, 'stop'):
                    watcher.stop()
            except Exception as e:
                self.logger.error(f"Error stopping watcher {name}: {e}")

        # Disconnect MCP servers
        for name, mcp in self.mcp_servers.items():
            try:
                if hasattr(mcp, 'disconnect'):
                    mcp.disconnect()
            except Exception as e:
                self.logger.error(f"Error disconnecting MCP {name}: {e}")

        # Save final state
        self.state.save()
        self.logger.info("Shutdown complete")

    def handle_critical_error(self, error: Exception):
        """Handle critical system errors"""
        self.logger.error(f"Critical error occurred: {error}")
        # In a real implementation, this might trigger emergency procedures
        # For now, we'll just log and continue
        self.event_bus.publish(Event(
            type=EventTypes.RECOVERY_STARTED,
            timestamp=time.time(),
            data={'error': str(error), 'type': 'critical_error'}
        ))
```

## Configuration Schema

```yaml
orchestrator:
  # System settings
  tier: silver  # bronze, silver, gold, platinum
  dev_mode: true
  log_level: INFO

  # Event bus
  event_bus:
    max_queue_size: 1000
    priority_levels: 5

  # Health monitoring
  health_check:
    interval: 30  # seconds
    heartbeat_timeout: 60
    max_failures: 5
    auto_restart: true

  # Resource limits
  resources:
    max_memory_mb: 1024
    max_disk_usage_percent: 90
    pause_on_high_load: true

  # Scheduling
  scheduler:
    timezone: "America/New_York"
    quiet_hours:
      start: "22:00"
      end: "08:00"
      pause_non_urgent: true

  # Component-specific
  components:
    watchers:
      start_order: ["filesystem", "gmail", "whatsapp", "linkedin"]
      stagger_delay: 5  # seconds between starts

    mcp_servers:
      connection_timeout: 30
      retry_attempts: 3

    planner:
      max_concurrent_plans: 5
      timeout_per_plan: 300  # seconds
```

## Integration Points

- **Watchers**: Register with orchestrator, publish NEW_ITEM_DETECTED events
- **Task Planner**: Subscribes to NEW_ITEM_DETECTED, publishes PLAN_CREATED
- **Approval Manager**: Subscribes to PLAN_CREATED (if MCP needed), publishes APPROVAL_*
- **MCP Servers**: Subscribes to APPROVAL_GRANTED, executes actions
- **Dashboard**: Subscribes to all events, updates real-time status
- **Logs**: All events logged to /Logs/events_YYYY-MM-DD.jsonl

## Recovery Scenarios

### Crash Recovery
On startup, check for /State/recovery.json
- Reload in-progress plans
- Check /Pending_Approval/ for stale approvals
- Resume watchers from last checkpoint

### Network Outage
- Detect MCP server disconnections
- Queue actions locally
- Retry with exponential backoff
- Resume normal operation when restored

### Disk Full
- Monitor disk every 60s
- If >90% full: pause non-essential logging
- If >95% full: pause all watchers, alert human
- Resume when space is available

## Best Practices

### Resilience
- Implement circuit breakers for unstable components
- Use graceful degradation when components fail
- Design for partial functionality when possible
- Implement comprehensive error handling

### Performance
- Use priority queues for time-sensitive events
- Implement adaptive polling based on system load
- Monitor resource usage and throttle when needed
- Optimize for minimal latency in critical paths

### Scalability
- Design components to be independent and loosely coupled
- Use asynchronous processing where possible
- Implement proper resource management
- Monitor system performance under load

## Validation Checklist

When implementing an orchestration system, verify:
- [ ] All components are properly registered with health monitor
- [ ] Event bus handles high-volume scenarios gracefully
- [ ] Scheduling system respects quiet hours
- [ ] Recovery procedures work correctly after crashes
- [ ] Resource management prevents system overload
- [ ] Component lifecycle is managed properly
- [ ] Error handling is comprehensive
- [ ] Logging captures all important events
- [ ] Integration with all other system components works
- [ ] Graceful degradation works as expected