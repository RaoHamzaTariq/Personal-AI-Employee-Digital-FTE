# How to Use Atlas Digital FTE

## Getting Started

### Understanding the Workflow

The Atlas Digital FTE follows a structured workflow to process your files and tasks:

```
1. File Drop → 2. Detection → 3. Analysis → 4. Planning → 5. Execution → 6. Completion
   (Inbox)      (Watcher)    (Analyzer)   (Planner)   (Executor)   (Done/Logs)
```

### The File Processing Cycle

1. **Drop files** in the `/Inbox/` directory
2. **File System Watcher** detects new files
3. **Action Item** created in `/Needs_Action/`
4. **Orchestrator** processes the action item
5. **Task Planner** creates a structured plan in `/Plans/`
6. **Dashboard** updates with current status
7. **Files** move to `/Done/` when processed
8. **Logs** record all actions taken

## Starting the System

### Option 1: Continuous Operation (Daemon Mode)
This is the recommended mode for ongoing operation:

```bash
cd AI_Employee_Vault
python orchestrator.py --daemon
```

The system will run continuously, processing new items as they arrive.

### Option 2: Single Execution
Use this for testing or batch processing:

```bash
cd AI_Employee_Vault
python orchestrator.py --once
```

This processes all pending items and then exits.

### Option 3: Simulation Mode
Use this to test without moving actual files:

```bash
cd AI_Employee_Vault
python orchestrator.py --dry-run
```

This simulates the entire process without making actual changes.

### Option 4: File System Watcher Only
Run just the file detection component:

```bash
cd AI_Employee_Vault
python filesystem_watcher.py
```

## Processing Different File Types

### Documents (PDF, DOCX, TXT)
- **Automatic Analysis**: Content summarization and key point extraction
- **Suggested Actions**: Review, archive, follow-up required
- **Processing**: Create task lists from document content

### Images (JPG, PNG)
- **Automatic Analysis**: File categorization and basic information
- **Suggested Actions**: Archive by date, compression if needed
- **Future Enhancement**: OCR text extraction (Silver tier)

### Spreadsheets (CSV, XLSX)
- **Automatic Analysis**: Data validation and summary statistics
- **Suggested Actions**: Import to accounting system, anomaly detection
- **Processing**: Data integrity checks

### Archives (ZIP, RAR)
- **Automatic Analysis**: Content listing and file type identification
- **Suggested Actions**: Extract and process contents individually
- **Processing**: Virus scanning before extraction

## Managing the Workflow

### Checking Current Status
View the real-time dashboard:
```bash
cat Dashboard.md
```

The dashboard shows:
- Open items in `/Needs_Action/`
- Items currently in progress
- Items completed today
- System metrics and folder status

### Monitoring Processing
Check the logs in the `/Logs/` directory:
- `orchestrator_YYYY-MM-DD.log` - Main system logs
- `watcher_YYYY-MM-DD.log` - File detection logs
- `YYYY-MM-DD.json` - Action audit logs

### Manual Intervention
Sometimes you may need to manually manage the workflow:

#### Approving Plans
To mark a plan as ready for execution:
1. Open the plan file in `/Plans/`
2. Change `status: pending_approval` to `status: ready_to_execute`
3. The orchestrator will pick it up in the next cycle

#### Moving Files Manually
If the system gets stuck, you can manually move files:
- From `/Needs_Action/` to `/Done/` to skip processing
- From `/Plans/` to `/Rejected/` to cancel a plan
- From `/Processing/` back to `/Inbox/` to re-process

## Advanced Usage

### Batch Processing
To process multiple files at once:
1. Place all files in `/Inbox/`
2. Run the orchestrator in daemon mode
3. Monitor the dashboard for progress

### Scheduled Operations
Set up scheduled execution using system tools:

#### Windows Task Scheduler
Create a task that runs `python orchestrator.py --once` at regular intervals.

#### Cron Jobs (Linux/macOS)
Add to crontab:
```
# Run every hour
0 * * * * cd /path/to/AI_Employee_Vault && python orchestrator.py --once
```

### Custom Processing Rules
Modify the `Company_Handbook.md` to adjust processing rules:
- Change approval thresholds
- Modify suggested actions for file types
- Adjust priority assignments
- Update error handling procedures

## Integration with Other Systems

### File Sources
Currently supports the `/Inbox/` directory, but can be extended:
- Email attachments (Silver tier)
- Cloud storage sync (Silver tier)
- API integrations (Gold tier)

### Output Destinations
Processed files and plans can be directed to:
- Different directories based on file type
- External systems (with approval in Bronze tier)
- Archive systems for long-term storage

## Best Practices

### File Organization
- Use descriptive filenames
- Group related files together
- Maintain consistent naming conventions

### Monitoring
- Regularly check the dashboard
- Review logs for unusual activity
- Verify processed items meet expectations

### Security
- Keep the system updated
- Monitor access to the vault directory
- Review logs regularly for unauthorized access

### Backup
- Regularly backup the vault directory
- Maintain copies of important processed files
- Keep configuration files in version control

## Troubleshooting Common Tasks

### If Files Aren't Being Detected
1. Verify the file system watcher is running
2. Check that files are placed in the correct `/Inbox/` directory
3. Ensure the file system watcher has read permissions
4. Review watcher logs in `/Logs/`

### If Plans Aren't Being Created
1. Check that action items exist in `/Needs_Action/`
2. Verify the orchestrator is running
3. Review orchestrator logs for errors
4. Ensure the task planner module is accessible

### If Dashboard Isn't Updating
1. Run the orchestrator with `--once` to force an update
2. Check that the dashboard file has write permissions
3. Verify the update function is working correctly
4. Review logs for dashboard update errors

---

*Usage Guide Version: 1.0*  
*Last Updated: February 2026*