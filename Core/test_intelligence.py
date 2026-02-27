import sys
import os
from pathlib import Path

# Add project root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from Core.context import ContextEngine
from Core.intelligence_engine import IntelligenceEngine
from Core.dashboard_generator import DashboardGenerator

def test_cross_domain_intelligence():
    print("🧪 Testing Cross-Domain Intelligence...")
    vault_path = Path("AI_Employee_Vault")
    ce = ContextEngine(vault_path)
    ie = IntelligenceEngine(vault_path, ce)
    dg = DashboardGenerator(vault_path)
    
    # 1. Test Domain Detection
    print("\n[Test 1] Domain Detection")
    d1 = ce._detect_domain("Meeting with Client X", {})
    d2 = ce._detect_domain("Family dinner plans", {})
    print(f"  - Business detection: {d1}")
    print(f"  - Personal detection: {d2}")
    assert d1 == "business"
    assert d2 == "personal"
    
    # 2. Test Suggestion Generation
    print("\n[Test 2] Intelligence Engine")
    suggestions = ie.analyze_and_suggest()
    print(f"  - Suggestions generated: {len(suggestions)}")
    assert len(suggestions) > 0
    assert any(s['domain'] == 'shared' for s in suggestions)
    
    # 3. Test Dashboard Generator
    print("\n[Test 3] Unified Dashboard")
    dash_path = dg.update_dashboard()
    print(f"  - Dashboard created at: {dash_path}")
    assert dash_path.exists()
    
    content = dash_path.read_text(encoding='utf-8')
    assert "Unified CEO Dashboard" in content
    assert "Business Domain" in content
    assert "Personal Domain" in content
    print("  - Dashboard content verified.")

    print("\n✅ Cross-Domain Intelligence logic verified!")

if __name__ == "__main__":
    test_cross_domain_intelligence()
