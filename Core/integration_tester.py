import sys
import os
import time
import shutil
from pathlib import Path

# Add project root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from Core.config import Config
from Core.safety_manager import SafetyManager
from Core.ralph_loop import RalphLoopManager
from Core.dashboard_generator import DashboardGenerator

class GoldIntegrationTester:
    def __init__(self):
        self.vault_path = Config.VAULT_PATH
        self.sm = SafetyManager(self.vault_path)
        self.ralph = RalphLoopManager(self.vault_path)
        self.dg = DashboardGenerator(self.vault_path)

    def run_load_test(self, count=100):
        print(f"🚀 [LOAD TEST] Generating {count} mock items...")
        for i in range(count):
            task_path = Config.NEEDS_ACTION / "General" / f"LOAD_TEST_{i}.md"
            task_path.write_text(f"Task {i} for load testing.")
        
        start = time.time()
        self.dg.update_dashboard()
        duration = time.time() - start
        print(f"✅ Dashboard compiled in {duration:.2f}s for {count} items.")

    def run_chaos_test(self):
        print("\n🔥 [CHAOS TEST] Simulating Component Failure...")
        err = Exception("Connection Refused: Odoo Offline")
        # Trigger circuit breaker
        for _ in range(6):
            self.sm.handle_error("OdooMCP", err)
            
        is_open = not self.sm.can_execute("OdooMCP")
        print(f"✅ Odoo Circuit Breaker Open: {is_open}")
        assert is_open == True

    def run_recovery_test(self):
        print("\n🔄 [RECOVERY TEST] Simulating mid-task crash...")
        task_id = "recovery_test_task"
        # Simulate partial progress
        state = {
            "iterations": 2,
            "accumulated_cost": 1.0,
            "status": "active",
            "context": ["Step 1 done", "Step 2 done"]
        }
        self.ralph._save_checkpoint(task_id, state)
        
        # Resume
        print("  - Restarting Ralph loop for the task...")
        # Since _run_reasoning_cycle is mocked to return TASK_COMPLETE for 'test_task'
        # we can verify it resumes and finishes.
        success = self.ralph.execute_task(task_id, "Test prompt")
        print(f"✅ Task recovered and completed: {success}")
        assert success == True

if __name__ == "__main__":
    tester = GoldIntegrationTester()
    tester.run_load_test(100)
    tester.run_chaos_test()
    tester.run_recovery_test()
    print("\n🏆 Integration & Chaos Testing Suite Passed!")
