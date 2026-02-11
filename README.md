# Atlas Digital FTE - Bronze Tier

Welcome to your Atlas Digital FTE Bronze Tier installation! This system provides a local-first AI employee that monitors, processes, and manages your personal affairs through continuous monitoring and intelligent reasoning.

## Summary of All Created Files

### Core Components
- `filesystem_watcher.py` - Monitors /Inbox/ for new files and creates action items
- `task_planner.py` - Processes action items and creates structured plans
- `orchestrator.py` - Main coordinator that runs the processing loop
- `ralph_orchestrator.py` - Keeps the system working until tasks are complete
- `ralph_loop.bat` - Windows script for continuous processing loop
- `ralph_loop.sh` - Unix/Mac script for continuous processing loop

### Configuration & Setup
- `config.json` - System configuration settings
- `requirements.txt` - Python dependencies
- `setup_bronze.py` - Comprehensive validation script
- `BRONZE_COMPLETION_CHECKLIST.md` - Verification checklist

### Documentation
- `README_BRONZE.md` - Complete usage guide
- `COMPANY_CONTEXT.md` - Defines your role as Atlas
- `Company_Handbook.md` - Rules and procedures
- `Dashboard.md` - Real-time status dashboard
- `SKILL.md` - High-level skills definition
- `Skills/` - Individual skill definitions:
  - `Skill_01_FileAnalysis.md`
  - `Skill_02_TaskPlanning.md`
  - `Skill_03_StatusReporting.md`
  - `Skill_04_AuditLogging.md`

### Vault Structure
- `/Inbox/` - Drop zone for new files
- `/Needs_Action/` - Action items created by file watcher
- `/Plans/` - Structured plans created by task planner
- `/Done/` - Completed items
- `/Logs/` - Audit logs and system logs
- `/Rejected/` - Rejected items
- `/Processing/` - Temporary processing location

### Sample Data
- `/Samples/` - Sample files for testing

## Exact Command Sequence to Start the System

### Option 1: Manual Startup (Recommended for testing)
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

### Option 2: Automated Startup
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the orchestrator which will coordinate all components:
   ```bash
   python orchestrator.py --daemon
   ```

### Option 3: Single Execution Test
To test the system with a single execution cycle:
```bash
python orchestrator.py --once
```

### Option 4: Simulation Mode
To run without moving files (simulation):
```bash
python orchestrator.py --dry-run
```

## Expected Behavior When Dropping a File in /Inbox/

1. **File Detection**: The FileSystem Watcher detects the new file in /Inbox/
2. **Action Item Creation**: A markdown file with YAML frontmatter is created in /Needs_Action/
3. **Orchestrator Processing**: The orchestrator picks up the action item and processes it
4. **Plan Creation**: The task planner creates a structured plan in /Plans/
5. **Dashboard Update**: The dashboard is updated with current status
6. **File Movement**: The original file is moved to /Processing/ and eventually to /Done/ when processed
7. **Logging**: All actions are logged in the /Logs/ directory

### Example Flow:
```
User drops: /Inbox/invoice.pdf
↓
FileSystem Watcher creates: /Needs_Action/ACTION_123456_invoice_pdf.md
↓
Orchestrator processes ACTION_123456_invoice_pdf.md
↓
Task Planner creates: /Plans/PLAN_20260211_120000_invoice_pdf.md
↓
Dashboard.md is updated with new metrics
↓
Original file moved to /Processing/invoice.pdf
↓
Log entry created in /Logs/YYYY-MM-DD.json
```

## How to Verify Each Component is Working

### 1. File System Watcher Verification
- **Check**: Look for the watcher running in your terminal
- **Test**: Drop a test file in /Inbox/ and verify an action item appears in /Needs_Action/
- **Log**: Check /Logs/ for watcher activity

### 2. Orchestrator Verification
- **Check**: Look for the orchestrator running in daemon mode
- **Test**: Run `python orchestrator.py --once` to process pending items
- **Log**: Check /Logs/ for orchestration cycles

### 3. Task Planner Verification
- **Check**: Verify plans appear in /Plans/ directory
- **Test**: Examine plan files for proper structure and content
- **Log**: Check /Logs/ for plan creation entries

### 4. Dashboard Verification
- **Check**: Open Dashboard.md and verify metrics are updating
- **Test**: Process a few files and confirm counts change
- **Log**: Check /Logs/ for dashboard update entries

### 5. Audit Logging Verification
- **Check**: Look for JSON log files in /Logs/ directory
- **Test**: Verify each action has a corresponding log entry
- **Format**: Confirm logs follow the required JSON structure

### 6. Complete System Test
Run the validation script to verify all components work together:
```bash
python setup_bronze.py
```

This will run comprehensive tests and provide a pass/fail report for each component.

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

## Bronze Tier Limitations

- **Simulated Execution**: Actions are logged but not actually performed
- **Human Approval Required**: All actions require manual approval
- **Single File System Watcher**: Only monitors the `/Inbox/` directory
- **Local Storage Only**: No cloud synchronization
- **Manual Initiation**: Requires manual start of components

## Support and Logs

- **Runtime Logs**: Check `/Logs/` directory for daily log files
- **Error Tracking**: All errors are logged with timestamps
- **Audit Trail**: All actions are recorded in JSON format

For additional support, consult the log files or refer to the `Company_Handbook.md` for operational procedures.

---

*Atlas Digital FTE - Bronze Tier v1.0*  
*Built for reliability, transparency, and safety*