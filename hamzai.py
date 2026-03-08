"""
HamzAI Digital FTE - Gold Tier Implementation
Complete AI Employee system following the COMPLETE_HACKATHON.md requirements.
This file serves as both the command-line interface and the main entry point for the system.
"""
import asyncio
import logging
import signal
import sys
import threading
import time
import argparse
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set UTF-8 encoding for Windows
if os.name == 'nt':
    os.system('chcp 65001 > nul')

from Core.config import Config
from Core.audit_logger import audit_logger
from Core.error_recovery_system import error_recovery_system, setup_signal_handlers
from orchestrator import HamzOrchestrator


class HamzAI:
    def __init__(self):
        self.version = "2.0.0-gold"
        self.parser = argparse.ArgumentParser(description=f"HamzAI Digital FTE v{self.version}")
        self._setup_args()

    def _setup_args(self):
        subparsers = self.parser.add_subparsers(dest="command", help="HamzAI commands")

        # Start (Run the complete system)
        start = subparsers.add_parser("start", help="Start the complete HamzAI system in daemon mode")
        start.add_argument("--daemon", action="store_true", help="Run all watchers forever (production)")
        start.add_argument("--once", action="store_true", help="Run one scan cycle and exit (testing)")
        start.add_argument("--dry-run", action="store_true", help="Simulate actions without executing")

        # Pulse (Status/Health)
        pulse = subparsers.add_parser("pulse", help="Check system health and sentinel status")

        # Triage (Force scan)
        triage = subparsers.add_parser("triage", help="Trigger an immediate scan of all sentinels")

        # Report (Strategy)
        report = subparsers.add_parser("report", help="Generate a strategic status report")

        # Run (Targeted Sentinel)
        run = subparsers.add_parser("run", help="Run a specific sentinel once")
        run.add_argument("sentinel", choices=["gmail", "whatsapp", "linkedin", "facebook", "x", "file", "finance", "all"], help="The sentinel to run")

        # Login (Session Management)
        login = subparsers.add_parser("login", help="Interactively log in to a platform and save session")
        login.add_argument("platform", choices=["whatsapp", "facebook", "linkedin", "x"], help="The platform to log in to")

        # WhatsApp Message Management
        whatsapp = subparsers.add_parser("whatsapp", help="Manage WhatsApp personal messages")
        whatsapp_sub = whatsapp.add_subparsers(dest="whatsapp_action", help="WhatsApp management commands")

        # List pending messages
        list_cmd = whatsapp_sub.add_parser("list", help="List pending WhatsApp messages awaiting approval")

        # Read message content
        read_cmd = whatsapp_sub.add_parser("read", help="Read a specific WhatsApp message")
        read_cmd.add_argument("file", help="Path to the message file in Pending_Approval/WhatsApp/")

        # Update message
        update_cmd = whatsapp_sub.add_parser("update", help="Update a WhatsApp message with new content")
        update_cmd.add_argument("file", help="Path to the message file")
        update_cmd.add_argument("reply", help="New reply content")

        # Approve message
        approve_cmd = whatsapp_sub.add_parser("approve", help="Approve a WhatsApp message for sending")
        approve_cmd.add_argument("file", help="Path to the message file to approve")

        # Stats
        stats_cmd = whatsapp_sub.add_parser("stats", help="Show WhatsApp message statistics")

    async def initialize_components(self):
        """Initialize all HamzAI components with error recovery."""
        logger = logging.getLogger("HamzAI.Main")

        logger.info("Starting HamzAI Digital FTE initialization...")

        try:
            # Initialize error recovery system
            logger.info("Initializing Error Recovery System...")
            error_recovery_system.register_component("main_system")
            error_recovery_system.heartbeat("main_system")

            # Initialize audit logging
            logger.info("Initializing Audit Logging System...")
            audit_logger.log_action(
                action_type="system_startup",
                actor="hamzai_main",
                target="hamzai_system",
                parameters={"startup_time": datetime.now().isoformat()},
                approval_status="not_applicable",
                approved_by="system",
                result="initializing"
            )

            # Initialize all MCP servers in background tasks
            logger.info("Initializing MCP Servers...")
            # Add the mcp-servers directory to the path to allow imports
            import sys, os
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'mcp_servers'))

            from linkedin_mcp_server import create_linkedin_mcp_server
            from facebook_mcp_server import create_facebook_mcp_server
            from x_mcp_server import create_x_mcp_server
            from browser_mcp_server import create_browser_mcp_server
            from calendar_mcp_server import create_calendar_mcp_server
            from odoo_mcp_server import create_odoo_mcp_server

            # Register these as system components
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
                actor="hamzai_main",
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
                actor="hamzai_main",
                target="hamzai_system",
                parameters={"error": str(e)},
                approval_status="not_applicable",
                approved_by="system",
                result="failed"
            )
            return False

    def run_orchestrator_daemon(self, dry_run=False):
        """Run the orchestrator in daemon mode."""
        logger = logging.getLogger("HamzAI.Main")

        try:
            logger.info("Starting HamzAI Orchestrator in daemon mode...")
            orchestrator = HamzOrchestrator(dry_run=dry_run)
            orchestrator.run_daemon()

        except Exception as e:
            logger.error(f"Orchestrator failed: {str(e)}")
            audit_logger.log_action(
                action_type="orchestrator_failed",
                actor="hamzai_main",
                target="orchestrator",
                parameters={"error": str(e)},
                approval_status="not_applicable",
                approved_by="system",
                result="failed"
            )

    async def run_health_monitor(self):
        """Run periodic health monitoring."""
        logger = logging.getLogger("HamzAI.Main")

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

    async def run_system_daemon(self, dry_run=False):
        """Run the complete HamzAI system as a daemon."""
        # Setup logging
        Config.LOGS.mkdir(exist_ok=True)

        logging.basicConfig(
            level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO')),
            format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(Config.LOGS / "hamzai_main.log"),
            ],
        )

        logger = logging.getLogger("HamzAI.Main")

        # Setup signal handlers for graceful shutdown
        setup_signal_handlers()

        logger.info("=" * 60)
        logger.info("🚀 HamzAI Digital FTE - Gold Tier Implementation 🚀")
        logger.info("=" * 60)

        # Initialize all components
        if not await self.initialize_components():
            logger.error("Failed to initialize components. Exiting...")
            sys.exit(1)

        # Run health monitor in background
        health_task = asyncio.create_task(self.run_health_monitor())

        try:
            # Start orchestrator (this will block)
            self.run_orchestrator_daemon(dry_run)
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
                actor="hamzai_main",
                target="hamzai_system",
                parameters={"shutdown_time": datetime.now().isoformat()},
                approval_status="not_applicable",
                approved_by="system",
                result="completed"
            )

            logger.info("HamzAI Digital FTE shutdown completed.")
            sys.exit(0)

    def run(self):
        args = self.parser.parse_args()

        if not args.command:
            self.parser.print_help()
            return

        print(f"--- HamzAI Digital FTE [v{self.version}] ---")

        if args.command == "start":
            # Run the complete system
            asyncio.run(self.run_system_daemon(dry_run=args.dry_run))
        elif args.command == "pulse":
            self.do_pulse()
        elif args.command == "triage":
            self.do_triage()
        elif args.command == "report":
            self.do_report()
        elif args.command == "run":
            self.do_run(args.sentinel)
        elif args.command == "login":
            self.do_login(args.platform)
        elif args.command == "whatsapp":
            self.do_whatsapp(args)

    def do_pulse(self):
        print("[*] Scanning Sentinel Pulse States...")
        sentinels = ["gmail", "whatsapp", "linkedin", "file", "finance"]
        now = time.time()

        for s in sentinels:
            state_file = Config.CONFIG / f"state_{s}.json"
            if state_file.exists():
                try:
                    state = json.loads(state_file.read_text())
                    last_check = state.get("last_check", 0)
                    diff = now - last_check

                    status = "[SUCCESS]" if diff < 3600 else "[STALE]"
                    if diff > 86400: status = "[OFFLINE]"

                    print(f" {status} {s.capitalize()} Sentinel (Last Seen: {int(diff/60)}m ago)")
                except:
                    print(f" [ERROR] reading {s} state.")
            else:
                print(f" [MISSING] {s.capitalize()} Sentinel: NOT CONFIGURED")

        print(f"[*] Context Engine: ACTIVE (Vault: {Config.VAULT_PATH})")
        print(f"[*] Current Tier: {Config.TIER.upper()}")

    def do_triage(self):
        print("[*] Initiating full system triage via Orchestrator...")
        os.system("python orchestrator.py --once")

    def do_report(self):
        print(f"[*] Generating Strategic Report for {datetime.now().strftime('%Y-%m-%d')}...")
        os.system("python orchestrator.py --once")
        print(f"[SUCCESS] Report trigger sent. Check {Config.PLANS}/PROMPT_daily_briefing.md")

    def do_run(self, sentinel):
        print(f"[*] Launching {sentinel} Sentinel Execution...")
        if sentinel == "all":
            os.system("python orchestrator.py --once")
        elif sentinel == "finance":
            os.system("python Watchers/finance_watcher.py")
        else:
            os.system(f"python Watchers/{sentinel}_watcher.py")

    def do_login(self, platform):
        from Core.session_manager import SessionManager
        SessionManager.login(platform)

    def do_whatsapp(self, args):
        """Handle WhatsApp message management commands."""
        from pathlib import Path
        from datetime import datetime

        pending_dir = Config.VAULT_PATH / "Pending_Approval" / "WhatsApp"
        approved_dir = Config.VAULT_PATH / "Approved" / "WhatsApp"
        done_dir = Config.VAULT_PATH / "Done" / "WhatsApp"

        if args.whatsapp_action == "list":
            self._whatsapp_list(pending_dir)
        elif args.whatsapp_action == "read":
            self._whatsapp_read(args.file)
        elif args.whatsapp_action == "update":
            self._whatsapp_update(args.file, args.reply)
        elif args.whatsapp_action == "approve":
            self._whatsapp_approve(args.file, pending_dir, approved_dir)
        elif args.whatsapp_action == "stats":
            self._whatsapp_stats(pending_dir, approved_dir, done_dir)
        else:
            print("[!] Unknown WhatsApp action. Use: list, read, update, approve, or stats")

    def _whatsapp_list(self, pending_dir):
        """List pending WhatsApp messages."""
        if not pending_dir.exists():
            print("[INFO] No pending WhatsApp messages.")
            return

        pending = [f for f in pending_dir.glob("*.md") if f.name.lower() != "readme.md"]
        if not pending:
            print("[INFO] No pending WhatsApp messages.")
            return

        print("\n[PENDING] WhatsApp Messages ({}):\n".format(len(pending)))
        for msg_file in pending[:10]:  # Show max 10
            try:
                content = msg_file.read_text('utf-8')
                # Extract chat name from frontmatter
                chat_name = "Unknown"
                original_msg = ""

                lines = content.split('\n')
                for line in lines:
                    if line.startswith("chat_name:"):
                        chat_name = line.split(":", 1)[1].strip().strip('"').strip("'")
                    elif "**Original Message:**" in line:
                        original_msg = line.split("**Original Message:**", 1)[1].strip()

                modified = datetime.fromtimestamp(msg_file.stat().st_mtime).strftime('%Y-%m-%d %H:%M')
                print(f"File: {msg_file.name}")
                print(f"Chat: {chat_name}")
                print(f"Message: {original_msg[:60]}{'...' if len(original_msg) > 60 else ''}")
                print(f"Modified: {modified}")
                print(f"Path: {msg_file}")
                print("-" * 50)
            except Exception as e:
                print("[ERROR] Reading {}: {}".format(msg_file.name, e))

    def _whatsapp_read(self, file_path):
        """Read a specific WhatsApp message."""
        path = Path(file_path)
        if not path.exists():
            print("[ERROR] File not found: {}".format(file_path))
            return

        try:
            content = path.read_text('utf-8')
            lines = content.split('\n')

            # Extract metadata
            chat_name = "Unknown"
            action_id = "Unknown"
            original_msg = ""
            draft_reply = ""

            # Find metadata
            for line in lines:
                if line.startswith("chat_name:"):
                    chat_name = line.split(":", 1)[1].strip().strip('"').strip("'")
                elif line.startswith("action_id:"):
                    action_id = line.split(":", 1)[1].strip().strip('"').strip("'")
                elif "**Original Message:**" in line:
                    original_msg = line.split("**Original Message:**", 1)[1].strip()

            # Find draft reply (after last ---)
            if "---" in content:
                parts = content.split("---")
                if len(parts) >= 3:
                    draft_reply = parts[-1].strip()

            print("\n[DETAILS] WhatsApp Message:\n")
            print(f"File: {path.name}")
            print(f"Chat Name: {chat_name}")
            print(f"Action ID: {action_id}")
            print("\nOriginal Message:")
            print('"{}"'.format(original_msg))
            print("\nCurrent Draft Reply:")
            print(draft_reply if draft_reply else "[No draft content found]")

        except Exception as e:
            print("[ERROR] Reading message: {}".format(e))

    def _whatsapp_update(self, file_path, new_reply):
        """Update a WhatsApp message with new reply content."""
        path = Path(file_path)
        if not path.exists():
            print("[ERROR] File not found: {}".format(file_path))
            return

        try:
            content = path.read_text('utf-8')

            # Preserve frontmatter, replace reply
            if "---" in content:
                parts = content.split("---")
                if len(parts) >= 3:
                    # Keep frontmatter and structure
                    new_content = f"{parts[0]}---{parts[1]}---\n\n{new_reply.strip()}\n"
                    path.write_text(new_content, encoding='utf-8')
                    print("[SUCCESS] Updated {}".format(path.name))
                    return

            print("[ERROR] Could not parse file structure: {}".format(path.name))
        except Exception as e:
            print("[ERROR] Updating message: {}".format(e))

    def _whatsapp_approve(self, file_path, pending_dir, approved_dir):
        """Move a message from pending to approved."""
        source = Path(file_path)

        # If just filename provided, assume it's in pending
        if not source.is_absolute() and not source.parent.name:
            source = pending_dir / source.name

        if not source.exists():
            print("[ERROR] File not found: {}".format(file_path))
            return

        # Ensure approved directory exists
        approved_dir.mkdir(parents=True, exist_ok=True)

        # Move file
        target = approved_dir / source.name
        try:
            source.rename(target)
            print("[SUCCESS] Approved {} -> Approved/WhatsApp/".format(source.name))
            print("[INFO] Message will be sent within 60 seconds...")
        except Exception as e:
            print("[ERROR] Moving file: {}".format(e))

    def _whatsapp_stats(self, pending_dir, approved_dir, done_dir):
        """Show WhatsApp message statistics."""
        stats = {
            'pending': 0,
            'approved': 0,
            'sent_today': 0,
            'total_sent': 0
        }

        # Count pending
        if pending_dir.exists():
            stats['pending'] = len([f for f in pending_dir.glob("*.md") if f.name.lower() != "readme.md"])

        # Count approved
        if approved_dir.exists():
            stats['approved'] = len([f for f in approved_dir.glob("*.md") if f.name.lower() != "readme.md"])

        # Count sent today
        if done_dir.exists():
            today = datetime.now().strftime("%Y%m%d")
            for done_file in done_dir.glob("*.md"):
                if today in done_file.name:
                    stats['sent_today'] += 1
                stats['total_sent'] += 1

        print("\n[STATS] WhatsApp Message Statistics:\n")
        print(f"Pending: {stats['pending']}")
        print(f"Approved: {stats['approved']}")
        print(f"Sent Today: {stats['sent_today']}")
        print(f"Total Sent: {stats['total_sent']}")

        if stats['pending'] > 0:
            print("\n[TIP] Run 'python hamzai.py whatsapp list' to see pending messages")


if __name__ == "__main__":
    hamzai = HamzAI()
    hamzai.run()
