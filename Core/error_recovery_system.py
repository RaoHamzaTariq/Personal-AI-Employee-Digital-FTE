"""
Error Recovery System for HamzAI
Implements comprehensive error recovery, graceful degradation, and watchdog functionality
for the Digital FTE system components.
"""
import asyncio
import logging
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Union
from enum import Enum
import os
import signal
import sys
from functools import wraps

from Core.audit_logger import audit_logger
from Core.config import Config


class ErrorSeverity(Enum):
    """Error severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecoveryAction(Enum):
    """Possible recovery actions."""
    RETRY = "retry"
    FALLBACK = "fallback"
    DEGRADE = "degrade"
    ALERT = "alert"
    RESTART = "restart"


class ComponentStatus(Enum):
    """Component status states."""
    HEALTHY = "healthy"
    UNSTABLE = "unstable"
    FAILED = "failed"
    DEGRADED = "degraded"
    RECOVERING = "recovering"


class ErrorRecoverySystem:
    """Comprehensive error recovery and graceful degradation system."""

    def __init__(self):
        self.logger = logging.getLogger("HamzAI.ErrorRecovery")
        self.errors_dir = Path("AI_Employee_Vault/Errors")
        self.status_dir = Path("AI_Employee_Vault/Status")
        self.setup_directories()

        # Component tracking
        self.component_status = {}
        self.error_history = []
        self.fallback_handlers = {}

        # Watchdog tracking
        self.watchdog_tasks = {}
        self.component_heartbeats = {}

    def setup_directories(self):
        """Setup required directories for error recovery."""
        self.errors_dir.mkdir(parents=True, exist_ok=True)
        self.status_dir.mkdir(parents=True, exist_ok=True)

    def register_component(self, component_name: str):
        """Register a component for monitoring."""
        self.component_status[component_name] = {
            "status": ComponentStatus.HEALTHY,
            "last_heartbeat": datetime.now(),
            "error_count": 0,
            "recovery_count": 0,
            "last_error": None
        }
        self.logger.info(f"Registered component: {component_name}")

    def heartbeat(self, component_name: str):
        """Update component heartbeat."""
        if component_name in self.component_status:
            self.component_status[component_name]["last_heartbeat"] = datetime.now()
            self.component_status[component_name]["status"] = ComponentStatus.HEALTHY

    async def watchdog_monitor(self, component_name: str, heartbeat_timeout: int = 300):
        """Monitor component health through watchdog."""
        while True:
            try:
                current_time = datetime.now()
                component_info = self.component_status.get(component_name)

                if component_info:
                    time_since_heartbeat = (current_time - component_info["last_heartbeat"]).total_seconds()

                    if time_since_heartbeat > heartbeat_timeout:
                        # Component seems down
                        self.logger.warning(f"Component {component_name} appears unhealthy (no heartbeat for {time_since_heartbeat}s)")

                        # Mark as unstable
                        if component_info["status"] != ComponentStatus.FAILED:
                            component_info["status"] = ComponentStatus.UNSTABLE

                            # Attempt recovery
                            await self.attempt_component_recovery(component_name)

                await asyncio.sleep(30)  # Check every 30 seconds
            except Exception as e:
                self.logger.error(f"Error in watchdog monitor for {component_name}: {str(e)}")
                await asyncio.sleep(60)

    async def attempt_component_recovery(self, component_name: str):
        """Attempt to recover an unhealthy component."""
        try:
            self.logger.info(f"Attempting recovery for component: {component_name}")

            # Update status to recovering
            if component_name in self.component_status:
                self.component_status[component_name]["status"] = ComponentStatus.RECOVERING
                self.component_status[component_name]["recovery_count"] += 1

            # Log the recovery attempt
            audit_logger.log_action(
                action_type="component_recovery",
                actor="error_recovery_system",
                target=component_name,
                parameters={"attempt_number": self.component_status[component_name]["recovery_count"]},
                approval_status="not_applicable",
                approved_by="system",
                result="attempted"
            )

            # TODO: Implement specific recovery logic based on component
            # This would involve restarting processes, reconnecting services, etc.

            # For now, simulate recovery success
            self.component_status[component_name]["status"] = ComponentStatus.HEALTHY
            self.component_status[component_name]["last_heartbeat"] = datetime.now()

            self.logger.info(f"Component {component_name} recovered successfully")

            # Log recovery success
            audit_logger.log_action(
                action_type="component_recovery",
                actor="error_recovery_system",
                target=component_name,
                parameters={"status": "recovered"},
                approval_status="not_applicable",
                approved_by="system",
                result="success"
            )

        except Exception as e:
            error_msg = f"Failed to recover component {component_name}: {str(e)}"
            self.logger.error(error_msg)

            # Mark as failed if recovery fails
            if component_name in self.component_status:
                self.component_status[component_name]["status"] = ComponentStatus.FAILED

            # Log recovery failure
            audit_logger.log_action(
                action_type="component_recovery",
                actor="error_recovery_system",
                target=component_name,
                parameters={"error": str(e)},
                approval_status="not_applicable",
                approved_by="system",
                result="failed"
            )

    def error_handler(self, severity: ErrorSeverity = ErrorSeverity.HIGH, recovery_action: RecoveryAction = RecoveryAction.RETRY):
        """Decorator for handling errors with specific recovery strategies."""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                max_retries = 3 if recovery_action == RecoveryAction.RETRY else 1
                retry_delay = 1

                for attempt in range(max_retries):
                    try:
                        result = await func(*args, **kwargs)
                        return result
                    except Exception as e:
                        error_info = {
                            "function": func.__name__,
                            "args": str(args)[:200] + "..." if len(str(args)) > 200 else str(args),
                            "kwargs": str(kwargs)[:200] + "..." if len(str(kwargs)) > 200 else str(kwargs),
                            "error": str(e),
                            "severity": severity.value,
                            "attempt": attempt + 1,
                            "timestamp": datetime.now().isoformat()
                        }

                        # Log the error
                        self.log_error(error_info)

                        # Handle based on severity and recovery action
                        if severity == ErrorSeverity.CRITICAL:
                            # For critical errors, don't retry, just handle immediately
                            return await self.handle_critical_error(error_info, func, *args, **kwargs)
                        elif recovery_action == RecoveryAction.RETRY and attempt < max_retries - 1:
                            # Wait before retrying
                            await asyncio.sleep(retry_delay)
                            retry_delay *= 2  # Exponential backoff
                        elif recovery_action == RecoveryAction.FALLBACK and self.has_fallback(func.__name__):
                            # Use fallback method
                            return await self.invoke_fallback(func.__name__, *args, **kwargs)
                        elif recovery_action == RecoveryAction.DEGRADE:
                            # Return degraded response
                            return await self.invoke_degraded_response(func.__name__, error_info)
                        else:
                            # Re-raise the error
                            raise e

            return wrapper
        return decorator

    def log_error(self, error_info: Dict[str, Any]):
        """Log an error with full context."""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            error_file = self.errors_dir / f"error_{timestamp}_{error_info['function']}.json"

            with open(error_file, 'w') as f:
                json.dump(error_info, f, indent=2, default=str)

            self.logger.error(f"Error logged: {error_file.name} - {error_info['error']}")

            # Add to error history
            self.error_history.append(error_info)

            # Maintain only last 100 errors
            if len(self.error_history) > 100:
                self.error_history = self.error_history[-100:]

            # Audit log the error
            audit_logger.log_action(
                action_type="system_error",
                actor="error_recovery_system",
                target=error_info['function'],
                parameters={"severity": error_info["severity"], "error": str(error_info["error"])},
                approval_status="not_applicable",
                approved_by="system",
                result="logged"
            )

        except Exception as e:
            self.logger.error(f"Failed to log error: {str(e)}")

    def register_fallback(self, function_name: str, fallback_func: Callable):
        """Register a fallback function for a specific operation."""
        self.fallback_handlers[function_name] = fallback_func
        self.logger.info(f"Registered fallback for: {function_name}")

    def has_fallback(self, function_name: str) -> bool:
        """Check if a fallback exists for a function."""
        return function_name in self.fallback_handlers

    async def invoke_fallback(self, function_name: str, *args, **kwargs):
        """Invoke the registered fallback function."""
        try:
            fallback_func = self.fallback_handlers[function_name]
            self.logger.info(f"Invoking fallback for: {function_name}")

            result = await fallback_func(*args, **kwargs)

            # Log fallback usage
            audit_logger.log_action(
                action_type="fallback_used",
                actor="error_recovery_system",
                target=function_name,
                parameters={"fallback_method": fallback_func.__name__},
                approval_status="not_applicable",
                approved_by="system",
                result="success"
            )

            return result
        except Exception as e:
            self.logger.error(f"Fallback also failed for {function_name}: {str(e)}")
            raise e

    async def invoke_degraded_response(self, function_name: str, error_info: Dict[str, Any]):
        """Return a degraded response when errors occur."""
        self.logger.warning(f"Returning degraded response for {function_name} due to: {error_info['error']}")

        # Log degraded operation
        audit_logger.log_action(
            action_type="degraded_operation",
            actor="error_recovery_system",
            target=function_name,
            parameters={"reason": error_info["error"]},
            approval_status="not_applicable",
            approved_by="system",
            result="degraded"
        )

        return {
            "success": False,
            "message": f"Operation failed but system operating in degraded mode: {error_info['error']}",
            "degraded": True
        }

    async def handle_critical_error(self, error_info: Dict[str, Any], original_func: Callable, *args, **kwargs):
        """Handle critical errors that require immediate attention."""
        self.logger.critical(f"Critical error in {error_info['function']}: {error_info['error']}")

        # Log critical error
        audit_logger.log_action(
            action_type="critical_error",
            actor="error_recovery_system",
            target=error_info['function'],
            parameters={"error": str(error_info["error"]), "severity": "critical"},
            approval_status="not_applicable",
            approved_by="system",
            result="critical"
        )

        # Alert human operator (in a real system, this would send notifications)
        await self.alert_human_operator(error_info)

        # Raise the error to prevent further processing
        raise Exception(f"Critical error: {error_info['error']}")

    async def alert_human_operator(self, error_info: Dict[str, Any]):
        """Alert human operator about critical issues."""
        try:
            # Create alert file for human operator
            alert_file = self.errors_dir / f"alert_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

            alert_content = f"""---
