import sys
import os
import json
from pathlib import Path

# Add project root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from Core.ralph_loop import RalphLoopManager

def test_ralph_logic():
    print("🧪 Testing Ralph Wiggum Autonomous Loop Logic...")
    vault_path = Path("AI_Employee_Vault")
    ralph = RalphLoopManager(vault_path, max_iterations=3)
    
    task_id = "test_task_123"
    prompt = "Finish this test task."
    
    # 1. Test simulation execution
    print("\n[Test 1] Execution & Promise Detection")
    success = ralph.execute_task(task_id, prompt)
    print(f"  - Success: {success}")
    assert success == True
    
    # 2. Test checkpointing (implicit in Test 1, but let's verify Done state)
    print("\n[Test 2] State Finalization")
    summary_file = vault_path / "Done" / f"{task_id}_summary.json"
    print(f"  - Summary file exists: {summary_file.exists()}")
    assert summary_file.exists()
    
    # 3. Test iteration limit (using a non-'test' task to simulate unfinished)
    print("\n[Test 3] Iteration Limits")
    hard_task_id = "hard_task"
    success_hard = ralph.execute_task(hard_task_id, "This will fail max iterations.")
    print(f"  - Hard task success: {success_hard} (Expected False)")
    assert success_hard == False
    
    checkpoint_file = vault_path / "In_Progress" / "Ralph" / f"{hard_task_id}_checkpoint.json"
    print(f"  - Checkpoint preserved for hard task: {checkpoint_file.exists()}")
    assert checkpoint_file.exists()
    
    with open(checkpoint_file) as f:
        state = json.load(f)
        print(f"  - Iterations reached: {state['iterations']}")
        assert state['iterations'] == 3

    print("\n✅ Ralph Wiggum logic verification passed!")

if __name__ == "__main__":
    test_ralph_logic()
