# Atlas Digital FTE - Bronze Tier

Welcome to your Atlas Digital FTE Bronze Tier installation! This system provides a local-first AI employee that monitors, processes, and manages your personal affairs through continuous monitoring and intelligent reasoning.

## Documentation

For comprehensive documentation, please refer to our documentation portal:

- [**Getting Started**](docs/index.md) - Complete overview and introduction
- [**Setup Guide**](docs/setup-guide.md) - Installation and configuration
- [**How to Use**](docs/how-to-use.md) - Detailed usage instructions
- [**Business Use Cases**](docs/business-use-cases.md) - Practical applications
- [**Components Overview**](docs/components.md) - Technical architecture
- [**Troubleshooting**](docs/troubleshooting.md) - Problem solving guide
- [**FAQ**](docs/faq.md) - Frequently asked questions

## Quick Start

### Prerequisites
- Python 3.13 or higher
- Pip package manager

### Installation
1. Clone or download this repository
2. Navigate to the AI_Employee_Vault directory
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Initial Setup
Run the validation script to ensure everything is properly configured:
```bash
python setup_bronze.py
```

## System Architecture

Atlas Digital FTE follows a modular architecture with these core components:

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

## Key Features

### File Processing
- Automatic detection of new files in `/Inbox/`
- Intelligent categorization of file types
- Creation of structured action items
- Comprehensive audit logging

### Task Management
- Automated plan generation with checkboxes
- Complexity and priority assessment
- Approval workflow management
- Progress tracking

### Monitoring & Reporting
- Real-time dashboard with system metrics
- Detailed logging of all actions
- Status tracking across all workflow stages
- Alert system for important events

### Security & Control
- Human-in-the-loop approval for all actions
- Comprehensive audit trails
- Local-only processing (Bronze tier)
- Configurable safety settings

## Command Reference

### Starting the System
```bash
# Continuous operation
python orchestrator.py --daemon

# Single execution
python orchestrator.py --once

# Simulation mode (no file movement)
python orchestrator.py --dry-run

# File system watcher only
python filesystem_watcher.py
```

### File Flow
```
/Inbox/ → /Needs_Action/ → /Plans/ → /Done/ (with logging throughout)
```

## Bronze Tier Limitations

- **Simulated Execution**: Actions are logged but not actually performed
- **Human Approval Required**: All actions require manual approval
- **Single File System Watcher**: Only monitors the `/Inbox/` directory
- **Local Storage Only**: No cloud synchronization
- **Manual Initiation**: Requires manual start of components

## Support and Resources

- **Documentation**: See the [docs/](docs/) directory for comprehensive guides
- **Logs**: Check `/Logs/` directory for daily log files
- **Configuration**: Review `config.json` for customization options
- **Validation**: Run `setup_bronze.py` to verify system health

For additional support, consult the documentation or refer to the `Company_Handbook.md` for operational procedures.

---

*Atlas Digital FTE - Bronze Tier v1.0*  
*Built for reliability, transparency, and safety*