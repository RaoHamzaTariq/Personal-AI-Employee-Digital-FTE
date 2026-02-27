import sys
import os
import time
import json
from pathlib import Path

# Add project root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from Core.safety_manager import SafetyManager, ErrorCategory
from Utils.audit_logger import AuditLogger

def test_safety_logic():
    print("🧪 Testing Safety & Recovery Logic...")
    vault_path = Path("AI_Employee_Vault")
    sm = SafetyManager(vault_path)
    al = AuditLogger(vault_path)
    
    # 1. Test Error Categorization
    print("\n[Test 1] Error Categorization")
    e1 = Exception("Connection timed out")
    e2 = Exception("Unauthorized access")
    cat1 = sm._categorize_error(e1)
    cat2 = sm._categorize_error(e2)
    print(f"  - Timeout: {cat1.name}")
    print(f"  - Auth: {cat2.name}")
    assert cat1 == ErrorCategory.TRANSIENT
    assert cat2 == ErrorCategory.AUTH

    # 2. Test Circuit Breaker
    print("\n[Test 2] Circuit Breaker")
    comp_id = "TestWatcher"
    for i in range(5):
        retry = sm.handle_error(comp_id, e1)
        print(f"  - Failure {i+1}, Retry signal: {retry}")
    
    can_exec = sm.can_execute(comp_id)
    print(f"  - Can execute after 5 failures: {can_exec}")
    assert can_exec == False

    # 3. Test Audit Logic & Integrity
    print("\n[Test 3] Audit Integrity")
    al.log_action("TestComp", "TestTask", {"param": 1}, "Success", "ok")
    is_valid = al.verify_integrity()
    print(f"  - Integrity check passed: {is_valid}")
    assert is_valid == True
    
    # Manually tamper with log
    print("  - Tampering with log file...")
    with open(al.current_log, "a") as f:
        f.write('{"tampered": true}\n')
    
    is_valid_after = al.verify_integrity()
    print(f"  - Integrity check after tampering: {is_valid_after}")
    assert is_valid_after == False

    print("\n✅ Safety & Recovery system verification passed!")

if __name__ == "__main__":
    test_safety_logic()
