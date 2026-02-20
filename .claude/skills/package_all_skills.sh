#!/bin/bash
# package_all_skills.sh
# Script to package all Digital FTE skills into distributable format

echo "Packaging all Digital FTE skills..."

SKILLS_DIR="./.claude/skills"
OUTPUT_DIR="./.claude/skills/packaged"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Create output directory
mkdir -p "$OUTPUT_DIR"

# List of all skills to package
SKILLS=("vault-architect" "watcher-engineer" "mcp-server-smith" "hitl-gatekeeper" "orchestration-maestro")

echo "Packaging individual skills..."

for skill in "${SKILLS[@]}"; do
    echo "Packaging $skill..."
    cd "$SKILLS_DIR"
    OUTPUT_FILE="$OUTPUT_DIR/${skill}_${TIMESTAMP}.skill"
    zip -r "$OUTPUT_FILE" "$skill" -x "*.git*" "*.DS_Store" "*__pycache__*" "*.pyc"

    if [ $? -eq 0 ]; then
        echo "✓ $skill packaged successfully: $(basename $OUTPUT_FILE)"
        echo "  Size: $(du -h "$OUTPUT_FILE" | cut -f1)"
    else
        echo "✗ Error packaging $skill"
    fi
    echo ""
done

# Create a complete system package
echo "Creating complete Digital FTE system package..."
SYSTEM_OUTPUT_FILE="$OUTPUT_DIR/digital_fte_system_${TIMESTAMP}.skill"
cd "$SKILLS_DIR"
zip -r "$SYSTEM_OUTPUT_FILE" "vault-architect" "watcher-engineer" "mcp-server-smith" "hitl-gatekeeper" "orchestration-maestro" -x "*.git*" "*.DS_Store" "*__pycache__*" "*.pyc"

if [ $? -eq 0 ]; then
    echo "✓ Complete Digital FTE system packaged successfully: $(basename $SYSTEM_OUTPUT_FILE)"
    echo "  Size: $(du -h "$SYSTEM_OUTPUT_FILE" | cut -f1)"
else
    echo "✗ Error creating complete system package"
fi

echo ""
echo "All packages created in: $OUTPUT_DIR"
echo "Packaging complete!"