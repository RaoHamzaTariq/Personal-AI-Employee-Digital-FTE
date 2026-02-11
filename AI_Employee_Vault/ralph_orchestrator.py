"""
Ralph Orchestrator - Bronze Tier
Monitors /Needs_Action/ items and runs the Ralph Wiggum loop
"""

import os
import sys
import subprocess
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import List


class RalphOrchestrator:
    def __init__(self):
        """Initialize the Ralph Orchestrator."""
        self.vault_path = Path(__file__).parent
        self.needs_action_dir = self.vault_path / "Needs_Action"
        self.logs_dir = self.vault_path / "Logs"
        
        # Setup logging
        self._setup_logging()
        
        self.logger.info("Ralph Orchestrator initialized successfully")
    
    def _setup_logging(self):
        """Setup logging configuration."""
        # Create logs directory if it doesn't exist
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger("RalphOrchestrator")
        self.logger.setLevel(logging.INFO)
        
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # Create file handler
        log_filename = f"ralph_orchestrator_{datetime.now().strftime('%Y-%m-%d')}.log"
        file_handler = logging.FileHandler(self.logs_dir / log_filename)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        
        # Create console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        
        # Add handlers to logger
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def get_needs_action_items(self) -> List[Path]:
        """Get all items in /Needs_Action/ directory."""
        items = []
        if self.needs_action_dir.exists():
            for item in self.needs_action_dir.glob("*.md"):
                if item.is_file():
                    items.append(item)
        return items
    
    def generate_prompt(self, items: List[Path]) -> str:
        """Generate a prompt for Claude based on items in /Needs_Action/."""
        if not items:
            return "No items need processing. Update dashboard and report status."
        
        prompt = "You are Atlas, a Bronze Tier Digital FTE. Process the following items from /Needs_Action/:\n\n"
        
        for item in items:
            prompt += f"- Process: {item.name}\n"
        
        prompt += "\nYour tasks:\n"
        prompt += "1. Analyze each item in /Needs_Action/\n"
        prompt += "2. Create appropriate plans in /Plans/ using task_planner.create_plan()\n"
        prompt += "3. Update the dashboard with current status\n"
        prompt += "4. Move processed items appropriately\n"
        prompt += "5. Output <promise>TASK_COMPLETE</promise> when all tasks are done\n\n"
        prompt += "Context: You are operating in Bronze Tier mode, which means:\n"
        prompt += "- All actions are simulated/logged but not actually executed\n"
        prompt += "- Human approval is required for any real action\n"
        prompt += "- Maintain detailed audit logs\n"
        prompt += "- Be conservative in uncertain situations\n\n"
        prompt += "Begin processing now."
        
        return prompt
    
    def run_ralph_loop(self, task_description: str) -> bool:
        """Run the Ralph Wiggum loop with the given task description."""
        try:
            # Determine the script to run based on the OS
            if os.name == 'nt':  # Windows
                script_path = self.vault_path / "ralph_loop.bat"
                cmd = ["cmd", "/c", str(script_path), task_description]
            else:  # Unix/Mac
                script_path = self.vault_path / "ralph_loop.sh"
                cmd = ["bash", str(script_path), task_description]
            
            self.logger.info(f"Running Ralph loop with command: {' '.join(cmd)}")
            
            # Run the script and capture output
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout per iteration
            )
            
            if result.returncode == 0:
                self.logger.info("Ralph loop completed successfully")
                return True
            else:
                self.logger.error(f"Ralph loop failed with return code {result.returncode}")
                self.logger.error(f"Error output: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error("Ralph loop timed out after 5 minutes")
            return False
        except FileNotFoundError:
            self.logger.error(f"Ralph loop script not found: {script_path}")
            return False
        except Exception as e:
            self.logger.error(f"Error running Ralph loop: {str(e)}")
            return False
    
    def monitor_and_process(self):
        """Monitor /Needs_Action/ and process items using Ralph loop."""
        self.logger.info("Starting Ralph Orchestrator monitoring loop")
        
        while True:
            try:
                # Get items that need action
                items = self.get_needs_action_items()
                
                if items:
                    self.logger.info(f"Found {len(items)} items in Needs_Action, starting Ralph loop")
                    
                    # Generate prompt for Claude
                    prompt = self.generate_prompt(items)
                    
                    # Run the Ralph loop
                    success = self.run_ralph_loop(prompt)
                    
                    if success:
                        self.logger.info("Ralph loop completed successfully")
                    else:
                        self.logger.error("Ralph loop failed")
                        
                    # Wait a bit before checking again
                    time.sleep(10)
                else:
                    self.logger.info("No items in Needs_Action, waiting...")
                    time.sleep(30)  # Wait 30 seconds before checking again
                    
            except KeyboardInterrupt:
                self.logger.info("Received keyboard interrupt, shutting down...")
                break
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {str(e)}")
                time.sleep(10)  # Wait before continuing


def main():
    """Main function to run the Ralph Orchestrator."""
    print("=" * 60)
    print("🤖 Ralph Orchestrator - Bronze Tier")
    print("   Monitoring /Needs_Action/ for items to process...")
    print("   Press Ctrl+C to stop")
    print("=" * 60)
    
    orchestrator = RalphOrchestrator()
    orchestrator.monitor_and_process()


if __name__ == "__main__":
    main()