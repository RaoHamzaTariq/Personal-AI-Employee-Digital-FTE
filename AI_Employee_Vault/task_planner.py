"""
Task Planner Module - Reasoning Engine for Atlas (Bronze Tier)

This module provides functions for processing action items from /Needs_Action/:
- Analyzing files and suggesting processing actions
- Creating structured plans in /Plans/
- Updating the dashboard with current metrics
- Logging all actions in JSON format
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Union
import re
from dateutil import parser


def analyze_file(file_path: Union[str, Path]) -> Dict:
    """
    Analyze an action_item markdown file and suggest processing actions.
    
    Args:
        file_path: Path to the action_item markdown file
        
    Returns:
        Dictionary containing analysis results with confidence score
    """
    try:
        file_path = Path(file_path)
        
        # Read the action_item markdown file
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract YAML frontmatter if present
        yaml_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
        yaml_data = {}
        if yaml_match:
            yaml_str = yaml_match.group(1)
            # Simple YAML parsing (for basic key-value pairs)
            for line in yaml_str.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    yaml_data[key.strip()] = value.strip().strip('"\'')
        
        # Get file metadata from YAML or derive from filename
        file_name = yaml_data.get('file_name', file_path.stem)
        file_type = yaml_data.get('file_type', file_path.suffix.lower())
        
        # Determine file type category
        category = categorize_file(file_type)
        
        # Suggest processing actions based on category
        suggested_actions = suggest_actions_by_category(category, file_name)
        
        # Calculate confidence score (based on how well we can identify the file type)
        confidence = calculate_confidence(category, file_type)
        
        analysis_result = {
            'file_path': str(file_path),
            'file_name': file_name,
            'file_type': file_type,
            'category': category,
            'suggested_actions': suggested_actions,
            'confidence_score': confidence,
            'analysis_timestamp': datetime.now().isoformat()
        }
        
        return analysis_result
    
    except Exception as e:
        log_action(
            action_type="analyze_file_error",
            target=str(file_path),
            result="failure",
            details={"error": str(e)}
        )
        raise


def categorize_file(file_type: str) -> str:
    """
    Categorize a file based on its extension.
    
    Args:
        file_type: File extension (e.g., '.pdf', '.jpg')
        
    Returns:
        Category string (Document, Image, Spreadsheet, Archive, Unknown)
    """
    file_type = file_type.lower()
    
    document_types = ['.txt', '.doc', '.docx', '.pdf', '.rtf', '.odt', '.md', '.html', '.htm']
    image_types = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.tiff', '.tif']
    spreadsheet_types = ['.xls', '.xlsx', '.csv', '.ods', '.tsv']
    archive_types = ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz']
    
    if file_type in document_types:
        return 'Document'
    elif file_type in image_types:
        return 'Image'
    elif file_type in spreadsheet_types:
        return 'Spreadsheet'
    elif file_type in archive_types:
        return 'Archive'
    else:
        return 'Unknown'


def suggest_actions_by_category(category: str, file_name: str) -> List[str]:
    """
    Suggest processing actions based on file category.
    
    Args:
        category: File category (Document, Image, Spreadsheet, Archive, Unknown)
        file_name: Name of the file
        
    Returns:
        List of suggested actions
    """
    suggestions = []
    
    if category == 'Document':
        suggestions = [
            f'Summarize content of {file_name}',
            f'Extract tasks from {file_name}',
            f'Archive {file_name} after processing',
            f'Determine if {file_name} requires human review'
        ]
    elif category == 'Image':
        suggestions = [
            f'OCR text extraction from {file_name}',
            f'Compress {file_name} if too large',
            f'Organize {file_name} by date',
            f'Check if {file_name} contains sensitive information'
        ]
    elif category == 'Spreadsheet':
        suggestions = [
            f'Validate data in {file_name}',
            f'Summarize key metrics from {file_name}',
            f'Import {file_name} data to accounting system (future)',
            f'Check for anomalies in {file_name}'
        ]
    elif category == 'Archive':
        suggestions = [
            f'Extract contents of {file_name}',
            f'Scan extracted files for viruses',
            f'Process extracted files individually',
            f'Determine if {file_name} contains sensitive data'
        ]
    else:  # Unknown
        suggestions = [
            f'Identify file type of {file_name}',
            f'Determine appropriate processing method for {file_name}',
            f'Check if {file_name} is safe to process',
            f'Require human review for {file_name}'
        ]
    
    return suggestions


def calculate_confidence(category: str, file_type: str) -> float:
    """
    Calculate confidence score for file analysis.
    
    Args:
        category: Determined file category
        file_type: File extension
        
    Returns:
        Confidence score between 0.0 and 1.0
    """
    if category == 'Unknown':
        return 0.3  # Low confidence for unknown files
    elif file_type in ['.pdf', '.docx', '.xlsx', '.jpg', '.png']:
        return 0.9  # High confidence for common types
    else:
        return 0.7  # Medium confidence for other known types


def create_plan(action_item_path: Union[str, Path], analysis: Dict) -> Path:
    """
    Create a structured plan in /Plans/ based on analysis.
    
    Args:
        action_item_path: Path to the original action_item
        analysis: Analysis dictionary from analyze_file
        
    Returns:
        Path to the created plan file
    """
    try:
        action_item_path = Path(action_item_path)
        
        # Generate filename with timestamp and ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        item_id = analysis.get('file_name', 'unknown').replace('.', '_')
        plan_filename = f"PLAN_{timestamp}_{item_id}.md"
        
        # Define the plans directory
        plans_dir = Path(__file__).parent / "Plans"
        plans_dir.mkdir(exist_ok=True)
        
        plan_path = plans_dir / plan_filename
        
        # Determine complexity based on file type and analysis
        complexity = determine_complexity(analysis['category'], analysis['confidence_score'])
        
        # Estimate time based on complexity
        estimated_minutes = estimate_time(complexity)
        
        # Determine if approval is required
        approval_required = needs_approval(analysis['category'], analysis['confidence_score'])
        
        # Create YAML frontmatter
        yaml_frontmatter = f"""---