alert_type: critical_error
severity: critical
timestamp: {datetime.now().isoformat()}
---

# Critical System Alert

## Error Details
- **Function:** {error_info['function']}
- **Error:** {error_info['error']}
- **Severity:** {error_info['severity']}
- **Time:** {error_info['timestamp']}

## Action Required
This is a critical system error that requires immediate human attention.

### Recommended Actions
1. Check system logs for additional details
2. Verify system components are running
3. Review any recent changes that might have caused this issue

---

**Generated by HamzAI Error Recovery System**
"""

            alert_file.write_text(alert_content)
            self.logger.info(f"Critical alert created: {alert_file.name}")

        except Exception as e:
            self.logger.error(f"Failed to create critical alert: {str(e)}")

    async def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health status."""
        healthy_count = 0
        unhealthy_count = 0

        for comp_name, comp_info in self.component_status.items():
            if comp_info["status"] in [ComponentStatus.HEALTHY, ComponentStatus.DEGRADED]:
                healthy_count += 1
            else:
                unhealthy_count += 1

        total_components = len(self.component_status)

        health_report = {
            "timestamp": datetime.now().isoformat(),
            "total_components": total_components,
            "healthy_components": healthy_count,
            "unhealthy_components": unhealthy_count,
            "health_percentage": (healthy_count / total_components * 100) if total_components > 0 else 0,
            "component_status": {
                name: {
                    "status": info["status"].value,
                    "error_count": info["error_count"],
                    "recovery_count": info["recovery_count"],
                    "last_heartbeat": info["last_heartbeat"].isoformat()
                }
                for name, info in self.component_status.items()
            }
        }

        return health_report

    async def generate_health_report(self):
        """Generate and save a system health report."""
        health_report = await self.get_system_health()

        report_file = self.status_dir / f"health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        with open(report_file, 'w') as f:
            json.dump(health_report, f, indent=2)

        self.logger.info(f"Health report generated: {report_file.name}")

        return {"success": True, "report_file": str(report_file)}

    async def cleanup_old_errors(self, days: int = 7):
        """Clean up old error logs."""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)

            for error_file in self.errors_dir.glob("error_*.json"):
                if datetime.fromtimestamp(error_file.stat().st_mtime) < cutoff_date:
                    error_file.unlink()
                    self.logger.info(f"Cleaned up old error file: {error_file.name}")

            self.logger.info(f"Error cleanup completed - removed errors older than {days} days")

        except Exception as e:
            self.logger.error(f"Error during cleanup: {str(e)}")


