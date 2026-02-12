# Atlas Digital FTE - Bronze Tier Documentation

## Table of Contents
- [Overview](#overview)
- [Business Use Cases](#business-use-cases)
- [Technical Architecture](#technical-architecture)
- [Setup Guide](#setup-guide)
- [How to Use](#how-to-use)
- [Components Overview](#components-overview)
- [Troubleshooting](#troubleshooting)
- [FAQ](#faq)

## Overview

Atlas Digital FTE is a local-first AI employee that monitors, processes, and manages personal affairs through continuous monitoring and intelligent reasoning. The Bronze Tier implementation provides a foundational system that operates with human oversight, ensuring safety and transparency in all operations.

### Key Features
- **Continuous Monitoring**: File system watcher monitors inbox for new files
- **Intelligent Processing**: Analyzes and categorizes different file types
- **Structured Planning**: Creates detailed plans for processing tasks
- **Status Tracking**: Real-time dashboard updates
- **Audit Trail**: Comprehensive logging of all actions
- **Human Oversight**: All actions require approval in Bronze tier

## Business Use Cases

### Personal Document Management
- Process invoices and receipts automatically
- Organize and categorize personal documents
- Track important deadlines and renewals

### Small Business Operations
- Manage vendor contracts and agreements
- Process customer inquiries and orders
- Handle routine administrative tasks

### Project Management
- Track project deliverables and deadlines
- Organize project documents and communications
- Generate status reports automatically

### Personal Finance
- Monitor bank statements and transactions
- Process expense receipts and categorize expenses
- Track budget adherence and spending patterns

## Technical Architecture

### System Components
```
┌─────────────┐    ┌──────────────────┐    ┌──────────────────┐
│   User      │    │  File System     │    │  /Needs_Action/  │
│             │───▶│  Watcher        │───▶│  (Action Items)   │
│  Drops      │    │                 │    │                  │
│  File      │    │  Monitors       │    │  Created         │
│  in /Inbox/ │    │  /Inbox/        │    │  from Files      │
└─────────────┘    └──────────────────┘    └──────────────────┘
                           │                          │
                           ▼                          ▼
                    ┌──────────────────┐    ┌──────────────────┐
                    │  Orchestrator    │◀───│  Task Planner    │
                    │                  │    │                  │
                    │  Coordinates     │    │  Analyzes &      │
                    │  All Components  │    │  Creates Plans   │
                    │                  │    │                  │
                    └──────────────────┘    └──────────────────┘
                           │                          │
                           ▼                          ▼
                    ┌──────────────────┐    ┌──────────────────┐
                    │  /Plans/         │    │  Dashboard.md    │
                    │  (Structured     │───▶│  (Status &       │
                    │  Plans)          │    │  Metrics)       │
                    └──────────────────┘    └──────────────────┘
                           │
                           ▼
                    ┌──────────────────┐
                    │  /Done/          │
                    │  (Processed      │
                    │  Items)          │
                    └──────────────────┘
```

### Core Components
- **FileSystemWatcher**: Monitors the Inbox directory for new files
- **TaskPlanner**: Analyzes files and creates structured plans
- **Orchestrator**: Coordinates all components and manages workflow
- **RalphLoop**: Ensures continuous processing until tasks are complete
- **Dashboard**: Provides real-time status updates
- **AuditLogger**: Maintains comprehensive logs of all actions

## Setup Guide

### Prerequisites
- Python 3.13 or higher
- Pip package manager

### Installation Steps
1. Clone or download this repository
2. Navigate to the AI_Employee_Vault directory
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Initial Configuration
1. Run the validation script to ensure everything is properly configured:
   ```bash
   python setup_bronze.py
   ```

2. Verify all components are working:
   - Check that all required directories exist
   - Verify configuration files are valid
   - Test file processing with sample files

### Directory Structure
```
AI_Employee_Vault/
├── Inbox/              # Drop zone for new files
├── Needs_Action/       # Action items created by watcher
├── Plans/              # Structured plans created by task planner
├── Done/               # Completed items
├── Logs/               # Audit logs and system logs
├── Rejected/           # Rejected items
├── Processing/         # Temporary processing location
├── Samples/            # Sample files for testing
├── Skills/             # Individual skill definitions
├── config.json         # System configuration
├── Dashboard.md        # Real-time status dashboard
├── Company_Handbook.md # Rules and procedures
├── SKILL.md            # High-level skills definition
├── filesystem_watcher.py
├── task_planner.py
├── orchestrator.py
├── ralph_orchestrator.py
├── ralph_loop.bat/.sh
├── setup_bronze.py
└── README_BRONZE.md
```

## How to Use

### Starting the System

#### Option 1: Manual Startup (Recommended for testing)
1. Open a terminal/command prompt in the AI_Employee_Vault directory
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the file system watcher in one terminal:
   ```bash
   python filesystem_watcher.py
   ```
4. In another terminal, start the orchestrator:
   ```bash
   python orchestrator.py --daemon
   ```

#### Option 2: Automated Startup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the orchestrator which will coordinate all components:
   ```bash
   python orchestrator.py --daemon
   ```

#### Option 3: Single Execution Test
To test the system with a single execution cycle:
```bash
python orchestrator.py --once
```

#### Option 4: Simulation Mode
To run without moving files (simulation):
```bash
python orchestrator.py --dry-run
```

### Processing Files

1. **Drop a file** in the `/Inbox/` directory
2. **Wait for detection** - The file system watcher will detect the file within seconds
3. **Check `/Needs_Action/`** - An action item will be created with YAML frontmatter
4. **Review the action item** - Check the generated details and suggested actions
5. **Optionally approve** - For Bronze tier, human approval may be required
6. **Check `/Plans/`** - A structured plan will be created
7. **Monitor `/Dashboard.md`** - Status will be updated automatically

### Monitoring and Management

#### Dashboard
- Check `Dashboard.md` for real-time status
- Monitor open items, in-progress tasks, and completed items
- Review system metrics and folder status

#### Logs
- Check `/Logs/` directory for daily log files
- Review JSON logs for detailed action tracking
- Monitor system logs for error messages

#### Manual Intervention
- Move files between directories as needed
- Update plan statuses manually if required
- Adjust dashboard metrics if necessary

## Components Overview

### File System Watcher
- **Purpose**: Monitors the Inbox directory for new files
- **Triggers**: File creation, modification, or movement
- **Actions**: Creates action items in Needs_Action, moves original files to Processing
- **Configuration**: Controlled via config.json settings

### Task Planner
- **Skills**: FileAnalysis, TaskPlanning, StatusReporting, AuditLogging
- **Function**: Analyzes files and creates structured plans
- **Output**: Detailed markdown plans with checkboxes and timelines
- **Integration**: Works with orchestrator and dashboard

### Orchestrator
- **Role**: Central coordinator for all components
- **Modes**: Daemon (continuous), Once (single execution), Dry-run (simulation)
- **Responsibilities**: Manages workflow, processes items, updates dashboard
- **Safety**: Includes Bronze tier limitations and approval requirements

### Dashboard
- **Format**: Markdown file with YAML frontmatter
- **Content**: Real-time status, metrics, and system health
- **Updates**: Automatic updates during processing cycles
- **Visibility**: Provides clear status overview

## Troubleshooting

### Common Issues

#### File System Watcher Not Detecting Files
- **Symptom**: Files placed in Inbox are ignored
- **Solution**: Ensure the watcher script is running
- **Check**: Verify file permissions and directory access
- **Logs**: Review watcher logs in `/Logs/`

#### Orchestrator Not Processing Items
- **Symptom**: Items remain in Needs_Action without processing
- **Solution**: Check that orchestrator is running
- **Check**: Verify task_planner.py is accessible
- **Logs**: Review orchestrator logs for errors

#### Dashboard Not Updating
- **Symptom**: Dashboard shows stale information
- **Solution**: Run orchestrator with `--once` to force update
- **Check**: Verify task_planner.update_dashboard() function
- **Permissions**: Ensure Dashboard.md is writable

#### Missing Dependencies
- **Symptom**: Import errors when running scripts
- **Solution**: Run `pip install -r requirements.txt`
- **Check**: Verify Python version compatibility

### Diagnostic Commands

#### Run System Validation
```bash
python setup_bronze.py
```

#### Test Single Execution
```bash
python orchestrator.py --once
```

#### Check Configuration
```bash
python -c "import json; print(json.load(open('config.json')))"
```

## FAQ

### General Questions

**Q: What is the Atlas Digital FTE?**
A: Atlas is a local-first AI employee that automates personal and business tasks through continuous monitoring and intelligent processing, with human oversight for safety.

**Q: Why is it called Bronze Tier?**
A: The Bronze Tier represents the foundational implementation with human oversight. Future tiers (Silver, Gold, Platinum) will add more autonomous capabilities.

**Q: Is my data secure?**
A: Yes, all processing happens locally on your machine. No data is sent to external servers in Bronze tier.

### Technical Questions

**Q: What file types are supported?**
A: The system handles Documents (PDF, DOCX, TXT), Images (JPG, PNG), Spreadsheets (CSV, XLSX), Archives (ZIP), and other file types.

**Q: How do I customize the processing rules?**
A: Modify the Company_Handbook.md to adjust rules and procedures, or update the skill definitions in the Skills/ directory.

**Q: Can I extend the functionality?**
A: Yes, the system is designed to be extensible. You can add new skills, modify processing rules, and extend the orchestrator.

### Operational Questions

**Q: How often does the system check for new files?**
A: The file system watcher responds immediately to file system events. The orchestrator runs processing cycles every 60 seconds by default.

**Q: What happens to my original files?**
A: Original files are moved to the Processing directory and eventually to the Done directory after processing, preserving them throughout the workflow.

**Q: How do I know if something went wrong?**
A: Check the log files in `/Logs/` and monitor the Dashboard.md for error alerts.

---

*Documentation Version: 1.0*  
*Last Updated: February 2026*