type: plan
created: "{datetime.now().isoformat()}Z"
related_item: "{str(action_item_path)}"
status: pending_approval
complexity: {complexity}
estimated_time: {estimated_minutes}
author: Atlas
bronze_tier: true
---

"""
        
        # Create the plan content
        plan_content = f"""{yaml_frontmatter}

# Plan: Process {analysis['file_name']}

## Objective
Process the file `{analysis['file_name']}` according to its category ({analysis['category']}) and suggested actions.

## Analysis
- **File Name:** {analysis['file_name']}
- **File Type:** {analysis['file_type']}
- **Category:** {analysis['category']}
- **Confidence Score:** {analysis['confidence_score']:.2f}
- **Analysis Time:** {analysis['analysis_timestamp']}

### Suggested Actions
"""
        
        for i, action in enumerate(analysis['suggested_actions'], 1):
            plan_content += f"- [ ] {action}\n"
        
        plan_content += f"""

## Steps
- [ ] Review original action item in {action_item_path}
- [ ] Perform suggested actions based on category
- [ ] Validate results of processing
- [ ] Move processed files to appropriate location
- [ ] Update dashboard with completion status

## Approval Required
- **Required:** {'Yes' if approval_required else 'No'}
- **Reasoning:** {'Low confidence in file type' if analysis['confidence_score'] < 0.7 else 'Standard procedure for this file type'}

## Execution Notes
- This is a Bronze Tier operation (simulated execution only)
- All actions will be logged but not executed externally
- Human approval required before any real action
- Maintain original files in case of errors

