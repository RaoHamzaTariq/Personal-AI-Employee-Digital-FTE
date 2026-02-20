#!/usr/bin/env python3
"""
setup_watchers.py

Setup script for the watcher system - creates necessary directories,
configuration files, and initializes the watcher system.
"""

import os
import json
import yaml
from pathlib import Path
import argparse
from typing import Dict, Any


def create_directories():
    """Create necessary directories for the watcher system"""
    directories = [
        "Config",
        "Logs",
        "Inbox",
        "Needs_Action",
        "In_Progress",
        "Done",
        "Rejected",
        "Pending_Approval/Email",
        "Pending_Approval/LinkedIn",
        "Skills",
        "Scripts"
    ]

    for directory in directories:
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        print(f"Created directory: {path}")


def create_default_config():
    """Create a default configuration file"""
    config = {
        'watchers': {
            'filesystem': {
                'enabled': True,
                'path': './Inbox',
                'recursive': False,
                'interval': 5,  # seconds
                'file_types': ['.txt', '.pdf', '.docx', '.xlsx', '.png', '.jpg']
            },
            'gmail': {
                'enabled': False,  # Set to True when credentials are ready
                'query': 'is:unread is:important',
                'interval': 120,  # seconds
                'batch_size': 50,
                'credentials_path': './Config/gmail_credentials.json',
                'max_results': 100
            },
            'whatsapp': {
                'enabled': False,  # Requires manual setup
                'keywords': ['urgent', 'invoice', 'payment', 'asap'],
                'interval': 30,  # seconds
                'session_path': './Config/whatsapp_session',
                'headless': True
            },
            'linkedin': {
                'enabled': False,  # Requires manual setup
                'check_messages': True,
                'check_notifications': True,
                'check_connection_requests': False,
                'interval': 300,  # 5 minutes
                'session_path': './Config/linkedin_session'
            }
        },
        'rate_limiting': {
            'enabled': True,
            'strategy': 'token_bucket',
            'max_requests_per_minute': 60,
            'backoff_strategy': 'exponential',
            'max_backoff_seconds': 300,
            'token_bucket_capacity': 10,
            'token_refill_rate': 1,
            'retry_attempts': 3
        },
        'health_check': {
            'enabled': True,
            'interval': 60,
            'restart_on_failure': True,
            'max_restarts': 5,
            'memory_limit_mb': 500,
            'disk_space_limit_gb': 1,
            'cpu_threshold_percent': 80,
            'timeout_seconds': 30
        },
        'safety': {
            'dry_run': True,  # Set to False to enable actual actions
            'quiet_hours': {
                'enabled': True,
                'start_hour': 22,
                'end_hour': 7,
                'reduce_frequency': True,
                'quiet_interval_multiplier': 3
            },
            'max_items_per_check': 10,
            'max_processing_time_minutes': 10,
            'session_timeout_hours': 24
        },
        'logging': {
            'level': 'INFO',
            'format': 'json',
            'max_file_size_mb': 10,
            'backup_count': 5,
            'log_sensitive_data': False
        },
        'state_management': {
            'persist_interval': 30,
            'checkpoint_enabled': True,
            'checkpoint_frequency': 100,
            'state_ttl_days': 30,
            'cleanup_on_start': True
        }
    }

    config_path = Path("Config/watchers.yaml")
    with open(config_path, 'w') as f:
        yaml.dump(config, f, default_flow_style=False, indent=2)

    print(f"Created default configuration at: {config_path}")


def create_gmail_credentials_template():
    """Create a template for Gmail credentials"""
    credentials_template = {
        "installed": {
            "client_id": "YOUR_CLIENT_ID",
            "project_id": "YOUR_PROJECT_ID",
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "client_secret": "YOUR_CLIENT_SECRET",
            "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"]
        }
    }

    credentials_path = Path("Config/gmail_credentials.json")
    if not credentials_path.exists():
        with open(credentials_path, 'w') as f:
            json.dump(credentials_template, f, indent=2)

        print(f"Created Gmail credentials template at: {credentials_path}")
        print("Please follow these steps to set up Gmail API:")
        print("1. Go to https://console.cloud.google.com/")
        print("2. Create a new project or select an existing one")
        print("3. Enable the Gmail API")
        print("4. Create credentials (OAuth 2.0 Client ID) for Desktop application")
        print("5. Download the credentials and update the template file")
        print("6. Change 'gmail.enabled' to true in Config/watchers.yaml")
    else:
        print(f"Credentials file already exists: {credentials_path}")


def create_company_handbook():
    """Create a basic company handbook for the digital FTE"""
    handbook_content = """# Company Handbook for Atlas Digital FTE

## Mission
Proactively manage personal affairs and business operations through multi-source monitoring, intelligent reasoning, and safe external action execution.

## Core Principles
- Safety-First: All external actions require approval
- Proactive: Monitor multiple channels 24/7
- Context-Aware: Understand personal vs. business domains
- Efficient: Minimize human cognitive load

## Action Approval Process
1. Watchers detect relevant items
2. Items are classified by domain (personal/business)
3. Draft actions are created in Pending_Approval/
4. Human reviews and approves moves to Approved/
5. Actions are executed with full logging

## Safety Rules
- Never exceed API rate limits
- Always request approval before external actions
- Encrypt all session data
- Respect quiet hours (10 PM - 7 AM)

## Supported Actions
- File processing and analysis
- Email drafting and sending (with approval)
- LinkedIn content creation (with approval)
- Task planning and organization
"""

    handbook_path = Path("Company_Handbook.md")
    with open(handbook_path, 'w') as f:
        f.write(handbook_content)

    print(f"Created company handbook at: {handbook_path}")


