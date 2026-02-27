import os
import sys
from pathlib import Path
import subprocess

def setup_gold():
    print("🌟 Initializing HamzAI Gold Tier Setup...")
    
    # 1. Ensure Vault Structure
    vault_path = Path("AI_Employee_Vault")
    dirs = [
        "Needs_Action/Business", "Needs_Action/Personal", "Needs_Action/General",
        "In_Progress/Ralph", "Done", "Logs/Audit", "Config", "Briefings", "Templates"
    ]
    for d in dirs:
        (vault_path / d).mkdir(parents=True, exist_ok=True)
    print("✅ Vault structure verified.")

    # 2. Check for .env
    if not Path(".env").exists():
        print("⚠️ .env file missing. Creating template...")
        with open(".env", "w") as f:
            f.write("ODOO_URL=http://localhost:8069\nODOO_DB=odoo\nODOO_USERNAME=admin\nODOO_API_KEY=\nDRY_RUN=true\n")
        print("✅ .env template created. Please update it with your credentials.")

    # 3. Verify Dependencies
    try:
        import playwright
        print("✅ Dependencies verified.")
    except ImportError:
        print("❌ Missing dependencies. Run: pip install -r requirements.txt")

    print("\n🚀 Setup Complete. To start HamzAI, run: python orchestrator.py --daemon")

if __name__ == "__main__":
    setup_gold()
