# Setup Guide

## Prerequisites

Before installing Atlas Digital FTE, ensure your system meets the following requirements:

### System Requirements
- **Operating System**: Windows 7+, macOS 10.12+, Linux (any recent distribution)
- **Python**: Version 3.13 or higher
- **Disk Space**: At least 500MB free space
- **Memory**: 2GB RAM minimum (4GB recommended)
- **Architecture**: 64-bit system preferred

### Software Requirements
- Python 3.13+ with pip package manager
- Git (optional, for cloning the repository)

## Installation

### Method 1: Download and Extract
1. Download the Atlas Digital FTE Bronze Tier package
2. Extract the archive to your desired location
3. Navigate to the `AI_Employee_Vault` directory

### Method 2: Git Clone (for developers)
```bash
git clone https://github.com/your-repo/atlas-digital-fte.git
cd atlas-digital-fte/AI_Employee_Vault
```

## Dependency Installation

Install all required Python packages:

```bash
cd AI_Employee_Vault
pip install -r requirements.txt
```

If you encounter permission issues, try:
```bash
pip install --user -r requirements.txt
```

## Initial Configuration

### Configuration File
The system uses `config.json` for configuration. The default configuration is:

```json
{
  "vault_path": "./AI_Employee_Vault",
  "check_interval": 60,
  "dev_mode": true,
  "log_level": "INFO",
  "bronze_tier": {
    "max_items_per_cycle": 5,
    "auto_execute": false,
    "require_approval": true
  }
}
```

### Directory Structure Verification
Run the validation script to ensure all directories are properly set up:

```bash
python setup_bronze.py
```

This script will:
- Verify Python version compatibility
- Check required packages
- Validate directory structure
- Test file processing workflow
- Create sample data files

## First-Time Setup

### 1. Run the Validation Script
```bash
python setup_bronze.py
```

### 2. Verify Directory Structure
Ensure the following directories exist:
- `Inbox/` - For incoming files
- `Needs_Action/` - For action items
- `Plans/` - For processing plans
- `Done/` - For completed items
- `Logs/` - For system logs
- `Rejected/` - For rejected items
- `Processing/` - For temporary processing

### 3. Test with Sample Files
The setup script creates sample files in the `Samples/` directory. You can copy these to the `Inbox/` directory to test the workflow.

## Customization Options

### Adjusting Check Interval
Modify the `"check_interval"` value in `config.json` to change how often the orchestrator checks for new items (in seconds).

### Log Level Configuration
Change the `"log_level"` in `config.json` to one of:
- `"DEBUG"` - Detailed diagnostic information
- `"INFO"` - General operational information (default)
- `"WARNING"` - Warning messages
- `"ERROR"` - Error messages only

### Bronze Tier Settings
Adjust the bronze tier settings in `config.json`:
- `"max_items_per_cycle"` - Maximum items processed per cycle
- `"auto_execute"` - Whether to auto-execute (should remain false for Bronze)
- `"require_approval"` - Whether approval is required (should remain true for Bronze)

## Troubleshooting Installation

### Common Installation Issues

#### Python Version Issues
If you get a Python version error:
```bash
python --version
```
Ensure you have Python 3.13 or higher. If not, download and install the latest Python version.

#### Missing Dependencies
If you encounter import errors after installation:
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### Permission Errors
On Unix systems, you might need to make scripts executable:
```bash
chmod +x *.py
```

#### Virtual Environment (Recommended)
To avoid conflicts with other Python projects, use a virtual environment:

```bash
python -m venv atlas_env
source atlas_env/bin/activate  # On Windows: atlas_env\Scripts\activate
pip install -r requirements.txt
```

## Post-Installation Verification

### 1. Run a Quick Test
```bash
python orchestrator.py --once
```

### 2. Check Log Files
Look in the `Logs/` directory for recent log files to verify the system is working.

### 3. Verify Dashboard
Open `Dashboard.md` to ensure it's being updated with system metrics.

## Next Steps

After successful installation:
1. Familiarize yourself with the [How to Use](how-to-use.md) guide
2. Review the [Business Use Cases](business-use-cases.md) for ideas
3. Explore the [Components Overview](components.md) for deeper understanding
4. Set up your first automated workflow

---

*Setup Guide Version: 1.0*  
*Last Updated: February 2026*