#!/bin/bash
# package_skill.sh
# Script to package the orchestration-maestro skill into a distributable format

SKILL_NAME="orchestration-maestro"
SKILL_DIR="./.claude/skills/$SKILL_NAME"
OUTPUT_DIR="./.claude/skills/packaged"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo "Packaging skill: $SKILL_NAME"

# Create output directory
mkdir -p "$OUTPUT_DIR"

# Create the package
OUTPUT_FILE="$OUTPUT_DIR/${SKILL_NAME}_${TIMESTAMP}.skill"

# Create the skill package (as a zip file)
cd ./.claude/skills
zip -r "$OUTPUT_FILE" "$SKILL_NAME" -x "*.git*" "*.DS_Store" "*__pycache__*" "*.pyc"

if [ $? -eq 0 ]; then
    echo "Skill packaged successfully: $OUTPUT_FILE"
    echo "Size: $(du -h "$OUTPUT_FILE" | cut -f1)"
else
    echo "Error packaging skill"
    exit 1
fi