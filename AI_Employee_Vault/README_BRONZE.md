# Atlas Digital FTE - Bronze Tier

Welcome to your Atlas Digital FTE Bronze Tier installation! This system provides a local-first AI employee that monitors, processes, and manages your personal affairs through continuous monitoring and intelligent reasoning.

## Quick Start Guide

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

## How to Run Each Component

### 1. File System Watcher
Monitors the `/Inbox/` directory for new files and creates action items:

```bash
python filesystem_watcher.py
```

### 2. Orchestrator (Primary Controller)
Runs the main coordination loop that processes action items:

```bash
# Run continuously (daemon mode)
python orchestrator.py --daemon

# Run once and exit
python orchestrator.py --once

# Run simulation without moving files
python orchestrator.py --dry-run
```

### 3. Ralph Orchestrator
Keeps the system working until tasks are complete:

```bash
python ralph_orchestrator.py
```

## Expected Workflow

1. **File Drop**: Place files in the `/Inbox/` directory
2. **Detection**: File System Watcher detects new files
3. **Action Item Creation**: Markdown files with YAML frontmatter are created in `/Needs_Action/`
4. **Processing**: Orchestrator processes action items, creates plans in `/Plans/`
5. **Execution**: Plans are executed (simulated in Bronze tier)
6. **Completion**: Processed items move to `/Done/`, dashboard updates
7. **Monitoring**: Dashboard reflects current system status

### File Flow
```
Inbox → Needs_Action → Plans → Done/Rejected
```

### Status Indicators
- 🟡 **Pending**: Item in `/Needs_Action/` awaiting processing
- 🔵 **In Progress**: Plan created, being executed
- 🟢 **Completed**: Item processed, files in `/Done/`
- 🔴 **Rejected**: Action rejected, files in `/Rejected/`

## Troubleshooting Common Issues

### File System Watcher Not Detecting Files
- Ensure the watcher script is running
- Check that you're placing files in the correct `/Inbox/` directory
- Verify file permissions allow reading/writing
- Check the log files in `/Logs/` for error messages

### Orchestrator Not Processing Items
- Verify there are items in `/Needs_Action/`
- Check that `task_planner.py` is accessible
- Review log files for error messages
- Ensure all required directories exist

### Dashboard Not Updating
- Run the orchestrator with `--once` to force an update
- Check that `task_planner.update_dashboard()` is working
- Verify the `Dashboard.md` file has proper permissions

### Missing Dependencies
If you encounter import errors:
```bash
pip install -r requirements.txt
```

### Configuration Issues
- Verify `config.json` exists and contains valid JSON
- Check that all paths in the config are correct
- Ensure the vault path is accessible and writable

## Sample Files
The setup script creates sample files in the `/Samples/` directory:
- `sample_document.txt` - Example document for processing
- `sample_spreadsheet.csv` - Example spreadsheet for analysis
- `sample_image.jpg.txt` - Placeholder for image processing

## Bronze Tier Limitations

- **Simulated Execution**: Actions are logged but not actually performed
- **Human Approval Required**: All actions require manual approval
- **Single File System Watcher**: Only monitors the `/Inbox/` directory
- **Local Storage Only**: No cloud synchronization
- **Manual Initiation**: Requires manual start of components

## Next Steps for Silver Tier

Silver Tier enhancements will include:
- Gmail watcher integration
- LinkedIn automation capabilities
- First MCP server (email automation)
- More sophisticated processing capabilities
- Enhanced error handling and recovery

## Support and Logs

- **Runtime Logs**: Check `/Logs/` directory for daily log files
- **Error Tracking**: All errors are logged with timestamps
- **Audit Trail**: All actions are recorded in JSON format

For additional support, consult the log files or refer to the `Company_Handbook.md` for operational procedures.

---

*Atlas Digital FTE - Bronze Tier v1.0*  
*Built for reliability, transparency, and safety*