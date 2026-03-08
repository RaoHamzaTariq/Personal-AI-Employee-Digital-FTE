"""
HamzAI Digital FTE Startup Script
Initializes all components and starts the complete system with error recovery.
"""
import asyncio
import logging
import signal
import sys
import threading
import time
from pathlib import Path
from datetime import datetime

from Core.config import Config
from Core.audit_logger import audit_logger
from Core.error_recovery_system import error_recovery_system, setup_signal_handlers
from orchestrator import HamzOrchestrator


def setup_logging():
    """Setup comprehensive logging for the entire system."""
    Config.LOGS.mkdir(exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(Config.LOGS / "hamzai_startup.log"),
        ],
    )

    logger = logging.getLogger("HamzAI.Startup")
    return logger


async def initialize_components():
    """Initialize all HamzAI components with error recovery."""
    logger = logging.getLogger("HamzAI.Startup")

    logger.info("Starting HamzAI Digital FTE initialization...")

    try:
        # Initialize error recovery system
        logger.info("Initializing Error Recovery System...")
        error_recovery_system.register_component("startup_system")
        error_recovery_system.heartbeat("startup_system")

        # Initialize audit logging
        logger.info("Initializing Audit Logging System...")
        audit_logger.log_action(
            action_type="system_startup",
            actor="startup_script",
            target="hamzai_system",
            parameters={"startup_time": datetime.now().isoformat()},
            approval_status="not_applicable",
            approved_by="system",
            result="initializing"
        )

        # Initialize all MCP servers in background tasks
        logger.info("Initializing MCP Servers...")
        from mcp_servers.email_mcp_server import create_email_mcp_server
        from mcp_servers.linkedin_mcp_server import create_linkedin_mcp_server
        from mcp_servers.facebook_mcp_server import create_facebook_mcp_server
        from mcp_servers.x_mcp_server import create_x_mcp_server
        from mcp_servers.browser_mcp_server import create_browser_mcp_server
        from mcp_servers.calendar_mcp_server import create_calendar_mcp_server
        from mcp_servers.odoo_mcp_server import create_odoo_mcp_server

        # Register these as system components
        error_recovery_system.register_component("email_mcp")
        error_recovery_system.register_component("linkedin_mcp")
        error_recovery_system.register_component("facebook_mcp")
        error_recovery_system.register_component("x_mcp")
        error_recovery_system.register_component("browser_mcp")
        error_recovery_system.register_component("calendar_mcp")
        error_recovery_system.register_component("odoo_mcp")

        logger.info("MCP Servers registered with error recovery")

        # Initialize accounting integration
        logger.info("Initializing Accounting Integration...")
        from Core.accounting_integration import accounting_integration
        error_recovery_system.register_component("accounting_integration")
        error_recovery_system.heartbeat("accounting_integration")

        # Initialize briefing manager
        logger.info("Initializing Briefing Manager...")
        from Core.briefing_manager import briefing_manager
        error_recovery_system.register_component("briefing_manager")
        error_recovery_system.heartbeat("briefing_manager")

        logger.info("All components initialized successfully")

        # Log successful initialization
        audit_logger.log_action(
            action_type="system_initialized",
            actor="startup_script",
            target="hamzai_system",
            parameters={"components_count": 10},  # Approximate count
            approval_status="not_applicable",
            approved_by="system",
            result="success"
        )

        return True

    except Exception as e:
        logger.error(f"Failed to initialize components: {str(e)}")
        audit_logger.log_action(
            action_type="system_initialization_failed",
            actor="startup_script",
            target="hamzai_system",
            parameters={"error": str(e)},
            approval_status="not_applicable",
            approved_by="system",
            result="failed"
        )
        return False


def run_orchestrator_daemon():
    """Run the orchestrator in daemon mode."""
    logger = logging.getLogger("HamzAI.Startup")

    try:
        logger.info("Starting HamzAI Orchestrator in daemon mode...")
        orchestrator = HamzOrchestrator()
        orchestrator.run_daemon()

    except Exception as e:
        logger.error(f"Orchestrator failed: {str(e)}")
        audit_logger.log_action(
            action_type="orchestrator_failed",
            actor="startup_script",
            target="orchestrator",
            parameters={"error": str(e)},
            approval_status="not_applicable",
            approved_by="system",
            result="failed"
        )


async def run_health_monitor():
    """Run periodic health monitoring."""
    logger = logging.getLogger("HamzAI.Startup")

    while True:
        try:
            # Generate health report every 15 minutes
            health_report = await error_recovery_system.get_system_health()
            logger.info(f"System health: {health_report['health_percentage']:.1f}% healthy")

            # Clean up old errors every hour
            if datetime.now().minute == 0:
                await error_recovery_system.cleanup_old_errors(days=7)

        except Exception as e:
            logger.error(f"Error in health monitor: {str(e)}")

        await asyncio.sleep(900)  # 15 minutes


async def main():
    """Main startup function."""
    logger = setup_logging()

    # Setup signal handlers for graceful shutdown
    setup_signal_handlers()

    logger.info("=" * 60)
    logger.info("🚀 HamzAI Digital FTE - Gold Tier Startup Sequence 🚀")
    logger.info("=" * 60)

    # Initialize all components
    if not await initialize_components():
        logger.error("Failed to initialize components. Exiting...")
        sys.exit(1)

    # Run health monitor in background
    health_task = asyncio.create_task(run_health_monitor())

    try:
        # Start orchestrator (this will block)
        run_orchestrator_daemon()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal. Shutting down...")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
    finally:
        # Cancel health monitor
        health_task.cancel()

        # Log shutdown
        audit_logger.log_action(
            action_type="system_shutdown",
            actor="startup_script",
            target="hamzai_system",
            parameters={"shutdown_time": datetime.now().isoformat()},
            approval_status="not_applicable",
            approved_by="system",
            result="completed"
        )

        logger.info("HamzAI Digital FTE shutdown completed.")
        sys.exit(0)


if __name__ == "__main__":
    asyncio.run(main())