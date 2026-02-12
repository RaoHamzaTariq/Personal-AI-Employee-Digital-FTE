# Frequently Asked Questions (FAQ)

## General Questions

### What is Atlas Digital FTE?
Atlas Digital FTE is a local-first AI employee that automates personal and business tasks through continuous monitoring and intelligent processing. The Bronze Tier implementation provides a foundational system that operates with human oversight, ensuring safety and transparency in all operations.

### Why is it called Bronze Tier?
The Bronze Tier represents the foundational implementation with human oversight. Future tiers (Silver, Gold, Platinum) will add more autonomous capabilities:
- **Bronze**: Local processing with human oversight
- **Silver**: Multiple input sources, first MCP servers
- **Gold**: Advanced automation, full autonomy
- **Platinum**: Cloud deployment, specialized work zones

### Is my data secure with Atlas?
Yes, all processing happens locally on your machine in Bronze tier. No data is sent to external servers. The system operates entirely within your local environment, ensuring privacy and security.

### How much does Atlas cost?
Atlas Digital FTE is an open-source project with no licensing fees. You only need to provide the hardware resources to run it on your local machine.

## Technical Questions

### What Python version is required?
Atlas requires Python 3.13 or higher. Earlier versions may not support all required features and libraries.

### What file types does Atlas support?
Atlas handles multiple file types:
- **Documents**: PDF, DOCX, TXT, RTF, ODT, MD, HTML
- **Images**: JPG, JPEG, PNG, GIF, BMP, SVG, WEBP, TIFF
- **Spreadsheets**: XLS, XLSX, CSV, ODS, TSV
- **Archives**: ZIP, RAR, 7Z, TAR, GZ, BZ2, XZ

### How does the file processing workflow work?
The workflow follows these steps:
1. File dropped in `/Inbox/`
2. File System Watcher detects the file
3. Action item created in `/Needs_Action/`
4. Orchestrator processes the action item
5. Task Planner creates a plan in `/Plans/`
6. Dashboard updates with current status
7. Files move to `/Done/` when processed
8. All actions logged in `/Logs/`

### What happens to my original files?
Original files are moved to the `/Processing/` directory during processing and eventually to the `/Done/` directory after processing. The system preserves your original files throughout the workflow.

### How often does the system check for new files?
The File System Watcher responds immediately to file system events (creation, modification, movement). The Orchestrator runs processing cycles every 60 seconds by default, configurable in `config.json`.

## Setup and Configuration

### How do I install Atlas?
1. Ensure Python 3.13+ is installed
2. Download the Atlas package
3. Navigate to the `AI_Employee_Vault` directory
4. Install dependencies: `pip install -r requirements.txt`
5. Run validation: `python setup_bronze.py`

### What are the system requirements?
- **Operating System**: Windows 7+, macOS 10.12+, Linux (any recent distribution)
- **Python**: Version 3.13 or higher
- **Disk Space**: At least 500MB free space
- **Memory**: 2GB RAM minimum (4GB recommended)
- **Architecture**: 64-bit system preferred

### How do I configure the system?
Configuration is managed through `config.json`:
- `vault_path`: Path to the main vault directory
- `check_interval`: Time between processing cycles (seconds)
- `dev_mode`: Development mode flag
- `log_level`: Logging verbosity level
- `bronze_tier`: Bronze tier specific settings

### Can I customize the processing rules?
Yes, you can modify processing rules by updating the `Company_Handbook.md` file. This allows you to adjust:
- Approval thresholds
- Suggested actions for file types
- Priority assignments
- Error handling procedures

## Usage Questions

### How do I start using Atlas?
1. Start the File System Watcher: `python filesystem_watcher.py`
2. Start the Orchestrator: `python orchestrator.py --daemon`
3. Place files in the `/Inbox/` directory
4. Monitor the `Dashboard.md` for processing status