---
*Created by Atlas Task Planner on {datetime.now().isoformat()}Z*
"""
        
        # Write the plan file
        with open(plan_path, 'w', encoding='utf-8') as f:
            f.write(plan_content)
        
        # Log the action
        log_action(
            action_type="create_plan",
            target=str(plan_path),
            result="success",
            details={
                "related_item": str(action_item_path),
                "complexity": complexity,
                "category": analysis['category']
            }
        )
        
        return plan_path
    
    except Exception as e:
        log_action(
            action_type="create_plan_error",
            target=str(action_item_path),
            result="failure",
            details={"error": str(e)}
        )
        raise


def determine_complexity(category: str, confidence: float) -> str:
    """
    Determine complexity level based on file category and confidence.
    
    Args:
        category: File category
        confidence: Confidence score
        
    Returns:
        Complexity level (simple, medium, complex)
    """
    if confidence < 0.5:
        return 'complex'  # Uncertain files require more work
    elif category in ['Document', 'Image']:
        return 'simple'  # Common categories with defined processes
    elif category == 'Spreadsheet':
        return 'medium'  # May require data validation
    elif category == 'Archive':
        return 'medium'  # Extraction and scanning required
    else:
        return 'complex'  # Unknown categories require investigation


def estimate_time(complexity: str) -> int:
    """
    Estimate processing time based on complexity.
    
    Args:
        complexity: Complexity level (simple, medium, complex)
        
    Returns:
        Estimated time in minutes
    """
    time_mapping = {
        'simple': 10,
        'medium': 30,
        'complex': 60
    }
    return time_mapping.get(complexity, 30)


def needs_approval(category: str, confidence: float) -> bool:
    """
    Determine if human approval is needed based on category and confidence.
    
    Args:
        category: File category
        confidence: Confidence score
        
    Returns:
        Boolean indicating if approval is required
    """
    # Always require approval for low confidence or unknown files
    if confidence < 0.7 or category == 'Unknown':
        return True
    
    # Require approval for certain categories
    approval_categories = ['Archive', 'Document']  # Could be extended
    return category in approval_categories


def update_dashboard() -> None:
    """
    Update Dashboard.md with current metrics from all folders.
    """
    try:
        # Define vault directories
        vault_root = Path(__file__).parent
        inbox_dir = vault_root / "Inbox"
        needs_action_dir = vault_root / "Needs_Action"
        plans_dir = vault_root / "Plans"
        done_dir = vault_root / "Done"
        logs_dir = vault_root / "Logs"
        rejected_dir = vault_root / "Rejected"
        
        # Count items in each directory
        inbox_count = len(list(inbox_dir.glob("*"))) if inbox_dir.exists() else 0
        needs_action_count = len(list(needs_action_dir.glob("*"))) if needs_action_dir.exists() else 0
        plans_count = len(list(plans_dir.glob("PLAN_*"))) if plans_dir.exists() else 0
        done_count = len(list(done_dir.glob("*"))) if done_dir.exists() else 0
        logs_count = len(list(logs_dir.glob("*.json"))) if logs_dir.exists() else 0
        rejected_count = len(list(rejected_dir.glob("*"))) if rejected_dir.exists() else 0
        
        # Count completed items for today
        today = datetime.now().date()
        done_today_count = 0
        if done_dir.exists():
            for file in done_dir.iterdir():
                if file.is_file():
                    # Check if file was created today (approximate)
                    file_date = datetime.fromtimestamp(file.stat().st_mtime).date()
                    if file_date == today:
                        done_today_count += 1
        
        # Read existing dashboard content to preserve other sections
        dashboard_path = vault_root / "Dashboard.md"
        
        if dashboard_path.exists():
            with open(dashboard_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Update the specific sections
            content = update_section(content, r'## 📥 Open Items \(Needs Action\)\n- \*\*Count:\*\* \d+', f'## 📥 Open Items (Needs Action)\n- **Count:** {needs_action_count}')
            content = update_section(content, r'## 🔄 In Progress\n- \*\*Count:\*\* \d+', f'## 🔄 In Progress\n- **Count:** {plans_count}')
            content = update_section(content, r'## ✅ Completed Today\n- \*\*Count:\*\* \d+', f'## ✅ Completed Today\n- **Count:** {done_today_count}')
            content = update_section(content, r'## 📊 System Metrics\n- \*\*Total Processed:\*\* \d+', f'## 📊 System Metrics\n- **Total Processed:** {done_count}')
            content = update_section(content, r'- \*\*Active Plans:\*\* \d+', f'- **Active Plans:** {plans_count}')
            content = update_section(content, r'- \*\*Log Files:\*\* \d+', f'- **Log Files:** {logs_count}')
            content = update_section(content, r'- \*\*Rejected Items:\*\* \d+', f'- **Rejected Items:** {rejected_count}')
            content = update_section(content, r'- \*\*Inbox:\*\* \d+ files', f'- **Inbox:** {inbox_count} files')
            content = update_section(content, r'- \*\*Needs_Action:\*\* \d+ files', f'- **Needs_Action:** {needs_action_count} files')
            content = update_section(content, r'- \*\*Plans:\*\* \d+ files', f'- **Plans:** {plans_count} files')
            content = update_section(content, r'- \*\*Done:\*\* \d+ files', f'- **Done:** {done_count} files')
            content = update_section(content, r'- \*\*Logs:\*\* \d+ files', f'- **Logs:** {logs_count} files')
            content = update_section(content, r'- \*\*Rejected:\*\* \d+ files', f'- **Rejected:** {rejected_count} files')
            
            # Update the last updated timestamp
            content = update_section(content, r'## ⚙️ Current Status\n- \*\*System Health:\*\* .+\n- \*\*Last Update:\*\* [^\n]+', 
                                   f'## ⚙️ Current Status\n- **System Health:** Operational\n- **Last Update:** {datetime.now().isoformat()}Z')
            
            # Update the last updated timestamp at the bottom
            content = update_section(content, r'\n---\n\*Last updated: [^\*]+\*', 
                                   f'\n---\n*Last updated: {datetime.now().isoformat()}Z*')
        else:
            # Create a new dashboard if it doesn't exist
            content = f"""---
title: "Atlas - Bronze Tier Status Dashboard"
created: "{datetime.now().isoformat()}Z"
updated: "{datetime.now().isoformat()}Z"
status: "active"
type: "dashboard"
---

# 🤖 Atlas - Bronze Tier Status Dashboard

## ⚙️ Current Status
- **System Health:** Operational
- **Last Update:** {datetime.now().isoformat()}Z
- **Uptime:** Initializing
- **Version:** Bronze Tier v1.0.0
- **Mode:** DEV_MODE (Simulated Actions)

