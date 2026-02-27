# 🚀 Migration Guide: Silver to Gold Tier Upgrade

Follow these steps to upgrade your HamzAI instance from Silver to Gold Tier.

## 1. Vault Expansion
The Gold Tier requires a more granular directory structure for autonomous state management.
1. Create `AI_Employee_Vault/In_Progress/Ralph/` for persistent loop state.
2. Create `AI_Employee_Vault/Logs/Audit/` for immutable logs.
3. Ensure `Needs_Action` has `Business`, `Personal`, and `General` subfolders.

## 2. Dependency Update
Gold Tier introduces Playwright and Odoo integration.
```bash
pip install playwright pydantic pyyaml
playwright install chromium
```

## 3. Configuration Update
1. Update `Core/orchestrator.yaml` to set `tier: gold` and enable `autonomous_loop`.
2. Configure `.env` with your Odoo credentials and `VAULT_PATH`.

## 4. Migration Script
Run the automated migration utility:
```bash
python Utils/migrate_silver_to_gold.py
```
This script will move your existing Silver items into the new Gold structure and initialize the context engine.

## 5. First Run
Start the orchestrator in daemon mode to activate all sentinels and the Ralph loop:
```bash
python orchestrator.py --daemon
```

*Welcome to the Gold Tier.*