### What are the different operation modes?
- **Daemon Mode**: `python orchestrator.py --daemon` (continuous operation)
- **Single Execution**: `python orchestrator.py --once` (process pending items once)
- **Dry Run**: `python orchestrator.py --dry-run` (simulation mode)

### How do I know if something went wrong?
- Check log files in the `/Logs/` directory
- Monitor the `Dashboard.md` for error alerts
- Look for error messages in the console output
- Review the status indicators in the dashboard

### Can I approve or reject actions?
In Bronze tier, all significant actions require human oversight. You can:
- Manually approve plans by changing their status in `/Plans/`
- Move files between directories to control the workflow
- Review and modify action items in `/Needs_Action/`

## Troubleshooting

### Files aren't being detected in the Inbox
Common causes and solutions:
- Ensure the File System Watcher is running
- Verify files are placed in the correct `/Inbox/` directory
- Check that the system has read permissions for the directory
- Review the watcher logs in `/Logs/` for errors

### Dashboard isn't updating
Try these solutions:
- Run the orchestrator with `--once` to force an update
- Check that the dashboard file has write permissions
- Verify the `task_planner.update_dashboard()` function is working
- Review logs for dashboard update errors

### System is running slowly
Performance improvement tips:
- Reduce `max_items_per_cycle` in `config.json`
- Close other resource-intensive applications
- Process large files separately
- Restart system components periodically

### Plans aren't being created
Check these areas:
- Verify action items exist in `/Needs_Action/`
- Ensure the orchestrator is running
- Check that `task_planner.py` is accessible
- Review orchestrator logs for errors

## Advanced Questions

### Can I extend Atlas functionality?
Yes, the system is designed to be extensible:
- Add new skills in the `Skills/` directory
- Modify processing rules in `Company_Handbook.md`
- Extend the orchestrator with custom logic
- Integrate with external systems (with approval in Bronze tier)

### How do I backup my Atlas system?
Backup strategy:
- Copy the entire `AI_Employee_Vault` directory
- Include configuration files (`config.json`)
- Preserve the `Logs/` directory for audit history
- Store backups in a secure location

### What's the difference between Bronze and higher tiers?
- **Bronze Tier**: Local processing with human oversight, file-based workflow
- **Silver Tier**: Multiple input sources (email, cloud), first MCP servers
- **Gold Tier**: Advanced automation, full autonomy, specialized agents
- **Platinum Tier**: Cloud deployment, work-zone specialization, 24/7 operation

### How do I migrate to higher tiers?
Migration involves:
- Gradual addition of new capabilities
- Configuration updates for new features
- Testing of enhanced functionality
- Following tier-specific upgrade guides

## Security and Privacy

### How does Atlas protect my data?
Security measures include:
- Local-only processing (no external data transmission in Bronze tier)
- Comprehensive audit logging
- Human oversight for all significant actions
- File-based persistence with version control
- Encrypted storage options (configurable)

### What data is logged?
The system logs:
- All file processing actions
- System operations and status changes
- Error conditions and recovery attempts
- User interactions and approvals
- Performance metrics and system health

### Can unauthorized users access my Atlas system?
Access controls include:
- File system permissions
- Configuration validation
- Input sanitization
- Error isolation
- Secure default settings

## Support and Community

### Where can I get help?
Support resources:
- Check the documentation in the `/docs/` directory
- Review the logs in `/Logs/` for error details
- Consult the `README.md` and `README_BRONZE.md` files
- Reach out to the community forums (when available)

### How do I report bugs?
Bug reporting process:
1. Reproduce the issue consistently
2. Check the logs for error messages
3. Document the steps to reproduce
4. Share relevant configuration and environment details
5. Submit through the appropriate channel

### Can I contribute to Atlas development?
Community contributions are welcome:
- Bug reports and fixes
- Feature suggestions
- Documentation improvements
- Testing and feedback
- Code contributions following the contribution guidelines

---

*FAQ Version: 1.0*  
*Last Updated: February 2026*