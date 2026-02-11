"""
Atlas Digital FTE Orchestrator - Bronze Tier
Main controller that coordinates all components
"""

import json
import os
import sys
import time
import signal
import logging
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import importlib.util

# Import task planner module
spec = importlib.util.spec_from_file_location("task_planner", "./task_planner.py")
task_planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task_planner)


class AtlasOrchestrator:
    def __init__(self, config_path: Optional[str] = None, dry_run: bool = False):
        """Initialize the Atlas Orchestrator."""
        self.running = True
        self.dry_run = dry_run
        self.config_path = Path(config_path) if config_path else Path("./config.json")
        self.config = self._load_config()
        self.vault_path = Path(self.config["vault_path"])
        self.check_interval = self.config["check_interval"]
        self.bronze_tier_config = self.config.get("bronze_tier", {})
        
        # Setup logging
        self._setup_logging()
        
        # Verify vault structure
        self._verify_vault_structure()
        
        # Setup signal handlers for graceful shutdown
        self._setup_signal_handlers()
        
        self.logger.info(f"Atlas Orchestrator initialized successfully (Dry Run: {dry_run})")
    
    def _load_config(self) -> Dict:
        """Load configuration from config.json, create default if missing."""
        if not self.config_path.exists():
            self.logger.info(f"Config file {self.config_path} not found, creating default")
            default_config = {
                "vault_path": "./AI_Employee_Vault",
                "check_interval": 60,
                "dev_mode": True,
                "log_level": "INFO",
                "bronze_tier": {
                    "max_items_per_cycle": 5,
                    "auto_execute": False,
                    "require_approval": True
                }
            }
            
            # Write default config
            with open(self.config_path, 'w') as f:
                json.dump(default_config, f, indent=2)
            
            return default_config
        
        # Load existing config
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def _setup_logging(self):
        """Setup logging configuration."""
        log_level = getattr(logging, self.config.get("log_level", "INFO"))
        
        # Create logs directory if it doesn't exist
        logs_dir = self.vault_path / "Logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger("AtlasOrchestrator")
        self.logger.setLevel(log_level)
        
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Create file handler
        log_filename = f"orchestrator_{datetime.now().strftime('%Y-%m-%d')}.log"
        file_handler = logging.FileHandler(logs_dir / log_filename)
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        
        # Create console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)
        console_handler.setFormatter(formatter)
        
        # Add handlers to logger
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def _verify_vault_structure(self):
        """Verify that the vault structure exists."""
        required_dirs = [
            self.vault_path / "Inbox",
            self.vault_path / "Needs_Action",
            self.vault_path / "Plans",
            self.vault_path / "Done",
            self.vault_path / "Logs",
            self.vault_path / "Rejected"
        ]
        
        missing_dirs = []
        for dir_path in required_dirs:
            if not dir_path.exists():
                missing_dirs.append(str(dir_path))
                dir_path.mkdir(parents=True, exist_ok=True)
        
        if missing_dirs:
            self.logger.warning(f"Created missing directories: {missing_dirs}")
        else:
            self.logger.info("Vault structure verified")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        self.logger.info(f"Received signal {signum}, initiating graceful shutdown...")
        self.running = False
    
    def _scan_needs_action(self) -> List[Path]:
        """Scan /Needs_Action/ for new items."""
        needs_action_dir = self.vault_path / "Needs_Action"
        action_items = []
        
        for item in needs_action_dir.glob("*.md"):
            if item.is_file():
                action_items.append(item)
        
        self.logger.info(f"Found {len(action_items)} items in Needs_Action")
        return action_items
    
    def _scan_ready_plans(self) -> List[Path]:
        """Scan /Plans/ for plans marked 'ready_to_execute'."""
        plans_dir = self.vault_path / "Plans"
        ready_plans = []
        
        for plan in plans_dir.glob("PLAN_*.md"):
            if plan.is_file():
                # Read the plan to check if it's marked as ready_to_execute
                with open(plan, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                # Check if status is ready_to_execute in YAML frontmatter
                if "status: ready_to_execute" in content:
                    ready_plans.append(plan)
        
        self.logger.info(f"Found {len(ready_plans)} plans ready for execution")
        return ready_plans
    
    def _process_action_item(self, item_path: Path):
        """Process a single action item."""
        try:
            self.logger.info(f"Processing action item: {item_path.name}")
            
            # Analyze the file
            analysis = task_planner.analyze_file(item_path)
            self.logger.info(f"Analysis completed for {item_path.name}, confidence: {analysis['confidence_score']}")
            
            # Create a plan
            plan_path = task_planner.create_plan(item_path, analysis)
            self.logger.info(f"Plan created: {plan_path.name}")
            
            # Update the original action item to reflect that a plan was created
            self._update_action_item_status(item_path, "plan_created")
            
            # Log the action
            task_planner.log_action(
                action_type="process_action_item",
                target=str(item_path),
                result="success",
                details={
                    "plan_created": str(plan_path),
                    "file_category": analysis['category'],
                    "confidence": analysis['confidence_score']
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error processing action item {item_path}: {str(e)}")
            task_planner.log_action(
                action_type="process_action_item_error",
                target=str(item_path),
                result="failure",
                details={"error": str(e)}
            )
    
    def _execute_plan(self, plan_path: Path):
        """Execute a ready plan (in Bronze tier, just simulate)."""
        try:
            self.logger.info(f"Executing plan: {plan_path.name}")
            
            # Read the plan to get related item
            with open(plan_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract related item from YAML frontmatter
            related_item = None
            yaml_match = content.find("---")
            if yaml_match != -1:
                yaml_end = content.find("---", yaml_match + 3)
                if yaml_end != -1:
                    yaml_content = content[yaml_match + 4:yaml_end]
                    for line in yaml_content.split('\n'):
                        if line.startswith('related_item:'):
                            related_item = line.split(':', 1)[1].strip().strip('"\'')
                            break
            
            # In Bronze tier, just log that we would execute
            self.logger.info(f"BRONZE TIER: Would execute plan {plan_path.name}")
            self.logger.info(f"BRONZE TIER: Related item would be processed: {related_item}")
            
            # Only move files if not in dry-run mode
            if not self.dry_run:
                # Move related action item to Done
                if related_item:
                    related_item_path = Path(related_item)
                    if related_item_path.exists():
                        done_dir = self.vault_path / "Done"
                        new_path = done_dir / related_item_path.name
                        related_item_path.rename(new_path)
                        self.logger.info(f"Moved related item to Done: {new_path.name}")
                
                # Move plan to Done
                done_dir = self.vault_path / "Done"
                new_plan_path = done_dir / plan_path.name
                plan_path.rename(new_plan_path)
                self.logger.info(f"Moved plan to Done: {new_plan_path.name}")
            else:
                self.logger.info(f"DRY RUN: Would move related item to Done: {related_item}")
                self.logger.info(f"DRY RUN: Would move plan to Done: {plan_path.name}")
            
            # Log the execution
            task_planner.log_action(
                action_type="execute_plan",
                target=str(plan_path),
                result="simulated_success",  # In Bronze tier, it's simulated
                details={
                    "related_item": related_item,
                    "execution_mode": "bronze_tier_simulation",
                    "dry_run": self.dry_run
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error executing plan {plan_path}: {str(e)}")
            task_planner.log_action(
                action_type="execute_plan_error",
                target=str(plan_path),
                result="failure",
                details={"error": str(e), "dry_run": self.dry_run}
            )
    
    def _update_action_item_status(self, item_path: Path, status: str):
        """Update the status of an action item."""
        with open(item_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Find and update the status in YAML frontmatter
        lines = content.split('\n')
        updated_lines = []
        in_yaml = False
        
        for line in lines:
            if line.strip() == '---':
                in_yaml = not in_yaml
                updated_lines.append(line)
            elif in_yaml and line.startswith('status:'):
                updated_lines.append(f'status: {status}')
            else:
                updated_lines.append(line)
        
        # Write back the updated content
        with open(item_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(updated_lines))
    
    def run_once(self):
        """Run a single orchestration cycle."""
        self.logger.info("Running single orchestration cycle")
        print("🤖 Atlas Digital FTE - Single Execution Mode")
        
        cycle_start_time = time.time()
        self.logger.info("Starting single orchestration cycle")
        
        # a. Scan /Needs_Action/ for new items
        action_items = self._scan_needs_action()
        
        # b. Process each pending item (up to max_items_per_cycle)
        max_items = self.bronze_tier_config.get("max_items_per_cycle", 5)
        items_to_process = action_items[:max_items]
        
        for item in items_to_process:
            self._process_action_item(item)
        
        # c. Scan /Plans/ for plans marked "ready_to_execute"
        ready_plans = self._scan_ready_plans()
        
        for plan in ready_plans:
            self._execute_plan(plan)
        
        # d. Update dashboard
        task_planner.update_dashboard()
        
        elapsed = time.time() - cycle_start_time
        self.logger.info(f"Single cycle completed in {elapsed:.2f}s")
        print(f"✅ Single execution completed in {elapsed:.2f} seconds")
    
    def run_daemon(self):
        """Run the main orchestration loop continuously."""
        self.logger.info("Starting Atlas Digital FTE v1.0 - Bronze Tier (Daemon Mode)")
        print("=" * 60)
        print("🤖 Atlas Digital FTE v1.0 - Bronze Tier")
        print("   Daemon Mode - Coordinating all components...")
        print("   Press Ctrl+C to stop")
        print("=" * 60)
        
        cycle_count = 0
        
        while self.running:
            try:
                cycle_start_time = time.time()
                self.logger.info(f"Starting orchestration cycle #{cycle_count + 1}")
                
                # a. Scan /Needs_Action/ for new items
                action_items = self._scan_needs_action()
                
                # b. Process each pending item (up to max_items_per_cycle)
                max_items = self.bronze_tier_config.get("max_items_per_cycle", 5)
                items_to_process = action_items[:max_items]
                
                for item in items_to_process:
                    self._process_action_item(item)
                
                # c. Scan /Plans/ for plans marked "ready_to_execute"
                ready_plans = self._scan_ready_plans()
                
                for plan in ready_plans:
                    self._execute_plan(plan)
                
                # d. Update dashboard
                task_planner.update_dashboard()
                
                # e. Sleep until next cycle
                elapsed = time.time() - cycle_start_time
                sleep_time = max(0, self.check_interval - elapsed)
                
                self.logger.info(f"Cycle #{cycle_count + 1} completed in {elapsed:.2f}s, sleeping for {sleep_time:.2f}s")
                
                # Sleep in 1-second intervals to allow for interruption
                slept = 0
                while slept < sleep_time and self.running:
                    time.sleep(1)
                    slept += 1
                
                cycle_count += 1
                
            except Exception as e:
                self.logger.error(f"Error in main loop: {str(e)}")
                time.sleep(5)  # Brief pause before continuing
        
        self.logger.info("Atlas Orchestrator shutting down...")
        print("\n🛑 Atlas Orchestrator shut down gracefully")
    
    def shutdown(self):
        """Perform cleanup before shutdown."""
        self.logger.info("Performing shutdown cleanup")
        # Update dashboard one final time
        try:
            task_planner.update_dashboard()
        except Exception as e:
            self.logger.error(f"Error updating dashboard during shutdown: {str(e)}")


def main():
    """Main function to run the orchestrator with CLI arguments."""
    parser = argparse.ArgumentParser(description="Atlas Digital FTE Orchestrator - Bronze Tier")
    parser.add_argument("--daemon", action="store_true", help="Run continuously in daemon mode")
    parser.add_argument("--once", action="store_true", help="Run single execution")
    parser.add_argument("--dry-run", action="store_true", help="Simulate only, don't move files")
    
    args = parser.parse_args()
    
    # Default to daemon mode if no mode specified
    if not args.daemon and not args.once:
        args.daemon = True
    
    orchestrator = None
    try:
        orchestrator = AtlasOrchestrator(dry_run=args.dry_run)
        
        if args.once:
            orchestrator.run_once()
        else:  # daemon mode
            orchestrator.run_daemon()
            
    except KeyboardInterrupt:
        print("\n🛑 Received keyboard interrupt, shutting down...")
    except Exception as e:
        print(f"Fatal error in orchestrator: {str(e)}")
        if 'orchestrator' in locals() and orchestrator:
            orchestrator.logger.error(f"Fatal error: {str(e)}")
    finally:
        if orchestrator:
            orchestrator.shutdown()


if __name__ == "__main__":
    main()