import asyncio
import os
import json
from pathlib import Path
from safety import HITLGatekeeper

async def test_safety_logic():
    print("🧪 Testing Odoo MCP Safety Logic...")
    gk = HITLGatekeeper()
    
    # Test 1: Low Risk Invoice
    print("\n[Test 1] Low Risk Invoice creation")
    invoice_params = {"partner_id": 1, "total": 45}
    risk = gk.assess_risk("create_invoice", invoice_params)
    print(f"  - Score: {risk.score}, Approval Required: {risk.requires_approval}")
    assert risk.requires_approval == False
    
    # Test 2: High Risk Payment
    print("\n[Test 2] High Risk Payment (>$100)")
    payment_params = {"invoice_id": 123, "amount": 150}
    risk = gk.assess_risk("record_payment", payment_params)
    print(f"  - Score: {risk.score}, Approval Required: {risk.requires_approval}")
    assert risk.requires_approval == True
    
    # Approval generation
    app_id = gk.create_approval_request("record_payment", payment_params, risk)
    print(f"  - Generated Approval ID: {app_id}")
    app_file = Path(f"AI_Employee_Vault/Pending_Approval/Accounting/{app_id}.md")
    assert app_file.exists()
    print(f"  - Approval file created: {app_file}")

    # Test 3: Auto-approved Expense
    print("\n[Test 3] Small Recurring Expense (<$50)")
    expense_params = {"amount": 35, "is_recurring": True}
    risk = gk.assess_risk("create_expense", expense_params)
    print(f"  - Score: {risk.score}, Approval Required: {risk.requires_approval}")
    assert risk.requires_approval == False

    print("\n✅ Safety logic verification passed!")

if __name__ == "__main__":
    asyncio.run(test_safety_logic())
