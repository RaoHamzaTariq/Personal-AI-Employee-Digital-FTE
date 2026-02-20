#!/bin/bash
# create_vault_structure.sh
# Script to create a new Digital FTE vault structure for a specific tier

TIER=${1:-"bronze"}
VAULT_PATH=${2:-"./AI_Employee_Vault"}

echo "Creating $TIER tier vault structure at $VAULT_PATH"

case $TIER in
    "bronze")
        # Create Bronze tier structure
        mkdir -p "$VAULT_PATH"
        mkdir -p "$VAULT_PATH/00_Inbox"
        mkdir -p "$VAULT_PATH/01_Needs_Action"
        mkdir -p "$VAULT_PATH/02_In_Progress"
        mkdir -p "$VAULT_PATH/03_Done"
        mkdir -p "$VAULT_PATH/04_Logs"
        mkdir -p "$VAULT_PATH/05_Scripts"

        # Create basic files
        touch "$VAULT_PATH/COMPANY_CONTEXT_BRONZE.md"
        touch "$VAULT_PATH/Dashboard.md"
        touch "$VAULT_PATH/Company_Handbook.md"
        touch "$VAULT_PATH/SKILL_INDEX.md"

        echo "Bronze tier vault structure created successfully!"
        ;;
    "silver")
        # Create Silver tier structure
        mkdir -p "$VAULT_PATH"
        mkdir -p "$VAULT_PATH/00_Inbox"
        mkdir -p "$VAULT_PATH/01_Needs_Action/Personal"
        mkdir -p "$VAULT_PATH/01_Needs_Action/Business"
        mkdir -p "$VAULT_PATH/02_In_Progress"
        mkdir -p "$VAULT_PATH/03_Pending_Approval/Email"
        mkdir -p "$VAULT_PATH/03_Pending_Approval/LinkedIn"
        mkdir -p "$VAULT_PATH/04_Approved"
        mkdir -p "$VAULT_PATH/05_Done"
        mkdir -p "$VAULT_PATH/06_Rejected"
        mkdir -p "$VAULT_PATH/07_Logs"
        mkdir -p "$VAULT_PATH/08_Config"
        mkdir -p "$VAULT_PATH/09_Skills"
        mkdir -p "$VAULT_PATH/10_Scripts"
        mkdir -p "$VAULT_PATH/11_Backups"

        # Create Silver tier files
        touch "$VAULT_PATH/COMPANY_CONTEXT_SILVER.md"
        touch "$VAULT_PATH/Dashboard.md"
        touch "$VAULT_PATH/Company_Handbook.md"
        touch "$VAULT_PATH/SKILL_INDEX.md"
        touch "$VAULT_PATH/08_Config/mcp.json"
        touch "$VAULT_PATH/08_Config/watchers.yaml"
        touch "$VAULT_PATH/08_Config/credentials.env.example"
        touch "$VAULT_PATH/10_Scripts/start_watchers.sh"
        touch "$VAULT_PATH/10_Scripts/stop_watchers.sh"
        touch "$VAULT_PATH/10_Scripts/test_mcp.sh"

        echo "Silver tier vault structure created successfully!"
        ;;
    "gold")
        # Create Gold tier structure
        mkdir -p "$VAULT_PATH"
        mkdir -p "$VAULT_PATH/00_Inbox"
        mkdir -p "$VAULT_PATH/01_Needs_Action/Personal"
        mkdir -p "$VAULT_PATH/01_Needs_Action/Business"
        mkdir -p "$VAULT_PATH/02_In_Progress/Atlas"
        mkdir -p "$VAULT_PATH/03_Pending_Approval/Email"
        mkdir -p "$VAULT_PATH/03_Pending_Approval/LinkedIn"
        mkdir -p "$VAULT_PATH/03_Pending_Approval/WhatsApp"
        mkdir -p "$VAULT_PATH/03_Pending_Approval/Financial"
        mkdir -p "$VAULT_PATH/04_Approved"
        mkdir -p "$VAULT_PATH/05_Done/2026"
        mkdir -p "$VAULT_PATH/06_Rejected"
        mkdir -p "$VAULT_PATH/07_Logs/2026"
        mkdir -p "$VAULT_PATH/08_Config"
        mkdir -p "$VAULT_PATH/09_Skills"
        mkdir -p "$VAULT_PATH/10_Scripts"
        mkdir -p "$VAULT_PATH/11_Backups"
        mkdir -p "$VAULT_PATH/12_AI_Models"

        # Create Gold tier files
        touch "$VAULT_PATH/COMPANY_CONTEXT_GOLD.md"
        touch "$VAULT_PATH/Dashboard.md"
        touch "$VAULT_PATH/Company_Handbook.md"
        touch "$VAULT_PATH/SKILL_INDEX.md"
        touch "$VAULT_PATH/08_Config/mcp.json"
        touch "$VAULT_PATH/08_Config/watchers.yaml"
        touch "$VAULT_PATH/08_Config/odoo_integration.json"
        touch "$VAULT_PATH/08_Config/credentials.env"

        echo "Gold tier vault structure created successfully!"
        ;;
    *)
        echo "Usage: $0 {bronze|silver|gold} [vault_path]"
        echo "  bronze  - Create basic file processing structure"
        echo "  silver  - Create multi-source monitoring structure"
        echo "  gold    - Create full automation structure"
        exit 1
        ;;
esac

echo "Vault structure created at: $VAULT_PATH"
echo "Contents:"
find "$VAULT_PATH" -type d | sort