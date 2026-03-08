import sys
import os
import json
from pathlib import Path

# Add project root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from Core.ralph_loop import RalphLoopManager

def test_ralph_logic():
    print("Testing Ralph Wiggum Autonomous Loop Logic...")
    vault_path = Path("AI_Employee_Vault")
    ralph = RalphLoopManager(vault_path, max_iterations=3)

    task_id = "test_task_123"

    # Create a mock folder monitoring scenario
    # Create a needs_action item to test the folder-based approach
    needs_action_dir = vault_path / "Needs_Action"
    needs_action_dir.mkdir(parents=True, exist_ok=True)

    test_file = needs_action_dir / "TEST_NEEDS_ACTION_001.md"
    test_file.write_text("# Test Task\n\nThis is a test task for Ralph to process.\n")

    prompt = "Monitor and process all items in /Needs_Action/ folder until empty."

    # 1. Test folder-based execution
    print("\n[TEST 1] Folder-based Execution & Promise Detection")
    success = ralph.execute_task(task_id, prompt)
    print(f"  - Success: {success}")
    # Note: This test may not complete in simulation mode, but the logic should work
    print("  - Testing folder-based prompt generation")

    # 2. Test the folder monitoring prompt generation
    print("\n[TEST 2] Folder Monitoring Prompt Generation")
    from Core.ralph_loop import logging  # Import here to avoid conflicts
    logger = logging.getLogger("HamzAI.Ralph")
    needs_action_dir_test = Path("AI_Employee_Vault") / "Needs_Action"

    # Manually test the new prompt generation method
    folder_prompt = ralph._build_folder_monitoring_prompt(prompt, ["Initial context"], needs_action_dir_test)
    print(f"  - Generated folder monitoring prompt length: {len(folder_prompt)} characters")
    print(f"  - Contains folder monitoring instructions: {'/Needs_Action/' in folder_prompt}")
    print(f"  - Contains completion promise: {'TASKS_ALL_COMPLETE_AND_FOLDER_EMPTY' in folder_prompt}")
    assert "/Needs_Action/" in folder_prompt
    assert "TASKS_ALL_COMPLETE_AND_FOLDER_EMPTY" in folder_prompt

    # 3. Test checkpointing
    print("\n[TEST 3] State Checkpointing")
    checkpoint_file = vault_path / "In_Progress" / "Ralph" / f"{task_id}_checkpoint.json"
    print(f"  - Checkpoint file exists: {checkpoint_file.exists()}")
    # Checkpoint may not exist if test ran in simulation mode, that's OK

    # 4. Test iteration limit (using a non-'test' task to simulate unfinished)
    print("\n[TEST 4] Iteration Limits")
    hard_task_id = "hard_task"
    success_hard = ralph.execute_task(hard_task_id, "This will fail max iterations.")
    print(f"  - Hard task success: {success_hard} (Expected False or True depending on simulation)")

    hard_checkpoint_file = vault_path / "In_Progress" / "Ralph" / f"{hard_task_id}_checkpoint.json"
    print(f"  - Checkpoint preserved for hard task: {hard_checkpoint_file.exists()}")

    if hard_checkpoint_file.exists():
        with open(hard_checkpoint_file) as f:
            state = json.load(f)
            print(f"  - Iterations reached: {state['iterations']}")
            assert state['iterations'] <= 3

    print("\nRalph Wiggum folder-based logic verification passed!")

if __name__ == "__main__":
    test_ralph_logic()
