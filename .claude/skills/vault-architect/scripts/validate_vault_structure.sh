#!/bin/bash
# validate_vault_structure.sh
# Script to validate an existing Digital FTE vault structure

VAULT_PATH=${1:-"./AI_Employee_Vault"}

if [ ! -d "$VAULT_PATH" ]; then
    echo "Error: Vault directory does not exist: $VAULT_PATH"
    exit 1
fi

echo "Validating vault structure at: $VAULT_PATH"
echo ""

# Check for required root files
REQUIRED_FILES=(
    "Dashboard.md"
    "Company_Handbook.md"
    "SKILL_INDEX.md"
)

echo "Checking for required root files..."
for file in "${REQUIRED_FILES[@]}"; do
    if [ -f "$VAULT_PATH/$file" ]; then
        echo "✓ $file exists"
    else
        echo "✗ $file missing"
    fi
done

# Check for required folders
REQUIRED_FOLDERS=(
    "00_Inbox"
    "01_Needs_Action"
    "02_In_Progress"
    "03_Done"
    "04_Logs"
)

echo ""
echo "Checking for required folders..."
for folder in "${REQUIRED_FOLDERS[@]}"; do
    if [ -d "$VAULT_PATH/$folder" ]; then
        echo "✓ $folder exists"
    else
        echo "✗ $folder missing"
    fi
done

# Check for Silver tier additions
SILVER_FOLDERS=(
    "01_Needs_Action/Personal"
    "01_Needs_Action/Business"
    "03_Pending_Approval"
    "05_Done"
    "06_Rejected"
    "08_Config"
    "09_Skills"
    "10_Scripts"
)

echo ""
echo "Checking for Silver tier additions..."
SILVER_PRESENT=true
for folder in "${SILVER_FOLDERS[@]}"; do
    if [ -d "$VAULT_PATH/$folder" ]; then
        echo "✓ $folder exists"
    else
        echo "✗ $folder missing (Silver tier feature)"
        SILVER_PRESENT=false
    fi
done

# Check for Silver tier specific files
SILVER_FILES=(
    "COMPANY_CONTEXT_SILVER.md"
    "08_Config/mcp.json"
    "08_Config/watchers.yaml"
    "08_Config/credentials.env.example"
)

if [ "$SILVER_PRESENT" = true ]; then
    echo ""
    echo "Checking for Silver tier specific files..."
    for file in "${SILVER_FILES[@]}"; do
        if [ -f "$VAULT_PATH/$file" ]; then
            echo "✓ $file exists"
        else
            echo "✗ $file missing (Silver tier feature)"
        fi
    done
fi

# Check for Gold tier additions
GOLD_FOLDERS=(
    "02_In_Progress/Atlas"
    "03_Pending_Approval/WhatsApp"
    "03_Pending_Approval/Financial"
    "12_AI_Models"
)

echo ""
echo "Checking for Gold tier additions..."
for folder in "${GOLD_FOLDERS[@]}"; do
    if [ -d "$VAULT_PATH/$folder" ]; then
        echo "✓ $folder exists"
    else
        echo "✗ $folder missing (Gold tier feature)"
    fi
done

# Summary
echo ""
echo "Validation complete for: $VAULT_PATH"
echo "Tier assessment:"
if [ -f "$VAULT_PATH/COMPANY_CONTEXT_SILVER.md" ] && [ -d "$VAULT_PATH/01_Needs_Action/Personal" ]; then
    if [ -d "$VAULT_PATH/02_In_Progress/Atlas" ] && [ -d "$VAULT_PATH/03_Pending_Approval/WhatsApp" ]; then
        echo "  → Gold tier structure detected"
    else
        echo "  → Silver tier structure detected"
    fi
else
    echo "  → Bronze tier structure detected (or incomplete)"
fi

echo ""
echo "Recommendations:"
if [ ! -f "$VAULT_PATH/COMPANY_CONTEXT_SILVER.md" ]; then
    echo "  - Consider upgrading to Silver tier for multi-source monitoring"
fi
if [ ! -d "$VAULT_PATH/02_In_Progress/Atlas" ]; then
    echo "  - Consider upgrading to Gold tier for full automation"
fi

if [ -d "$VAULT_PATH/12_AI_Models" ]; then
    echo "  - Gold tier fully implemented"
fi