def create_dashboard():
    """Create a basic dashboard template"""
    dashboard_content = """# Atlas Digital FTE Dashboard

**Status:** Active | **Last Updated:** {timestamp} | **Current Tier:** Bronze

## System Status
- File Watcher: [Operational] | Last Check: {last_check}
- Task Processor: [Operational] | Queue: 0 items
- Log System: [Operational] | Last Entry: {log_entry}

## Current Tasks
### Needs Attention (0)
- None

### In Progress (0)
- None

### Completed Today (0)
- None

## System Statistics
- Total Actions Processed: 0
- Success Rate: 100%
- Active Watchers: 1 (File System)
- Average Processing Time: N/A

## Quick Actions
1. [Create New Task]
2. [View System Logs]
3. [Check Company Handbook]
4. [Update Skills]

## Notes
- Bronze tier: File system monitoring only
- No external actions performed
- All processing is simulated
"""

    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    dashboard_content = dashboard_content.format(
        timestamp=timestamp,
        last_check=timestamp,
        log_entry=timestamp
    )

    dashboard_path = Path("Dashboard.md")
    with open(dashboard_path, 'w') as f:
        f.write(dashboard_content)

    print(f"Created dashboard template at: {dashboard_path}")


def create_readme():
    """Create a README file with setup instructions"""
    readme_content = """# Atlas Digital FTE - Watcher System

## Setup

1. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the setup script:
   ```bash
   python Scripts/setup_watchers.py
   ```

3. Configure your watchers in `Config/watchers.yaml`:
   - Set `dry_run: False` to enable actual actions
   - Enable desired watcher types
   - Configure credentials for Gmail/WhatsApp/LinkedIn

4. Start the watcher orchestrator:
   ```bash
   python Scripts/watcher_orchestrator.py
   ```

## Available Scripts

- `setup_watchers.py` - Initialize directory structure and config
- `watcher_orchestrator.py` - Main watcher controller
- `watcher_health_monitor.py` - Monitor watcher status
- `start_watchers.sh` - Simple startup script

## Configuration

Edit `Config/watchers.yaml` to customize:
- Enable/disable specific watchers
- Set polling intervals
- Configure rate limits
- Adjust safety parameters

## Safety Features

- All external actions require approval (stored in Pending_Approval/)
- Rate limiting to respect API quotas
- Circuit breakers for failed services
- Quiet hours to respect your schedule
- Dry-run mode for safe testing
"""

    readme_path = Path("README.md")
    with open(readme_path, 'w') as f:
        f.write(readme_content)

    print(f"Created README with setup instructions at: {readme_path}")


def create_requirements_txt():
    """Create requirements.txt file"""
    requirements = [
        "pyyaml",
        "psutil",
        "google-api-python-client",
        "google-auth-oauthlib",
        "google-auth-httplib2",
        "watchdog",
        "playwright",
        "requests",
        "beautifulsoup4"
    ]

    requirements_path = Path("requirements.txt")
    with open(requirements_path, 'w') as f:
        f.write('\n'.join(requirements))

    print(f"Created requirements file at: {requirements_path}")


def create_startup_script():
    """Create a simple startup script"""
    startup_script = """#!/bin/bash
# start_watchers.sh
# Simple script to start the watcher system

echo "Starting Atlas Digital FTE Watcher System..."

# Create necessary directories if they don't exist
python Scripts/setup_watchers.py

# Start the orchestrator
python Scripts/watcher_orchestrator.py --config Config/watchers.yaml

echo "Watcher system stopped."
"""

    script_path = Path("Scripts/start_watchers.sh")
    with open(script_path, 'w') as f:
        f.write(startup_script)

    # Make it executable on Unix systems
    os.chmod(script_path, 0o755)

    print(f"Created startup script at: {script_path}")


def main():
    parser = argparse.ArgumentParser(description='Setup script for Atlas Digital FTE watcher system')
    parser.add_argument('--skip-gmail', action='store_true',
                       help='Skip creating Gmail credentials template')
    parser.add_argument('--dry-run', action='store_true',
                       help='Run setup in dry-run mode (show what would be created)')

    args = parser.parse_args()

    print("Setting up Atlas Digital FTE Watcher System...")
    print("="*50)

    create_directories()
    create_default_config()
    create_company_handbook()
    create_dashboard()
    create_readme()
    create_requirements_txt()
    create_startup_script()

    if not args.skip_gmail:
        create_gmail_credentials_template()

    print("="*50)
    print("Setup complete! Next steps:")
    print("1. Review Config/watchers.yaml and enable desired watchers")
    print("2. Set up credentials for services you want to use")
    print("3. Run: pip install -r requirements.txt")
    print("4. Run: python Scripts/start_watchers.sh")


if __name__ == "__main__":
    main()