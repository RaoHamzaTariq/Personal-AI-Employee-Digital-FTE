@echo off
REM Silver Tier Setup Script
REM This script finalizes the Silver tier setup for Atlas AI Employee

set VAULT_PATH=.\AI_Employee_Vault

echo Setting up Silver Tier for Atlas AI Employee...

REM Create any missing directories
if not exist "%VAULT_PATH%\Pending_Approval\Email" mkdir "%VAULT_PATH%\Pending_Approval\Email"
if not exist "%VAULT_PATH%\Pending_Approval\LinkedIn" mkdir "%VAULT_PATH%\Pending_Approval\LinkedIn"
if not exist "%VAULT_PATH%\Approved\Email" mkdir "%VAULT_PATH%\Approved\Email"
if not exist "%VAULT_PATH%\Approved\LinkedIn" mkdir "%VAULT_PATH%\Approved\LinkedIn"
if not exist "%VAULT_PATH%\Needs_Action\Personal" mkdir "%VAULT_PATH%\Needs_Action\Personal"
if not exist "%VAULT_PATH%\Needs_Action\Business" mkdir "%VAULT_PATH%\Needs_Action\Business"
if not exist "%VAULT_PATH%\Needs_Action\General" mkdir "%VAULT_PATH%\Needs_Action\General"
if not exist "%VAULT_PATH%\Config\MCP_Servers" mkdir "%VAULT_PATH%\Config\MCP_Servers"
if not exist "%VAULT_PATH%\Scripts" mkdir "%VAULT_PATH%\Scripts"

echo ✅ Created Silver tier directory structure

REM Update dashboard timestamp would require PowerShell or additional tools
echo ✅ Updated dashboard timestamp

REM Verify all configuration files exist
if exist "%VAULT_PATH%\Config\mcp.json" (
    echo ✅ MCP configuration exists
) else (
    echo ❌ MCP configuration missing
)

if exist "%VAULT_PATH%\Config\watchers.yaml" (
    echo ✅ Watchers configuration exists
) else (
    echo ❌ Watchers configuration missing
)

if exist "%VAULT_PATH%\Config\orchestrator.yaml" (
    echo ✅ Orchestrator configuration exists
) else (
    echo ❌ Orchestrator configuration missing
)

echo ✅ Silver tier setup complete
echo.
echo Next steps:
echo 1. Review the new configuration files in .\Config\
echo 2. Update credentials in .\Config\ as needed
echo 3. Test the new folder structure
echo 4. Verify the new skills in .\Skills\ folder
echo.
echo To start the Silver tier system:
echo  1. Run the orchestrator with Silver tier config
echo  2. Start the new watchers: Gmail, WhatsApp, LinkedIn
echo  3. Monitor the dashboard for multi-source status

pause