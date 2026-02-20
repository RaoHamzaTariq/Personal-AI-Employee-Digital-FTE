#!/bin/bash
# Silver Tier Setup Script
# This script finalizes the Silver tier setup for Atlas AI Employee

VAULT_PATH="./AI_Employee_Vault"

echo "Setting up Silver Tier for Atlas AI Employee..."

# Create any missing directories
mkdir -p "$VAULT_PATH/Pending_Approval/Email"
mkdir -p "$VAULT_PATH/Pending_Approval/LinkedIn"
mkdir -p "$VAULT_PATH/Approved/Email"
mkdir -p "$VAULT_PATH/Approved/LinkedIn"
mkdir -p "$VAULT_PATH/Needs_Action/Personal"
mkdir -p "$VAULT_PATH/Needs_Action/Business"
mkdir -p "$VAULT_PATH/Needs_Action/General"
mkdir -p "$VAULT_PATH/Config/MCP_Servers"
mkdir -p "$VAULT_PATH/Scripts"

echo "✅ Created Silver tier directory structure"

# Update dashboard with current timestamp
sed -i "s/updated: \".*\"/updated: \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"/" "$VAULT_PATH/Dashboard.md"

echo "✅ Updated dashboard timestamp"

# Verify all configuration files exist
if [ -f "$VAULT_PATH/Config/mcp.json" ]; then
    echo "✅ MCP configuration exists"
else
    echo "❌ MCP configuration missing"
fi

if [ -f "$VAULT_PATH/Config/watchers.yaml" ]; then
    echo "✅ Watchers configuration exists"
else
    echo "❌ Watchers configuration missing"
fi

if [ -f "$VAULT_PATH/Config/orchestrator.yaml" ]; then
    echo "✅ Orchestrator configuration exists"
else
    echo "❌ Orchestrator configuration missing"
fi

echo "✅ Silver tier setup complete"
echo ""
echo "Next steps:"
echo "1. Review the new configuration files in ./Config/"
echo "2. Update credentials in ./Config/ as needed"
echo "3. Test the new folder structure"
echo "4. Verify the new skills in ./Skills/ folder"
echo ""
echo "To start the Silver tier system:"
echo " 1. Run the orchestrator with Silver tier config"
echo " 2. Start the new watchers: Gmail, WhatsApp, LinkedIn"
echo " 3. Monitor the dashboard for multi-source status"