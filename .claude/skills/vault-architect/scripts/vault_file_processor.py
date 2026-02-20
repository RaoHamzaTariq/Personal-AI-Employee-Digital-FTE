#!/usr/bin/env python3
"""
vault_file_processor.py
Python script to process vault files according to naming conventions and templates
"""

import os
import re
import json
import yaml
from datetime import datetime
from pathlib import Path
import argparse


def validate_filename(filename):
    """
    Validate filename against naming conventions
    Expected format: TYPE_YYYYMMDD_HHMMSS_ID.md
    """
    pattern = r'^([A-Z_]+)_(\d{8})_(\d{6})_(.+)\.md$'
    match = re.match(pattern, filename)

    if not match:
        return False, f"Filename '{filename}' does not match pattern: TYPE_YYYYMMDD_HHMMSS_ID.md"

    file_type, date_str, time_str, identifier = match.groups()

    # Validate date format
    try:
        datetime.strptime(date_str, '%Y%m%d')
    except ValueError:
        return False, f"Invalid date format in '{filename}': {date_str}"

    # Validate time format
    try:
        datetime.strptime(time_str, '%H%M%S')
    except ValueError:
        return False, f"Invalid time format in '{filename}': {time_str}"

    # Validate type prefix
    valid_types = [
        'EMAIL', 'LINKEDIN', 'WHATSAPP', 'PLAN', 'LOG', 'DRAFT',
        'APPROVAL', 'TASK', 'SKILL', 'PER_EMAIL', 'PER_MSG', 'PER_FILE',
        'BUS_EMAIL', 'BUS_LEAD', 'BUS_CONTENT'
    ]

    if file_type not in valid_types:
        return False, f"Invalid type prefix '{file_type}' in '{filename}'. Valid types: {', '.join(valid_types)}"

    return True, "Valid filename"


def create_template_file(filepath, template_type='generic'):
    """
    Create a new file with appropriate template based on type
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Define templates
    templates = {
        'email': {
            'filename': f'EMAIL_{timestamp}_NEW_EMAIL.md',
            'content': f'''---
id: EMAIL_{timestamp}_001
type: email
status: pending
priority: normal
domain: business
created: "{datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")}"
from: "sender@example.com"
to: "recipient@example.com"
subject: "Email subject"
action_required: "reply"
---
## Summary
Brief summary of email content and context

## Key Points
- Point 1
- Point 2
- Point 3

## Action Plan
1. Step 1
2. Step 2
3. Step 3

## Draft Response
[Draft response content here]
'''
        },
        'linkedin': {
            'filename': f'LINKEDIN_{timestamp}_NEW_POST.md',
            'content': f'''---
id: LINKEDIN_{timestamp}_001
type: linkedin
status: pending
priority: normal
domain: business
created: "{datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")}"
action_required: "post"
content_type: "thought-leadership"
target_audience: "business-professionals"
---
## Content Idea
[Description of the content idea]

## Draft Content
[LinkedIn post content here]

## Hashtags
#hashtag1 #hashtag2 #hashtag3

## Suggested Posting Time
[Best time to post based on engagement data]

## Expected Outcomes
- Engagement goal
- Connection goal
- Brand visibility goal
'''
        },
        'task': {
            'filename': f'TASK_{timestamp}_NEW_TASK.md',
            'content': f'''---
id: TASK_{timestamp}_001
type: task
status: pending
priority: normal
domain: business
created: "{datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")}"
updated: "{datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")}"
assigned_to: Atlas
tags: []
dependencies: []
related_to: []
estimated_time: 0
actual_time: 0
---
## Task Description
[Detailed description of the task]

## Acceptance Criteria
- [ ] Criterion 1
- [ ] Criterion 2
- [ ] Criterion 3

## Steps
1. Step 1
2. Step 2
3. Step 3

## Resources Needed
- Resource 1
- Resource 2

## Notes
[Any additional notes]
'''
        }
    }

    if template_type not in templates:
        template_type = 'task'  # default

    template = templates[template_type]

    # Create the file with the appropriate content
    with open(filepath / template['filename'], 'w', encoding='utf-8') as f:
        f.write(template['content'])

    return template['filename']


def scan_vault_for_issues(vault_path):
    """
    Scan the vault for potential issues with naming conventions, missing YAML frontmatter, etc.
    """
    issues = []

    for root, dirs, files in os.walk(vault_path):
        for file in files:
            if file.endswith('.md'):
                filepath = Path(root) / file

                # Check filename
                is_valid, message = validate_filename(file)
                if not is_valid:
                    issues.append({
                        'type': 'naming_convention',
                        'file': str(filepath),
                        'message': message
                    })

                # Check for YAML frontmatter
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()

                if not content.startswith('---'):
                    issues.append({
                        'type': 'missing_frontmatter',
                        'file': str(filepath),
                        'message': f"File '{file}' is missing YAML frontmatter"
                    })
                else:
                    # Try to parse the YAML frontmatter
                    try:
                        # Extract YAML frontmatter (between first --- and second ---)
                        parts = content.split('---', 2)
                        if len(parts) >= 3:
                            yaml_content = parts[1]
                            yaml_data = yaml.safe_load(yaml_content)

                            # Check for required fields
                            required_fields = ['id', 'type', 'status', 'priority', 'domain', 'created']
                            for field in required_fields:
                                if field not in yaml_data:
                                    issues.append({
                                        'type': 'missing_field',
                                        'file': str(filepath),
                                        'message': f"File '{file}' missing required field: {field}"
                                    })
                    except yaml.YAMLError as e:
                        issues.append({
                            'type': 'invalid_yaml',
                            'file': str(filepath),
                            'message': f"File '{file}' has invalid YAML frontmatter: {str(e)}"
                        })

    return issues


def main():
    parser = argparse.ArgumentParser(description='Process vault files according to naming conventions and templates')
    parser.add_argument('command', choices=['validate', 'create', 'scan'], help='Command to execute')
    parser.add_argument('--path', help='Path to vault or specific file')
    parser.add_argument('--type', default='task', help='Template type for create command')
    parser.add_argument('--output', help='Output directory for create command')

    args = parser.parse_args()

    if args.command == 'validate':
        if not args.path:
            print("Error: --path is required for validate command")
            return 1

        is_valid, message = validate_filename(Path(args.path).name)
        print(message)
        return 0 if is_valid else 1

    elif args.command == 'create':
        if not args.path:
            print("Error: --path is required for create command")
            return 1

        filepath = Path(args.path)
        if not filepath.exists():
            print(f"Error: Path does not exist: {filepath}")
            return 1

        filename = create_template_file(filepath, args.type)
        print(f"Created template file: {filename}")
        return 0

    elif args.command == 'scan':
        if not args.path:
            print("Error: --path is required for scan command")
            return 1

        issues = scan_vault_for_issues(args.path)

        if not issues:
            print("No issues found in the vault!")
        else:
            print(f"Found {len(issues)} issues:")
            for issue in issues:
                print(f"  - {issue['file']}: {issue['message']}")

        return len(issues)


if __name__ == "__main__":
    exit(main())