"""
HamzAI: Silver to Gold Tier Migration Script
Automates the structural and configurational transition.
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime

# Add project root to path so we can import Config
sys.path.append(str(Path(__file__).parent.parent))
from Core.config import Config

def migrate():
    print("[*] Initiating Migration: Silver -> Gold Tier")
    
    # 1. Ensure Vault Structure
    print("[*] Expanding Vault Architecture...")
    Config.ensure_vault_structure()
    
    # 2. Add Readmes to new folders for clarity
    print("[*] Adding folder documentation...")
    readme_content = {
        Config.BRIEFINGS: "# Briefings\nStrategic daily summaries and Monday Morning CEO reports.",
        Config.ACCOUNTING: "# Accounting\nGeneral ledger, transaction logs, and financial projections.",
        Config.ODOO_SYNC: "# Odoo Sync\nState tracking for Odoo integration (Invoices, CRM status).",
        Config.IN_PROGRESS: "# In Progress\nActive tasks currently being processed by agents.",
        Config.NEEDS_ACTION / "Strategic": "# Strategic Actions\nHigh-level business decisions and planning tasks."
    }
    
    for folder, content in readme_content.items():
        readme_path = folder / "README.md"
        if not readme_path.exists():
            readme_path.write_text(content)
            print(f"  [+] Created README in: {folder.name}")

    # 3. Update .env file
    env_path = Config.PROJECT_ROOT / ".env"
    if env_path.exists():
        print("[*] Updating .env configuration...")
        content = env_path.read_text()
        if "HAMZ_TIER=silver" in content:
            content = content.replace("HAMZ_TIER=silver", "HAMZ_TIER=gold")
            print("  [+] Tier set to GOLD")
        
        if "AUTO_EXECUTE=false" in content:
            content = content.replace("AUTO_EXECUTE=false", "AUTO_EXECUTE=true  # Gold Tier Autonomy")
            print("  [+] Autonomy ENABLED")
            
        env_path.write_text(content)

    # 4. Check for Odoo MCP server presence
    odoo_mcp_path = Config.PROJECT_ROOT / "mcp-servers" / "odoo-mcp"
    if not odoo_mcp_path.exists():
        print("[!] Warning: Odoo MCP server directory missing. Creating placeholder.")
        odoo_mcp_path.mkdir(parents=True, exist_ok=True)
        (odoo_mcp_path / "server.py").write_text("# Odoo MCP Server Implementation Placeholder\n")

    print(f"\n[SUCCESS] Migration to GOLD TIER completed at {datetime.now().strftime('%H:%M:%S')}")
    print(f"[*] Vault: {Config.VAULT_PATH.absolute()}")
    print("[*] Run 'python hamz.py pulse' to verify status.")

if __name__ == "__main__":
    migrate()
