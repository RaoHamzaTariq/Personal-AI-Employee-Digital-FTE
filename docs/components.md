# Components Overview

## System Architecture

Atlas Digital FTE Bronze Tier consists of several interconnected components that work together to provide automated file processing with human oversight. Each component has a specific role in the overall system.

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   File Source   │───▶│ File System    │───▶│  Needs Action   │
│  (Inbox)        │    │  Watcher       │    │  (Action Items) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                         │
                              ▼                         ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Orchestrator   │◀───│  Task Planner   │───▶│     Plans       │
│ (Coordinator)   │    │ (Analyzer)      │    │ (Workflows)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Dashboard     │    │    Logging      │    │      Done       │
│ (Status View)   │    │ (Audit Trail)   │    │ (Processed)     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Core Components

### 1. File System Watcher (`filesystem_watcher.py`)

**Purpose**: Monitors the `/Inbox/` directory for new files and initiates the processing workflow.

**Key Responsibilities**:
- Continuously monitors the Inbox directory
- Detects file creation, modification, and movement events
- Creates action items with YAML frontmatter in `/Needs_Action/`
- Moves original files to `/Processing/` directory
- Maintains detailed logs of file detection events

**Configuration**:
- Monitored directory path
- File filtering rules
- Processing delay settings
- Error handling parameters

**Technical Details**:
- Built using the `watchdog` library for cross-platform file monitoring
- Implements file locking to prevent race conditions
- Includes retry logic for locked files
- Uses threading for non-blocking operation

### 2. Task Planner (`task_planner.py`)

**Purpose**: Analyzes action items and creates structured plans for processing.

**Key Responsibilities**:
- Analyzes file content and metadata
- Categorizes files by type and priority
- Creates structured plans with actionable steps
- Updates the dashboard with current metrics
- Maintains audit logs of all actions

**Functions**:
- `analyze_file()`: Examines action items and suggests processing steps
- `create_plan()`: Generates structured markdown plans with YAML frontmatter
- `update_dashboard()`: Refreshes status metrics and counts
- `log_action()`: Records all system actions in JSON format

**Technical Details**:
- Implements file type categorization algorithms
- Uses YAML parsing for metadata extraction
- Includes confidence scoring for analysis results
- Provides complexity estimation for planning

### 3. Orchestrator (`orchestrator.py`)

**Purpose**: Central coordinator that manages the entire workflow and component interactions.

**Key Responsibilities**:
- Coordinates all system components
- Manages the main processing loop
- Handles signal processing for graceful shutdown
- Enforces Bronze tier limitations
- Maintains system configuration

**Features**:
- Daemon mode for continuous operation
- Single execution mode for testing
- Dry-run mode for simulation
- Configurable processing intervals
- Error recovery mechanisms

**Technical Details**:
- Implements command-line argument parsing
- Uses signal handlers for graceful shutdown
- Includes configuration loading and validation
- Provides comprehensive error handling

### 4. Ralph Orchestrator (`ralph_orchestrator.py`)

**Purpose**: Ensures continuous processing until all tasks are complete.

**Key Responsibilities**:
- Monitors `/Needs_Action/` for pending items
- Generates prompts for AI processing
- Calls the Ralph loop script
- Maintains processing continuity

**Features**:
- Continuous monitoring loop
- Dynamic prompt generation
- Cross-platform script execution
- Error resilience

**Technical Details**:
- Implements subprocess management
- Cross-platform script execution (Windows/Unix)
- Process monitoring and control
- Integration with AI processing systems

### 5. Ralph Loop Scripts (`ralph_loop.bat` and `ralph_loop.sh`)

**Purpose**: Implements the continuous processing loop that keeps the system working until tasks are complete.

**Key Responsibilities**:
- Runs AI processing with specific prompts
- Checks for completion markers
- Implements retry logic
- Maintains processing logs

**Features**:
- Iterative processing with completion checks
- Maximum iteration limits to prevent infinite loops
- Timeout protection
- Detailed logging of processing attempts

**Technical Details**:
- Platform-specific implementations
- Completion marker detection
- Iteration counting and limits
- Timeout and error handling

## Supporting Components

### 6. Dashboard (`Dashboard.md`)

**Purpose**: Provides real-time status information and system metrics.

**Key Elements**:
- Current system health status
- Open items count and list
- In-progress items count and list
- Completed items for the day
- System metrics and folder status
- Alert status

**Features**:
- Automatic updates during processing
- YAML frontmatter for metadata
- Human-readable format
- Historical tracking capability

### 7. Configuration (`config.json`)

**Purpose**: Stores system configuration settings.

**Configuration Options**:
- `vault_path`: Path to the main vault directory
- `check_interval`: Time between processing cycles (seconds)
- `dev_mode`: Development mode flag
- `log_level`: Logging verbosity level
- `bronze_tier`: Bronze tier specific settings

**Bronze Tier Settings**:
- `max_items_per_cycle`: Maximum items to process per cycle
- `auto_execute`: Whether to auto-execute actions (false for Bronze)
- `require_approval`: Whether approval is required (true for Bronze)

### 8. Logging System

**Purpose**: Maintains comprehensive audit trails of all system actions.

**Log Types**:
- System operation logs (text format)
- Action audit logs (JSON format)
- Error logs with detailed diagnostics
- Performance metrics logs

**Features**:
- Daily log rotation
- Structured JSON format for audit trails
- Error and warning level differentiation
- Timestamped entries for chronological tracking

## Skill System

### 9. Skills Framework

**Purpose**: Modular system for defining and executing specific capabilities.

**Available Skills**:
- **FileAnalysis**: Analyze dropped files and determine processing actions
- **TaskPlanning**: Create structured plans with checkboxes and estimates
- **StatusReporting**: Update dashboard with current metrics
- **AuditLogging**: Write JSON logs for every action

**Skill Structure**:
- YAML frontmatter with metadata
- Standardized input/output specifications
- Workflow step definitions
- Error handling procedures
- Bronze tier limitations documentation

## Data Flow Components

### 10. Vault Structure

**Directory Organization**:
- `/Inbox/`: Drop zone for new files
- `/Needs_Action/`: Action items created by watcher
- `/Plans/`: Structured plans created by task planner
- `/Done/`: Completed items
- `/Logs/`: Audit logs and system logs
- `/Rejected/`: Rejected items
- `/Processing/`: Temporary processing location

**File Formats**:
- Action items: Markdown with YAML frontmatter
- Plans: Structured markdown with checkboxes
- Logs: JSON format for audit trails
- Dashboard: Markdown with metrics

## Integration Points

### 11. External Dependencies

**Required Libraries**:
- `watchdog`: File system monitoring
- `python-dateutil`: Date parsing utilities
- `pathlib`: Object-oriented filesystem paths

**System Integration**:
- File system event monitoring
- Process management
- Cross-platform compatibility
- Standard I/O handling

## Security Components

### 12. Safety Mechanisms

**Bronze Tier Safeguards**:
- Simulated execution mode
- Human approval requirements
- Comprehensive audit logging
- Limited action scope

**Access Controls**:
- File system permissions
- Configuration validation
- Input sanitization
- Error isolation

## Development and Testing Components

### 13. Validation System (`setup_bronze.py`)

**Purpose**: Comprehensive validation of the entire Bronze tier installation.

**Validation Areas**:
- Environment requirements
- Directory structure
- File integrity
- Component functionality
- Integration testing
- Sample data creation

**Features**:
- Pass/fail reporting
- Troubleshooting guidance
- Configuration verification
- Performance testing

---

*Components Overview Version: 1.0*  
*Last Updated: February 2026*