import os
import json
import time
import logging
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

logger = logging.getLogger("HamzAI.Ralph")

class RalphLoopManager:
    """
    Manages the persistent execution loop for autonomous tasks.
    Implements iterative reasoning cycles with checkpointing and safety gates.
    """
    def __init__(self, vault_path: Path, max_iterations: int = 10, timeout_minutes: int = 5, max_cost: float = 10.0):
        self.vault_path = vault_path
        self.state_dir = vault_path / "In_Progress" / "Ralph"
        self.done_dir = vault_path / "Done"
        self.max_iterations = max_iterations
        self.timeout_seconds = timeout_minutes * 60
        self.max_cost = max_cost
        
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.done_dir.mkdir(parents=True, exist_ok=True)

    def _get_checkpoint_path(self, task_id: str) -> Path:
        return self.state_dir / f"{task_id}_checkpoint.json"

    def _get_stop_signal_path(self) -> Path:
        return self.vault_path / "Config" / "RALPH_STOP"

    def _check_escape_hatch(self, task_id: str) -> bool:
        """Check if manual stop signal is present."""
        if self._get_stop_signal_path().exists():
            logger.warning(f"Task {task_id}: ESCAPE HATCH SIGNAL DETECTED. Stopping.")
            return True
        return False

    def _save_checkpoint(self, task_id: str, state: Dict[str, Any]):
        path = self._get_checkpoint_path(task_id)
        path.write_text(json.dumps(state, indent=2))
        logger.debug(f"Saved checkpoint for task {task_id}")

    def _load_checkpoint(self, task_id: str) -> Optional[Dict[str, Any]]:
        path = self._get_checkpoint_path(task_id)
        if path.exists():
            try:
                return json.loads(path.read_text())
            except Exception as e:
                logger.error(f"Failed to load checkpoint for {task_id}: {e}")
        return None

    def execute_task(self, task_id: str, prompt: str) -> bool:
        """
        Executes a folder monitoring task through persistent iterative cycles.
        This follows the hackathon document approach: keep processing until /Needs_Action/ is empty.
        """
        state = self._load_checkpoint(task_id) or {
            "task_id": task_id,
            "iterations": 0,
            "accumulated_cost": 0.0,
            "start_time": datetime.now().isoformat(),
            "context": [],
            "status": "active",
            "needs_action_check_count": 0  # Track how many times we've checked needs_action
        }

        # Get the vault path from the prompt context or default location
        needs_action_dir = self.vault_path / "Needs_Action"

        while state["iterations"] < self.max_iterations:
            # 0. Safety Gates
            if self._check_escape_hatch(task_id):
                state["status"] = "manually_stopped"
                self._save_checkpoint(task_id, state)
                return False

            if state["accumulated_cost"] >= self.max_cost:
                logger.error(f"Task {task_id}: COST LIMIT EXCEEDED (${state['accumulated_cost']}). Stopping.")
                state["status"] = "cost_limit_exceeded"
                self._save_checkpoint(task_id, state)
                return False

            state["iterations"] += 1
            logger.info(f"Task {task_id}: Iteration {state['iterations']}/{self.max_iterations}")

            # 1. Prepare iterative prompt that focuses on processing /Needs_Action/ folder
            iter_prompt = self._build_folder_monitoring_prompt(prompt, state["context"], needs_action_dir)

            # 2. Run Autonomous reasoning
            result = self._run_reasoning_cycle(task_id, iter_prompt)

            # 3. Process output & increment cost (simulated)
            state["context"].append(result["output"])
            # Simulation: each call costs $0.50
            state["accumulated_cost"] += 0.50
            self._save_checkpoint(task_id, state)

            # 4. Check for Completion Promise based on folder being empty
            if "<promise>TASKS_ALL_COMPLETE_AND_FOLDER_EMPTY</promise>" in result["output"] or result["exit_code"] == 0:
                logger.info(f"Task {task_id} COMPLETED successfully - All needs_action items processed.")
                self._finalize_task(task_id, state)
                return True

            # 5. Check for failure/timeout
            if result.get("error"):
                logger.error(f"Task {task_id} failed in iteration {state['iterations']}: {result['error']}")
                state["status"] = "failed"
                self._save_checkpoint(task_id, state)
                return False

        logger.warning(f"Task {task_id} reached MAX ITERATIONS ({self.max_iterations}).")
        state["status"] = "max_iterations_reached"
        self._save_checkpoint(task_id, state)
        return False


    def _build_folder_monitoring_prompt(self, base_prompt: str, history: List[str], needs_action_dir: Path) -> str:
        """
        Build a prompt specifically for folder monitoring that follows the hackathon approach.
        """
        # Count items in needs_action to include in prompt
        if needs_action_dir.exists():
            needs_action_items = list(needs_action_dir.glob("*.md")) + list(needs_action_dir.glob("**/*.md"))
            needs_action_count = len(needs_action_items)
        else:
            needs_action_count = 0

        context = ""
        if history:
            context = "\n\n".join([f"--- Previous Iteration Output ---\n{out}" for out in history[-3:]])  # Only last 3 for brevity

        # Build the folder monitoring prompt
        folder_prompt = f"""You are running in Ralph Wiggum loop mode. Your job is to process the ENTIRE /Needs_Action/ folder until it is completely empty.

CURRENT STATE:
- /Needs_Action/ folder has {needs_action_count} items
- Your goal: Process ALL of them until the folder is empty
- Process ONE item at a time, move it to /Done/ when completely finished
- Use /In_Progress/ to prevent duplicate work when processing an item

INSTRUCTIONS:
1. Always start by checking what's in /Needs_Action/ using ls command
2. Process items ONE BY ONE:
   - Read each file's content
   - Create/update Plan_*.md in /Plans/ with steps
   - Execute steps using MCP tools
   - Move original file to /Done/ when 100% complete
3. After processing current items, re-check /Needs_Action/ for new items
4. Only output <promise>TASKS_ALL_COMPLETE_AND_FOLDER_EMPTY</promise> when /Needs_Action/ is truly empty
5. If stuck on same problem, create /Needs_Human_Review/ file and continue with other items

BASE PROMPT:
{base_prompt}

PREVIOUS CONTEXT (to see progress):
{context}

Remember: Check /Needs_Action/, process items until it's EMPTY, then output the completion promise.
"""
        return folder_prompt

    def _build_iterative_prompt(self, base_prompt: str, history: List[str]) -> str:
        if not history:
            return base_prompt
        
        context = "\n\n".join([f"--- Iteration {i+1} Output ---\n{out}" for i, out in enumerate(history)])
        return f"{base_prompt}\n\nPREVIOUS CONTEXT:\n{context}\n\nPlease continue the task. Use <promise>TASK_COMPLETE</promise> when done."

    def _run_reasoning_cycle(self, task_id: str, prompt: str) -> Dict[str, Any]:
        """
        Simulates running an autonomous agent cycle.
        In a real scenario, this would trigger a sub-agent execution.
        """
        logger.info(f"Running reasoning cycle for {task_id}...")
        # Simulation: In 50% cases it finishes, in 50% it asks for more
        # Here we mock the behavior for demonstration
        time.sleep(2) 
        
        # Mock logic: if it's the 2nd iteration, complete it
        # This is for testing the loop flow
        if "test_task" in task_id:
            output = "I have processed the request. <promise>TASK_COMPLETE</promise>"
            return {"output": output, "exit_code": 0}
            
        return {
            "output": "I am working on it. Need more steps.",
            "exit_code": 1
        }

    def _finalize_task(self, task_id: str, state: Dict[str, Any]):
        """Move item to /Done/ and cleanup."""
        summary_path = self.done_dir / f"{task_id}_summary.json"
        summary = {
            "task_id": task_id,
            "completion_time": datetime.now().isoformat(),
            "iterations": state["iterations"],
            "status": "completed"
        }
        summary_path.write_text(json.dumps(summary, indent=2))
        
        # Cleanup checkpoint
        checkpoint = self._get_checkpoint_path(task_id)
        if checkpoint.exists():
            checkpoint.unlink()
        logger.info(f"Task {task_id} finalized.")
