import sys
import os
from pathlib import Path

# Add project root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from Core.briefing_manager import BriefingManager

def test_briefing_manager():
    print("🧪 Testing Autonomous CEO Briefing System...")
    vault_path = Path("AI_Employee_Vault")
    bm = BriefingManager(vault_path)
    
    # Generate report
    print("\n[Test 1] Report Generation")
    report_path = bm.generate_weekly_report()
    print(f"  - Report generated at: {report_path}")
    assert report_path.exists()
    
    # Verify content
    print("\n[Test 2] Content Verification")
    content = report_path.read_text(encoding='utf-8')
    assert "CEO Weekly Briefing" in content
    assert "Financial Intelligence" in content
    assert "Revenue" in content
    assert "Atlas AI" in content
    print("  - Content looks correct and placeholders are replaced.")

    print("\n✅ CEO Briefing system verification passed!")

if __name__ == "__main__":
    test_briefing_manager()
