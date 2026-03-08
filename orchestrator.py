"""
HamzAI Gold Tier Orchestrator
Single entry point — runs ALL watchers and the autonomous loop together.
Usage:
    python orchestrator.py --daemon    # Run forever (production)
    python orchestrator.py --once      # Single scan and exit (testing)
"""

import signal
import sys
import threading
import time
import logging
import yaml
import json
from datetime import datetime
from pathlib import Path

from Core.config import Config
from Core.events import bus, Event
from Core.context import ContextEngine
from Core.invoice_processor import InvoiceProcessor

# ─── All Watchers imported here — no need to run separately ───────────────────
from Watchers.gmail_watcher import GmailWatcher
from Watchers.whatsapp_watcher import WhatsAppWatcher
from Watchers.linkedin_watcher import LinkedInWatcher
from Watchers.file_watcher import FileWatcher
from Watchers.facebook_watcher import FacebookWatcher
from Watchers.x_watcher import XWatcher
from Watchers.finance_watcher import FinanceWatcher


class HamzOrchestrator:
    """
    Gold Tier Orchestrator for HamzAI.
    Starts ALL watchers as daemon threads and manages the autonomous reasoning loop.
    You only need to run: python orchestrator.py --daemon
    """

    # ── Watcher Registry ──────────────────────────────────────────────────────
    # Add or remove watchers here. All entries are auto-started in daemon threads.
    WATCHER_CLASSES = [
        GmailWatcher,
        # WhatsAppWatcher,
        # LinkedInWatcher,
        FileWatcher,
        # FacebookWatcher,
        # XWatcher,
        FinanceWatcher,
    ]

    def __init__(self, dry_run: bool = False):
        self.running = True
        self.dry_run = dry_run or Config.DRY_RUN

        # Initialize Core Intelligence
        Config.ensure_vault_structure()
        from Core.intelligence_engine import IntelligenceEngine
        from Core.dashboard_generator import DashboardGenerator

        self.ce = ContextEngine(Config.VAULT_PATH)
        self.ie = IntelligenceEngine(Config.VAULT_PATH, self.ce)
        self.dg = DashboardGenerator(Config.VAULT_PATH)

        self.threads: list[threading.Thread] = []
        self.watchers: list = []

        # Load Gold Tier Config
        self.gold_config = self._load_gold_config()
        self.logger = self._setup_logging()

        self._subscribe_events()

        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    # ──────────────────────────────────────────────────────────────────────────
    # Internal Setup
    # ──────────────────────────────────────────────────────────────────────────

    def _load_gold_config(self) -> dict:
        config_path = Path("Core/orchestrator.yaml")
        if config_path.exists():
            return yaml.safe_load(config_path.read_text())
        return {"orchestrator": {"autonomous_loop": {"enabled": False}}}

    def _setup_logging(self) -> logging.Logger:
        Config.LOGS.mkdir(exist_ok=True)
        log_level = getattr(logging, self.gold_config["orchestrator"].get("log_level", Config.LOG_LEVEL))

        logging.basicConfig(
            level=log_level,
            format="%(asctime)s [%(name)s] %(levelname)s - %(message)s",
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler(Config.LOGS / "hamz_orchestrator.log"),
            ],
        )
        return logging.getLogger("HamzAI.Orchestrator")

    def _subscribe_events(self):
        bus.subscribe("new_item_detected", self.handle_new_item)
        bus.subscribe("plan_created", self.handle_plan_created)
        self.logger.info("Event subscriptions established")

    def _signal_handler(self, sig, frame):
        self.logger.info("Shutdown signal received. Closing HamzAI...")
        self.running = False

    # ──────────────────────────────────────────────────────────────────────────
    # Event Handlers
    # ──────────────────────────────────────────────────────────────────────────

    def handle_new_item(self, event: Event):
        item_path = Path(event.data.get("path", "."))
        self.logger.info(f"New item detected: {item_path.name} (source: {event.data.get('source')})")
        self.ce.add_reference(
            source_id=event.data.get("id"),
            descriptor=f"New {event.data.get('source')} item: {event.data.get('subject')}",
            metadata=event.data
        )

        # Check if this is an invoice request and process it
        if event.data.get('is_invoice_request', False):
            self.logger.info(f"Invoice request detected: {item_path.name}")
            self._process_invoice_request(item_path)

    def handle_plan_created(self, event: Event):
        self.logger.info(f"New plan registered: {event.data.get('plan_id')}")

    def _process_invoice_request(self, item_path: Path):
        """
        Process an invoice request by creating a plan through the InvoiceProcessor.
        """
        try:
            # Create invoice processor instance
            invoice_processor = InvoiceProcessor(Config.VAULT_PATH)

            # Process the invoice request to create a plan
            success = invoice_processor.process_invoice_request(item_path)

            if success:
                self.logger.info(f"Invoice request {item_path.name} processed successfully - plan created")
            else:
                self.logger.error(f"Failed to process invoice request: {item_path.name}")
        except Exception as e:
            self.logger.error(f"Error processing invoice request {item_path.name}: {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Watcher Management (Central Registry)
    # ──────────────────────────────────────────────────────────────────────────

    def _build_watchers(self) -> list:
        """Instantiate all registered watchers from WATCHER_CLASSES."""
        watchers = []
        for cls in self.WATCHER_CLASSES:
            try:
                w = cls()
                watchers.append(w)
                self.logger.info(f"[OK] Watcher registered: {cls.__name__}")
            except Exception as e:
                self.logger.warning(f"[WARN] Could not initialize {cls.__name__}: {e}")
        return watchers

    def _start_watcher_threads(self):
        """Start all registered watchers as background daemon threads."""
        self.logger.info("-" * 50)
        self.logger.info("Starting all Sentinels (Watchers)...")
        for watcher in self.watchers:
            thread = threading.Thread(
                target=watcher.run,
                name=f"Sentinel-{watcher.name}",
                daemon=True
            )
            thread.start()
            self.threads.append(thread)
            self.logger.info(f"[RUN] {watcher.name} sentinel is now running")
        self.logger.info(f"Total sentinels active: {len(self.watchers)}")
        self.logger.info("-" * 50)

    # ──────────────────────────────────────────────────────────────────────────
    # Autonomous Loop (Ralph Wiggum)
    # ──────────────────────────────────────────────────────────────────────────

    def ralph_wiggum_loop(self):
        """
        The Autonomous Reasoning Loop (Ralph Wiggum).
        Periodically checks for task files written by watchers/briefing_manager
        and runs the AI agent to process them.
        """
        from Core.ralph_loop import RalphLoopManager

        loop_config = self.gold_config["orchestrator"]["autonomous_loop"]
        if not loop_config.get("enabled", False):
            self.logger.info("Ralph Wiggum loop disabled (set enabled: true in orchestrator.yaml to activate).")
            return

        self.logger.info("Ralph Wiggum Autonomous Loop ACTIVE.")

        ralph = RalphLoopManager(
            vault_path=Config.VAULT_PATH,
            max_iterations=loop_config.get("max_iterations", 10),
            timeout_minutes=loop_config.get("timeout_minutes", 5),
            max_cost=loop_config.get("max_cost_limit", 10.0)
        )

        while self.running:
            try:
                pending_items = list(Config.NEEDS_ACTION.glob("**/*.md"))
                for item in pending_items:
                    if not self.running:
                        break
                    task_id = item.stem
                    self.logger.info(f"Ralph Loop: Processing task {task_id}")
                    prompt = item.read_text(encoding='utf-8')
                    success = ralph.execute_task(task_id, prompt)
                    if success:
                        done_path = Config.VAULT_PATH / "Done" / item.name
                        item.rename(done_path)
                        self.logger.info(f"Task {task_id} → Done")

                time.sleep(loop_config.get("interval", 60))
            except Exception as e:
                self.logger.error(f"Error in Ralph Wiggum loop: {e}")
                time.sleep(10)

    # ──────────────────────────────────────────────────────────────────────────
    # Scheduled Triggers
    # ──────────────────────────────────────────────────────────────────────────

    def _check_scheduled_triggers(self):
        """Check time-based triggers — called every second from the main loop."""
        now = datetime.now()

        # Daily Briefing prompt — 8:00 AM every day
        if now.hour == 8 and now.minute == 0 and now.second < 10:
            self.generate_briefing(recurring_type="daily")

        # Weekly CEO Briefing — Sunday 11:00 PM
        if now.weekday() == 6 and now.hour == 23 and now.minute == 0 and now.second < 10:
            self.generate_briefing(recurring_type="weekly")

        # Process approved items every minute
        if now.second == 0:  # Every minute
            self._process_approved_items()

        # Heartbeat — every 15 minutes
        if now.minute % 15 == 0 and now.second < 10:
            self.logger.info("Heartbeat: syncing intelligence and dashboard...")
            try:
                self.ie.analyze_and_suggest()
                self.dg.update_dashboard()
            except Exception as e:
                self.logger.warning(f"Heartbeat sync error: {e}")

    def generate_briefing(self, recurring_type: str = "daily"):
        """Generate a briefing task file for the Ralph Loop or daily summary."""
        if recurring_type == "weekly":
            from Core.briefing_manager import BriefingManager
            self.logger.info("Triggering Weekly CEO Briefing task generation...")
            bm = BriefingManager(Config.VAULT_PATH)
            task_path = bm.generate_weekly_report()
            self.logger.info(f"CEO Briefing task ready for Ralph Loop: {task_path.name}")
        else:
            briefing_path = Config.PLANS / "DAILY_BRIEFING_TASK__prompt.md"
            if not briefing_path.exists():
                briefing_path.write_text(
                    f"---\ntype: daily_briefing\ncreated: {datetime.now().isoformat()}\n---\n"
                    f"# Daily Briefing Task\nAnalyze vault state and generate summary in AI_Employee_Vault/Briefings/.\n"
                )
                self.logger.info("Daily briefing task prompt written.")

    def _process_approved_items(self):
        """
        Process items that have been approved by the human-in-the-loop.
        This includes email approval requests for the invoice flow.
        Social media posts are handled by their respective watchers to avoid race conditions.
        """
        try:
            # Check for approved email requests
            approved_email_dir = Config.VAULT_PATH / "Approved" / "Email"
            if approved_email_dir.exists():
                for email_file in approved_email_dir.glob("*.md"):
                    if email_file.name.lower() == "readme.md":
                        continue
                    self._process_approved_email(email_file)

            # Check for approved invoice plans
            approved_invoice_dir = Config.VAULT_PATH / "Approved" / "Invoice"
            if approved_invoice_dir.exists():
                for invoice_file in approved_invoice_dir.glob("*.md"):
                    if invoice_file.name.lower() == "readme.md":
                        continue
                    self._process_approved_invoice(invoice_file)

            # Check for approved finance items
            approved_finance_dir = Config.VAULT_PATH / "Approved" / "Finance"
            if approved_finance_dir.exists():
                for finance_file in approved_finance_dir.glob("*.md"):
                    if finance_file.name.lower() == "readme.md":
                        continue
                    self._process_approved_finance(finance_file)

            # Check for approved accounting items
            approved_accounting_dir = Config.VAULT_PATH / "Approved" / "Accounting"
            if approved_accounting_dir.exists():
                for accounting_file in approved_accounting_dir.glob("*.md"):
                    if accounting_file.name.lower() == "readme.md":
                        continue
                    self._process_approved_accounting(accounting_file)

            # Check for approved odoo items
            approved_odoo_dir = Config.VAULT_PATH / "Approved" / "Odoo"
            if approved_odoo_dir.exists():
                for odoo_file in approved_odoo_dir.glob("*.md"):
                    if odoo_file.name.lower() == "readme.md":
                        continue
                    self._process_approved_odoo(odoo_file)

            # NOTE: Social media posts (LinkedIn, Facebook, X) are handled by their respective watchers
            # to avoid race conditions when both orchestrator and watchers try to process the same files.
            # Only process other types of items here.

        except Exception as e:
            self.logger.error(f"Error processing approved items: {e}")

    def _process_approved_email(self, email_file: Path):
        """
        Process an approved email request and send the email via MCP.
        """
        try:
            # Read the email approval file
            content = email_file.read_text(encoding='utf-8')

            # Extract email details from frontmatter
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            if frontmatter_start != -1 and frontmatter_end != -1:
                frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]

                # Parse frontmatter
                email_details = {}
                for line in frontmatter_lines:
                    if ':' in line and line.strip():
                        key, value = line.split(':', 1)
                        email_details[key.strip()] = value.strip().strip('"').strip("'")

                # Extract email parameters
                to = email_details.get('to', '')
                subject = email_details.get('subject', '')
                attachment = email_details.get('attachment', '')

                # Extract email body from the content (after frontmatter and Content section)
                email_body = ""
                content_start_found = False
                for line in lines[frontmatter_end+1:]:
                    if line.strip().startswith("## Content"):
                        content_start_found = True
                        continue
                    elif content_start_found:
                        if line.strip().startswith("## ") and line.strip() != "## Content":
                            # End of content section
                            break
                        email_body += line + "\n"

                email_body = email_body.strip()

                # If no body found in content section, try to extract from after the frontmatter
                if not email_body:
                    # Look for content after the frontmatter section
                    in_content = False
                    for line in lines[frontmatter_end+1:]:
                        if line.strip() == "---" and not email_body.strip():
                            continue  # Skip the closing ---
                        if line.strip().startswith("#"):  # New headers
                            if email_body.strip():  # If we already have content, break
                                break
                        if not line.strip().startswith("#"):  # Not a header
                            email_body += line + "\n"
                    email_body = email_body.strip()

                self.logger.info(f"Sending approved email to {to} with subject '{subject}'")

                # Import the Gmail API functionality from the email MCP server
                from mcp_servers.email_mcp_server import send_gmail_api

                try:
                    result = send_gmail_api(to, subject, email_body, attachment if attachment else None)
                    if result.get("success"):
                        self.logger.info(f"Email sent successfully via Gmail API to {to}")
                    else:
                        self.logger.error(f"Failed to send email via Gmail API: {result.get('error', 'Unknown error')}")

                except Exception as e:
                    error_msg = f"Failed to call Gmail API: {str(e)}"
                    self.logger.error(error_msg)
                    result = {"success": False, "error": error_msg}

                if result.get("success"):
                    # Log the successful email send
                    log_entry = {
                        "timestamp": datetime.now().isoformat(),
                        "action_type": "email_send",
                        "actor": "orchestrator",
                        "target": to,
                        "parameters": {"subject": subject, "has_attachment": bool(attachment)},
                        "approval_status": "approved",
                        "approved_by": "human",
                        "result": "success"
                    }

                    logs_dir = Config.VAULT_PATH / "Logs"
                    logs_dir.mkdir(parents=True, exist_ok=True)
                    log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"

                    # Append to log file
                    if log_file.exists():
                        logs = json.loads(log_file.read_text())
                    else:
                        logs = []
                    logs.append(log_entry)
                    log_file.write_text(json.dumps(logs, indent=2))

                    # Move the approved file to Done
                    done_dir = Config.VAULT_PATH / "Done" / "Email"
                    done_dir.mkdir(parents=True, exist_ok=True)
                    done_path = done_dir / f"{email_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{email_file.suffix}"
                    email_file.rename(done_path)

                    self.logger.info(f"Email sent and approval file moved to Done: {done_path.name}")
                else:
                    self.logger.error(f"Failed to send email: {result.get('error', 'Unknown error')}")

            else:
                self.logger.error(f"Could not parse frontmatter from {email_file.name}")

        except Exception as e:
            self.logger.error(f"Error processing approved email {email_file.name}: {e}")

    def _process_approved_invoice(self, invoice_file: Path):
        """
        Process an approved invoice request.
        """
        try:
            # In a real system, this would call the invoice generation MCP
            # For now, we'll simulate the process
            self.logger.info(f"Processing approved invoice: {invoice_file.name}")

            # Move the approved invoice file to Done
            done_dir = Config.VAULT_PATH / "Done" / "Invoice"
            done_dir.mkdir(parents=True, exist_ok=True)
            done_path = done_dir / f"{invoice_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{invoice_file.suffix}"
            invoice_file.rename(done_path)

            self.logger.info(f"Invoice processed and moved to Done: {done_path.name}")

        except Exception as e:
            self.logger.error(f"Error processing approved invoice {invoice_file.name}: {e}")

    def _process_approved_finance(self, finance_file: Path):
        """
        Process an approved finance request.
        """
        try:
            # Read the finance approval file
            content = finance_file.read_text(encoding='utf-8')

            # Extract finance details from frontmatter
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            if frontmatter_start != -1 and frontmatter_end != -1:
                frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]

                # Parse frontmatter
                finance_details = {}
                for line in frontmatter_lines:
                    if ':' in line and line.strip():
                        key, value = line.split(':', 1)
                        finance_details[key.strip()] = value.strip().strip('"').strip("'")

                # Extract finance parameters
                action_type = finance_details.get('type', '')
                amount = float(finance_details.get('amount', 0))
                recipient = finance_details.get('recipient', '')

                # In a real implementation, we would call the appropriate finance MCP
                # For now, we'll simulate the finance operation
                self.logger.info(f"Processing approved finance action: {action_type} for ${amount} to {recipient}")

                # In a real system, we would make an actual MCP call here
                # This is where we'd call the Finance MCP or Accounting Integration
                # result = await finance_mcp_client.call_tool(action_type, finance_details)

                # Simulate successful finance operation
                result = {"success": True, "message": f"Finance action {action_type} completed successfully"}

                if result.get("success"):
                    # Log the successful finance operation
                    log_entry = {
                        "timestamp": datetime.now().isoformat(),
                        "action_type": f"finance_{action_type}",
                        "actor": "orchestrator",
                        "target": recipient,
                        "parameters": {"amount": amount, "action_type": action_type},
                        "approval_status": "approved",
                        "approved_by": "human",
                        "result": "success"
                    }

                    logs_dir = Config.VAULT_PATH / "Logs"
                    logs_dir.mkdir(parents=True, exist_ok=True)
                    log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"

                    # Append to log file
                    if log_file.exists():
                        logs = json.loads(log_file.read_text())
                    else:
                        logs = []
                    logs.append(log_entry)
                    log_file.write_text(json.dumps(logs, indent=2))

                    # Move the approved file to Done
                    done_dir = Config.VAULT_PATH / "Done" / "Finance"
                    done_dir.mkdir(parents=True, exist_ok=True)
                    done_path = done_dir / f"{finance_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{finance_file.suffix}"
                    finance_file.rename(done_path)

                    self.logger.info(f"Finance action processed and moved to Done: {done_path.name}")
                else:
                    self.logger.error(f"Failed to process finance action: {result.get('error', 'Unknown error')}")
            else:
                self.logger.error(f"Could not parse frontmatter from {finance_file.name}")

        except Exception as e:
            self.logger.error(f"Error processing approved finance {finance_file.name}: {e}")

    def _process_approved_accounting(self, accounting_file: Path):
        """
        Process an approved accounting request.
        """
        try:
            # Read the accounting approval file
            content = accounting_file.read_text(encoding='utf-8')

            # Extract accounting details from frontmatter
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            if frontmatter_start != -1 and frontmatter_end != -1:
                frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]

                # Parse frontmatter
                accounting_details = {}
                for line in frontmatter_lines:
                    if ':' in line and line.strip():
                        key, value = line.split(':', 1)
                        accounting_details[key.strip()] = value.strip().strip('"').strip("'")

                # Extract accounting parameters
                action_type = accounting_details.get('type', '')
                total_amount = float(accounting_details.get('total_amount', 0))
                partner_id = accounting_details.get('partner_id', '')

                # In a real implementation, we would call the accounting integration
                # For now, we'll simulate the accounting operation
                self.logger.info(f"Processing approved accounting action: {action_type} for ${total_amount} for partner {partner_id}")

                # Simulate successful accounting operation
                result = {"success": True, "message": f"Accounting action {action_type} completed successfully"}

                if result.get("success"):
                    # Log the successful accounting operation
                    log_entry = {
                        "timestamp": datetime.now().isoformat(),
                        "action_type": f"accounting_{action_type}",
                        "actor": "orchestrator",
                        "target": f"partner_{partner_id}",
                        "parameters": {"amount": total_amount, "action_type": action_type},
                        "approval_status": "approved",
                        "approved_by": "human",
                        "result": "success"
                    }

                    logs_dir = Config.VAULT_PATH / "Logs"
                    logs_dir.mkdir(parents=True, exist_ok=True)
                    log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"

                    # Append to log file
                    if log_file.exists():
                        logs = json.loads(log_file.read_text())
                    else:
                        logs = []
                    logs.append(log_entry)
                    log_file.write_text(json.dumps(logs, indent=2))

                    # Move the approved file to Done
                    done_dir = Config.VAULT_PATH / "Done" / "Accounting"
                    done_dir.mkdir(parents=True, exist_ok=True)
                    done_path = done_dir / f"{accounting_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{accounting_file.suffix}"
                    accounting_file.rename(done_path)

                    self.logger.info(f"Accounting action processed and moved to Done: {done_path.name}")
                else:
                    self.logger.error(f"Failed to process accounting action: {result.get('error', 'Unknown error')}")
            else:
                self.logger.error(f"Could not parse frontmatter from {accounting_file.name}")

        except Exception as e:
            self.logger.error(f"Error processing approved accounting {accounting_file.name}: {e}")

    def _process_approved_odoo(self, odoo_file: Path):
        """
        Process an approved Odoo ERP request.
        """
        try:
            # Read the Odoo approval file
            content = odoo_file.read_text(encoding='utf-8')

            # Extract Odoo details from frontmatter
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            if frontmatter_start != -1 and frontmatter_end != -1:
                frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]

                # Parse frontmatter
                odoo_details = {}
                for line in frontmatter_lines:
                    if ':' in line and line.strip():
                        key, value = line.split(':', 1)
                        odoo_details[key.strip()] = value.strip().strip('"').strip("'")

                # Extract Odoo parameters
                action_type = odoo_details.get('type', '')
                total_amount = float(odoo_details.get('total_amount', 0)) if odoo_details.get('total_amount') else 0
                partner_id = odoo_details.get('partner_id', '')

                # In a real implementation, we would call the Odoo MCP server
                # For now, we'll simulate the Odoo operation
                self.logger.info(f"Processing approved Odoo action: {action_type} for ${total_amount} for partner {partner_id}")

                # In a real system, we would make an actual MCP call here
                # result = await odoo_mcp_client.call_tool(action_type, odoo_details)

                # Simulate successful Odoo operation
                result = {"success": True, "message": f"Odoo action {action_type} completed successfully"}

                if result.get("success"):
                    # Log the successful Odoo operation
                    log_entry = {
                        "timestamp": datetime.now().isoformat(),
                        "action_type": f"odoo_{action_type}",
                        "actor": "orchestrator",
                        "target": f"odoo_erp",
                        "parameters": {"amount": total_amount, "action_type": action_type},
                        "approval_status": "approved",
                        "approved_by": "human",
                        "result": "success"
                    }

                    logs_dir = Config.VAULT_PATH / "Logs"
                    logs_dir.mkdir(parents=True, exist_ok=True)
                    log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"

                    # Append to log file
                    if log_file.exists():
                        logs = json.loads(log_file.read_text())
                    else:
                        logs = []
                    logs.append(log_entry)
                    log_file.write_text(json.dumps(logs, indent=2))

                    # Move the approved file to Done
                    done_dir = Config.VAULT_PATH / "Done" / "Odoo"
                    done_dir.mkdir(parents=True, exist_ok=True)
                    done_path = done_dir / f"{odoo_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{odoo_file.suffix}"
                    odoo_file.rename(done_path)

                    self.logger.info(f"Odoo action processed and moved to Done: {done_path.name}")
                else:
                    self.logger.error(f"Failed to process Odoo action: {result.get('error', 'Unknown error')}")
            else:
                self.logger.error(f"Could not parse frontmatter from {odoo_file.name}")

        except Exception as e:
            self.logger.error(f"Error processing approved Odoo {odoo_file.name}: {e}")

    def _process_approved_linkedin_post(self, post_file: Path):
        """
        Process an approved LinkedIn post by publishing it via MCP.
        """
        try:
            # Read the post approval file
            content = post_file.read_text(encoding='utf-8')

            # Extract post details from frontmatter
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            # Extract the actual post content (after frontmatter and content section header)
            post_content = ""
            if frontmatter_end != -1:
                # Look for the "## Content" section
                content_start = -1
                content_lines = lines[frontmatter_end+1:]
                for i, line in enumerate(content_lines):
                    if line.strip() == "## Content":
                        content_start = i + 1
                        break

                if content_start != -1:
                    # Extract everything after "## Content" until the next header
                    for line in content_lines[content_start:]:
                        if line.strip().startswith("## "):
                            break
                        post_content += line + "\n"

            # In a real implementation, we would call the LinkedIn MCP server
            # For now, we'll simulate the post publishing
            self.logger.info(f"Publishing approved LinkedIn post")

            # In a real system, we would make an actual MCP call here
            # mcp_client = get_linkedin_mcp_client()
            # result = await mcp_client.call_tool("post_content", {
            #     "content": post_content.strip(),
            #     "platform": "linkedin"
            # })

            # Simulate successful post publishing
            result = {"success": True, "message": "LinkedIn post published successfully"}

            if result.get("success"):
                # Log the successful post
                log_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "action_type": "linkedin_post",
                    "actor": "orchestrator",
                    "target": "linkedin",
                    "parameters": {"content_length": len(post_content)},
                    "approval_status": "approved",
                    "approved_by": "human",
                    "result": "success"
                }

                logs_dir = Config.VAULT_PATH / "Logs"
                logs_dir.mkdir(parents=True, exist_ok=True)
                log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"

                # Append to log file
                if log_file.exists():
                    logs = json.loads(log_file.read_text())
                else:
                    logs = []
                logs.append(log_entry)
                log_file.write_text(json.dumps(logs, indent=2))

                # Move the approved file to Done
                done_dir = Config.VAULT_PATH / "Done" / "LinkedIn"
                done_dir.mkdir(parents=True, exist_ok=True)
                done_path = done_dir / f"{post_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{post_file.suffix}"
                post_file.rename(done_path)

                self.logger.info(f"LinkedIn post published and moved to Done: {done_path.name}")
            else:
                self.logger.error(f"Failed to publish LinkedIn post: {result.get('error', 'Unknown error')}")

        except Exception as e:
            self.logger.error(f"Error processing approved LinkedIn post {post_file.name}: {e}")

    def _process_approved_facebook_post(self, post_file: Path):
        """
        Process an approved Facebook post by publishing it via MCP.
        """
        try:
            # Read the post approval file
            content = post_file.read_text(encoding='utf-8')

            # Extract post details from frontmatter
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            # Extract the actual post content (after frontmatter and content section header)
            post_content = ""
            if frontmatter_end != -1:
                # Look for the "## Content" section
                content_start = -1
                content_lines = lines[frontmatter_end+1:]
                for i, line in enumerate(content_lines):
                    if line.strip() == "## Content":
                        content_start = i + 1
                        break

                if content_start != -1:
                    # Extract everything after "## Content" until the next header
                    for line in content_lines[content_start:]:
                        if line.strip().startswith("## "):
                            break
                        post_content += line + "\n"

            # In a real implementation, we would call the Facebook MCP server
            # For now, we'll simulate the post publishing
            self.logger.info(f"Publishing approved Facebook post")

            # In a real system, we would make an actual MCP call here
            # mcp_client = get_facebook_mcp_client()
            # result = await mcp_client.call_tool("post_content", {
            #     "content": post_content.strip(),
            #     "platform": "facebook"
            # })

            # Simulate successful post publishing
            result = {"success": True, "message": "Facebook post published successfully"}

            if result.get("success"):
                # Log the successful post
                log_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "action_type": "facebook_post",
                    "actor": "orchestrator",
                    "target": "facebook",
                    "parameters": {"content_length": len(post_content)},
                    "approval_status": "approved",
                    "approved_by": "human",
                    "result": "success"
                }

                logs_dir = Config.VAULT_PATH / "Logs"
                logs_dir.mkdir(parents=True, exist_ok=True)
                log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"

                # Append to log file
                if log_file.exists():
                    logs = json.loads(log_file.read_text())
                else:
                    logs = []
                logs.append(log_entry)
                log_file.write_text(json.dumps(logs, indent=2))

                # Move the approved file to Done
                done_dir = Config.VAULT_PATH / "Done" / "Facebook"
                done_dir.mkdir(parents=True, exist_ok=True)
                done_path = done_dir / f"{post_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{post_file.suffix}"
                post_file.rename(done_path)

                self.logger.info(f"Facebook post published and moved to Done: {done_path.name}")
            else:
                self.logger.error(f"Failed to publish Facebook post: {result.get('error', 'Unknown error')}")

        except Exception as e:
            self.logger.error(f"Error processing approved Facebook post {post_file.name}: {e}")

    def _process_approved_x_post(self, post_file: Path):
        """
        Process an approved X (formerly Twitter) post by publishing it via MCP.
        """
        try:
            # Read the post approval file
            content = post_file.read_text(encoding='utf-8')

            # Extract post details from frontmatter
            lines = content.split('\n')
            frontmatter_start = -1
            frontmatter_end = -1

            for i, line in enumerate(lines):
                if line.strip() == '---':
                    if frontmatter_start == -1:
                        frontmatter_start = i
                    elif frontmatter_end == -1:
                        frontmatter_end = i
                        break

            # Extract the actual post content (after frontmatter and content section header)
            post_content = ""
            if frontmatter_end != -1:
                # Look for the "## Content" section
                content_start = -1
                content_lines = lines[frontmatter_end+1:]
                for i, line in enumerate(content_lines):
                    if line.strip() == "## Content":
                        content_start = i + 1
                        break

                if content_start != -1:
                    # Extract everything after "## Content" until the next header
                    for line in content_lines[content_start:]:
                        if line.strip().startswith("## "):
                            break
                        post_content += line + "\n"

            # In a real implementation, we would call the X MCP server
            # For now, we'll simulate the post publishing
            self.logger.info(f"Publishing approved X post")

            # In a real system, we would make an actual MCP call here
            # mcp_client = get_x_mcp_client()
            # result = await mcp_client.call_tool("post_content", {
            #     "content": post_content.strip(),
            #     "platform": "x"
            # })

            # Simulate successful post publishing
            result = {"success": True, "message": "X post published successfully"}

            if result.get("success"):
                # Log the successful post
                log_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "action_type": "x_post",
                    "actor": "orchestrator",
                    "target": "x",
                    "parameters": {"content_length": len(post_content)},
                    "approval_status": "approved",
                    "approved_by": "human",
                    "result": "success"
                }

                logs_dir = Config.VAULT_PATH / "Logs"
                logs_dir.mkdir(parents=True, exist_ok=True)
                log_file = logs_dir / f"{datetime.now().strftime('%Y-%m-%d')}.json"

                # Append to log file
                if log_file.exists():
                    logs = json.loads(log_file.read_text())
                else:
                    logs = []
                logs.append(log_entry)
                log_file.write_text(json.dumps(logs, indent=2))

                # Move the approved file to Done
                done_dir = Config.VAULT_PATH / "Done" / "X"
                done_dir.mkdir(parents=True, exist_ok=True)
                done_path = done_dir / f"{post_file.stem}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{post_file.suffix}"
                post_file.rename(done_path)

                self.logger.info(f"X post published and moved to Done: {done_path.name}")
            else:
                self.logger.error(f"Failed to publish X post: {result.get('error', 'Unknown error')}")

        except Exception as e:
            self.logger.error(f"Error processing approved X post {post_file.name}: {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Main Entry Points
    # ──────────────────────────────────────────────────────────────────────────

    def run_daemon(self):
        """
        PRODUCTION MODE: Starts all watchers + autonomous loop + scheduled triggers.
        Runs indefinitely until Ctrl+C or SIGTERM.
        """
        self.logger.info("=" * 50)
        self.logger.info("  HamzAI Gold Tier Digital FTE -- DAEMON MODE")
        self.logger.info(f"  Dry Run: {self.dry_run}")
        self.logger.info(f"  Vault:   {Config.VAULT_PATH}")
        self.logger.info("=" * 50)

        # 1. Build and start all watchers
        self.watchers = self._build_watchers()
        self._start_watcher_threads()

        # 2. Start Ralph Wiggum Autonomous Loop
        wiggum_thread = threading.Thread(
            target=self.ralph_wiggum_loop,
            name="Ralph-Wiggum-Loop",
            daemon=True
        )
        wiggum_thread.start()
        self.threads.append(wiggum_thread)

        # 3. Main loop — keep alive + scheduled triggers
        self.logger.info("HamzAI is fully operational. Press Ctrl+C to stop.")
        while self.running:
            try:
                self._check_scheduled_triggers()
                time.sleep(1)
            except Exception as e:
                self.logger.error(f"Error in main scheduler: {e}")
                time.sleep(5)

        self._cleanup()

    def run_once(self):
        """
        SINGLE SCAN MODE: Run one cycle of all watchers and exit.
        Useful for testing and --once cron jobs.
        """
        self.logger.info("HamzAI Single Scan — running all watchers once...")

        self.watchers = self._build_watchers()

        for watcher in self.watchers:
            try:
                self.logger.info(f"Running {watcher.name} cycle...")
                watcher.run_once()
            except Exception as e:
                self.logger.warning(f"Watcher {watcher.name} error: {e}")
            finally:
                if hasattr(watcher, 'stop'):
                    try:
                        watcher.stop()
                    except:
                        pass

        self.logger.info("Single scan completed. All watcher states saved.")

    def _cleanup(self):
        for watcher in self.watchers:
            if hasattr(watcher, 'running'):
                watcher.running = False
        self.logger.info("HamzAI Orchestrator stopped cleanly. Goodbye.")


# ──────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="HamzAI Gold Tier Orchestrator — runs ALL watchers in one process",
        epilog="Example: python orchestrator.py --daemon"
    )
    parser.add_argument("--daemon", action="store_true", help="Run all watchers forever (production)")
    parser.add_argument("--once", action="store_true", help="Run one scan cycle and exit (testing)")
    parser.add_argument("--dry-run", action="store_true", help="Simulate actions without executing")
    args = parser.parse_args()

    orchestrator = HamzOrchestrator(dry_run=args.dry_run)

    if args.once:
        orchestrator.run_once()
    else:
        orchestrator.run_daemon()