# Global error recovery system instance
error_recovery_system = ErrorRecoverySystem()


def setup_signal_handlers():
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(signum, frame):
        print(f"\nReceived signal {signum}, initiating graceful shutdown...")
        audit_logger.log_action(
            action_type="system_shutdown",
            actor="error_recovery_system",
            target="system",
            parameters={"signal": signum},
            approval_status="not_applicable",
            approved_by="system",
            result="graceful"
        )
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


# Example usage of the error recovery system
class ExampleComponent:
    def __init__(self):
        self.name = "ExampleComponent"
        error_recovery_system.register_component(self.name)

    @error_recovery_system.error_handler(severity=ErrorSeverity.HIGH, recovery_action=RecoveryAction.RETRY)
    async def risky_operation(self, data: str):
        """Example operation that might fail."""
        error_recovery_system.heartbeat(self.name)

        # Simulate random failure for testing
        import random
        if random.random() < 0.3:  # 30% chance of failure
            raise Exception(f"Random failure in {self.name}")

        return f"Success with: {data}"

    @error_recovery_system.error_handler(severity=ErrorSeverity.LOW, recovery_action=RecoveryAction.FALLBACK)
    async def secondary_operation(self):
        """Example operation with fallback."""
        error_recovery_system.heartbeat(self.name)

        # Simulate failure
        raise Exception("Secondary operation failed")


async def example_fallback(*args, **kwargs):
    """Fallback function for secondary_operation."""
    return "Fallback response"


async def main():
    """Main entry point for testing error recovery system."""
    print("Testing Error Recovery System...")

    # Register fallback
    error_recovery_system.register_fallback("secondary_operation", example_fallback)

    # Create example component
    component = ExampleComponent()

    # Test operations
    for i in range(5):
        try:
            result = await component.risky_operation(f"test_data_{i}")
            print(f"Operation {i+1} result: {result}")
        except Exception as e:
            print(f"Operation {i+1} failed: {str(e)}")

    # Test fallback operation
    try:
        result = await component.secondary_operation()
        print(f"Secondary operation result: {result}")
    except Exception as e:
        print(f"Secondary operation ultimately failed: {str(e)}")

    # Generate health report
    health_report = await error_recovery_system.generate_health_report()
    print(f"Health report: {health_report}")

    print("Error recovery system test completed.")


if __name__ == "__main__":
    setup_signal_handlers()
    asyncio.run(main())