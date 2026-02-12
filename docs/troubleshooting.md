# Troubleshooting Guide

## Common Issues and Solutions

### File System Watcher Problems

#### Issue: File System Watcher Not Detecting Files
**Symptoms**:
- Files placed in `/Inbox/` are not being processed
- No action items created in `/Needs_Action/`
- No log entries in watcher logs

**Solutions**:
1. **Verify the watcher is running**:
   ```bash
   python filesystem_watcher.py
   ```
   Ensure the process remains active and doesn't crash.

2. **Check directory permissions**:
   - Ensure the script has read/write access to the `/Inbox/` directory
   - On Unix systems, verify with: `ls -la Inbox/`
   - On Windows, check folder properties for permissions

3. **Verify correct directory**:
   - Ensure files are placed in `AI_Employee_Vault/Inbox/`, not just `/Inbox/`
   - Check the path in the watcher logs to confirm the correct directory is monitored

4. **Check for file locks**:
   - Files being written by another process may not be detected immediately
   - Wait a few seconds after copying files before expecting detection

#### Issue: Multiple Action Items Created for One File
**Symptoms**:
- Duplicate action items in `/Needs_Action/`
- Same file processed multiple times

**Solutions**:
1. The system has been updated with processing tracking to prevent this
2. If still occurring, check that you're using the latest version of `filesystem_watcher.py`
3. Clear any duplicate files from `/Needs_Action/` and restart the watcher

### Orchestrator Problems

#### Issue: Orchestrator Not Processing Items
**Symptoms**:
- Items remain in `/Needs_Action/` without processing
- Plans not created in `/Plans/`
- Dashboard not updating

**Solutions**:
1. **Check if orchestrator is running**:
   ```bash
   python orchestrator.py --daemon
   ```

2. **Verify task_planner.py accessibility**:
   - Ensure `task_planner.py` is in the same directory as `orchestrator.py`
   - Check that there are no import errors

3. **Check configuration**:
   - Verify `config.json` settings are correct
   - Ensure `check_interval` is not set too high

4. **Run single execution test**:
   ```bash
   python orchestrator.py --once
   ```
   This will process all pending items once.

#### Issue: Orchestrator Crashes with Errors
**Symptoms**:
- Orchestrator stops unexpectedly
- Error messages in console or logs
- System becomes unresponsive

**Solutions**:
1. **Check error logs** in `/Logs/` directory
2. **Verify Python version compatibility** (must be 3.13+)
3. **Check dependencies**: `pip install -r requirements.txt`
4. **Restart the orchestrator** after fixing underlying issues

### Dashboard Problems

#### Issue: Dashboard Not Updating
**Symptoms**:
- `Dashboard.md` shows stale information
- Metrics don't reflect current system state
- Counts remain unchanged

**Solutions**:
1. **Force update with orchestrator**:
   ```bash
   python orchestrator.py --once
   ```

2. **Check file permissions**:
   - Ensure the system can write to `Dashboard.md`
   - Verify no other process is locking the file

3. **Check task_planner.update_dashboard() function**:
   - Verify the function is being called properly
   - Check for errors in the logs

### Log Issues

#### Issue: Missing or Incomplete Logs
**Symptoms**:
- Log files not being created
- Missing entries for expected actions
- Empty or corrupted log files

**Solutions**:
1. **Check `/Logs/` directory permissions**:
   - Ensure the system can create and write files
   - Verify sufficient disk space

2. **Verify logging configuration**:
   - Check `log_level` in `config.json`
   - Ensure logging is not disabled

3. **Check for log rotation issues**:
   - Very large log files might cause issues
   - Consider cleaning old logs if needed

### File Processing Problems

#### Issue: Files Disappear from Inbox Without Processing
**Symptoms**:
- Files placed in `/Inbox/` vanish
- No corresponding action items created
- Files end up in `/Processing/` but not processed

**Solutions**:
1. **Check the `/Processing/` directory**:
   - Files may have been moved there but not fully processed
   - Look for any files that might have failed processing

2. **Review logs** for file movement operations
3. **Verify the file is not locked** by another application
4. **Check file size limitations** - extremely large files may cause timeouts