## 📥 Open Items (Needs Action)
- **Count:** {needs_action_count}
- **Items:** {get_recent_items(needs_action_dir, 5)}

## 🔄 In Progress
- **Count:** {plans_count}
- **Items:** {get_recent_items(plans_dir, 5)}

## ✅ Completed Today
- **Count:** {done_today_count}
- **Items:** {get_recent_items(done_dir, 5, today_only=True)}

## 📊 System Metrics
- **Total Processed:** {done_count} items
- **Active Plans:** {plans_count}
- **Pending Approvals:** {plans_count}  # All plans require approval in Bronze tier
- **Log Files:** {logs_count}
- **Rejected Items:** {rejected_count}

## 📁 Folder Status
- **Inbox:** {inbox_count} files
- **Needs_Action:** {needs_action_count} files
- **Plans:** {plans_count} files
- **Done:** {done_count} files
- **Logs:** {logs_count} files
- **Rejected:** {rejected_count} files

## 🚨 Alerts
- No active alerts

---
*Last updated: {datetime.now().isoformat()}Z*
"""
        
        # Write the updated dashboard
        with open(dashboard_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # Log the action
        log_action(
            action_type="update_dashboard",
            target=str(dashboard_path),
            result="success",
            details={
                "open_items": needs_action_count,
                "in_progress": plans_count,
                "completed_today": done_today_count,
                "total_processed": done_count
            }
        )
    
    except Exception as e:
        log_action(
            action_type="update_dashboard_error",
            target="Dashboard.md",
            result="failure",
            details={"error": str(e)}
        )
        raise


def update_section(content: str, pattern: str, replacement: str) -> str:
    """
    Update a section in markdown content using regex.
    
    Args:
        content: Original markdown content
        pattern: Regex pattern to match the section
        replacement: New content to replace the matched section
        
    Returns:
        Updated content
    """
    import re
    return re.sub(pattern, replacement, content, flags=re.MULTILINE | re.DOTALL)


def get_recent_items(directory: Path, count: int, today_only: bool = False) -> str:
    """
    Get a list of recent items from a directory.
    
    Args:
        directory: Directory to check
        count: Number of items to return
        today_only: Whether to only return items from today
        
    Returns:
        String representation of recent items
    """
    if not directory.exists():
        return "None at this time"
    
    items = []
    today = datetime.now().date()
    
    for item in directory.iterdir():
        if item.is_file():
            if today_only:
                item_date = datetime.fromtimestamp(item.stat().st_mtime).date()
                if item_date != today:
                    continue
            items.append(item.name)
    
    # Sort by modification time (most recent first)
    items.sort(key=lambda x: (directory / x).stat().st_mtime, reverse=True)
    
    if not items:
        return "None at this time"
    
    # Return first 'count' items
    recent_items = items[:count]
    if len(items) > count:
        recent_items.append(f"... and {len(items) - count} more")
    
    return ", ".join(recent_items)


def log_action(action_type: str, target: str, result: str, details: Optional[Dict] = None) -> None:
    """
    Log an action to the daily JSON log file.
    
    Args:
        action_type: Type of action (create_plan, update_dashboard, etc.)
        target: Target of the action (filename, etc.)
        result: Result of the action (success, failure)
        details: Additional details about the action
    """
    try:
        # Define logs directory
        logs_dir = Path(__file__).parent / "Logs"
        logs_dir.mkdir(exist_ok=True)
        
        # Create today's log filename
        today = datetime.now().strftime("%Y-%m-%d")
        log_filename = f"{today}.json"
        log_path = logs_dir / log_filename
        
        # Create log entry
        log_entry = {
            "timestamp": datetime.now().isoformat() + "Z",
            "action_type": action_type,
            "actor": "Atlas",
            "target": target,
            "result": result,
            "details": details or {}
        }
        
        # Read existing log file if it exists
        log_entries = []
        if log_path.exists():
            with open(log_path, 'r', encoding='utf-8') as f:
                try:
                    log_entries = json.load(f)
                    if not isinstance(log_entries, list):
                        log_entries = []
                except json.JSONDecodeError:
                    log_entries = []
        
        # Add new entry
        log_entries.append(log_entry)
        
        # Write back to file
        with open(log_path, 'w', encoding='utf-8') as f:
            json.dump(log_entries, f, indent=2)
    
    except Exception as e:
        # If logging fails, at least print the error
        print(f"Failed to log action: {str(e)}")
        print(f"Action details: {action_type} on {target}, result: {result}")


# For testing purposes
if __name__ == "__main__":
    print("Task Planner module loaded successfully.")
    print("Functions available:")
    print("- analyze_file(file_path)")
    print("- create_plan(action_item_path, analysis)")
    print("- update_dashboard()")
    print("- log_action(action_type, target, result, details)")