#### Issue: Action Items Created but No Plans Generated
**Symptoms**:
- Files in `/Needs_Action/` but no corresponding plans
- Dashboard shows pending items but no progress

**Solutions**:
1. **Check task_planner functionality**:
   - Test with `python -c "import task_planner; print('Import successful')"`
   - Verify all required modules are available

2. **Verify file content**:
   - Action items need proper YAML frontmatter
   - Check that files are not corrupted

3. **Run orchestrator manually**:
   ```bash
   python orchestrator.py --once
   ```

## Diagnostic Commands

### System Health Check
Run the comprehensive validation script:
```bash
python setup_bronze.py
```
This will check all components and provide a detailed report.

### Individual Component Tests

#### Test File System Watcher
```bash
python filesystem_watcher.py
```
Then place a test file in `/Inbox/` and observe the output.

#### Test Orchestrator
```bash
python orchestrator.py --once
```
This processes all pending items once.

#### Test Task Planner
```bash
python -c "
import task_planner
# Test basic functionality
print('Task planner imported successfully')
print('Available functions:', [func for func in dir(task_planner) if not func.startswith('_')])
"
```

#### Test Configuration
```bash
python -c "
import json
with open('config.json') as f:
    config = json.load(f)
    print('Configuration loaded successfully:')
    print(json.dumps(config, indent=2))
"
```

## Performance Issues

#### Issue: Slow Processing Speed
**Symptoms**:
- Long delays between file drop and processing
- Dashboard updates taking too long
- High CPU or memory usage

**Solutions**:
1. **Check `max_items_per_cycle` in `config.json`**:
   - Reduce if processing too many items at once
   - Default is 5, try reducing to 2-3

2. **Monitor system resources**:
   - Check available memory and disk space
   - Close other resource-intensive applications

3. **Optimize file sizes**:
   - Very large files take longer to process
   - Consider preprocessing large files

#### Issue: High Memory Usage
**Symptoms**:
- System becoming sluggish
- Memory usage increasing over time
- Potential memory leaks

**Solutions**:
1. **Restart the system components** periodically
2. **Check for file accumulation** in processing directories
3. **Monitor the logs** for any repeated error patterns

## Configuration Issues

#### Issue: Incorrect Configuration Values
**Symptoms**:
- System behaving unexpectedly
- Components not communicating properly
- Wrong directories being used

**Solutions**:
1. **Reset to default configuration**:
   - Delete `config.json` and let the system recreate it
   - Or restore from a known working backup

2. **Verify paths are correct**:
   - All paths should be relative to the vault directory
   - Use forward slashes or proper escape sequences

3. **Check JSON syntax**:
   - Validate the configuration file format
   - Use online JSON validators if needed

## Platform-Specific Issues

### Windows Issues
- **Antivirus interference**: Some antivirus programs may interfere with file monitoring
- **Path length limits**: Windows has path length limitations (260 characters)
- **Permission issues**: UAC settings may restrict file access

### macOS/Linux Issues
- **File permission inheritance**: May need to set proper permissions
- **Case sensitivity**: File paths are case-sensitive
- **Resource limits**: May need to increase file descriptor limits

## Recovery Procedures

### System Crash Recovery
1. **Check the logs** in `/Logs/` for error details
2. **Verify file integrity** in all directories
3. **Restart components** in order:
   - File System Watcher
   - Orchestrator
4. **Run validation script**: `python setup_bronze.py`

### Data Recovery
1. **Check `/Processing/`** for partially processed files
2. **Review `/Needs_Action/`** for unprocessed items
3. **Verify `/Done/`** and `/Rejected/` for completeness
4. **Restore from backups** if necessary

## When to Seek Help

Contact support when:
- Basic troubleshooting steps don't resolve the issue
- Error messages are unclear or cryptic
- System repeatedly crashes or behaves unpredictably
- Data appears to be corrupted or lost
- Security concerns arise

## Prevention Tips

- Regularly run the validation script: `python setup_bronze.py`
- Monitor log files for early warning signs
- Keep system resources adequate
- Maintain regular backups of important data
- Update dependencies periodically
- Test with sample files before processing important data

---

*Troubleshooting Guide Version: 1.0*  
*Last Updated: February 2026*