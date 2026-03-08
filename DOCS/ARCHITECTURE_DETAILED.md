# 🏗️ HamzAI Gold Tier: Detailed Architecture Guide

## 📋 Table of Contents
1. [System Overview](#system-overview)
2. [Component Architecture](#component-architecture)
3. [Data Flow](#data-flow)
4. [Threading Model](#threading-model)
5. [State Management](#state-management)
6. [Security Architecture](#security-architecture)
7. [Performance Characteristics](#performance-characteristics)
8. [Extension Points](#extension-points)

---

## System Overview

### Core Design Principles
- **Modularity**: Each platform is an independent module
- **Statelessness**: Components can be restarted without data loss
- **Observability**: Comprehensive logging and monitoring
- **Fault Tolerance**: Graceful degradation when platforms fail
- **Security First**: Human-in-the-loop for all actions

### Technology Stack
```
┌─────────────────────────────────────────────────────────────┐
│                    Application Layer                        │
├─────────────────────────────────────────────────────────────┤
│  Python 3.13+  │  Playwright  │  Threading  │  AsyncIO   │
├─────────────────────────────────────────────────────────────┤
│                 Model Context Protocol                      │
├─────────────────────────────────────────────────────────────┤
│  Gmail API  │  Browser Automation  │  Odoo JSON-RPC        │
├─────────────────────────────────────────────────────────────┤
│              PostgreSQL  │  File System                    │
└─────────────────────────────────────────────────────────────┘
```

---

## Component Architecture

### 1. Orchestrator (`orchestrator.py`)
The central coordinator that manages all system components.

#### Responsibilities:
- Platform watcher lifecycle management
- Event bus coordination
- Error handling and recovery
- Health monitoring
- Configuration management

#### Key Methods:
```python
class Orchestrator:
    def __init__(self, config: Dict):
        self.platforms = {}
        self.event_bus = EventBus()
        self.health_monitor = HealthMonitor()

    def start_platform(self, platform_name: str):
        """Initialize and start a platform watcher"""

    def handle_event(self, event: Event):
        """Process events from platforms"""

    def emergency_stop(self):
        """Immediate shutdown of all platforms"""
```

### 2. Platform Watchers
Each platform has a dedicated watcher that handles authentication, monitoring, and action execution.

#### Base Watcher Interface:
```python
class BaseWatcher(ABC):
    def __init__(self, config: Dict, vault_path: str):
        self.config = config
        self.vault_path = vault_path
        self.state = WatcherState()

    @abstractmethod
    async def authenticate(self) -> bool:
        """Platform-specific authentication"""

    @abstractmethod
    async def scan(self) -> List[Item]:
        """Scan for new items/events"""

    @abstractmethod
    async def execute(self, action: Action) -> bool:
        """Execute approved actions"""
```

#### Platform Implementations:

**Gmail Watcher**
- API: Gmail REST API v1
- Authentication: OAuth 2.0
- Features: Email processing, labeling, drafting
- Rate Limit: 250 quota units/second

**LinkedIn Watcher**
- API: Hybrid (Browser + API)
- Authentication: Session cookies + OAuth
- Features: Post creation, connection management
- Rate Limit: Variable (platform dependent)

**Facebook Watcher**
- API: Hybrid (Browser + API)
- Authentication: Session cookies + Page tokens
- Features: Page management, comment responses
- Rate Limit: Platform dependent

**X/Twitter Watcher**
- API: Hybrid (Browser + API v2)
- Authentication: Session cookies + API keys
- Features: Tweet creation, mention monitoring
- Rate Limit: 500K tweets/month (Essential tier)

**WhatsApp Watcher**
- API: Browser automation only
- Authentication: QR code + session persistence
- Features: Message sending, media handling
- Rate Limit: Business API limits

**Odoo Watcher**
- API: JSON-RPC 2.0
- Authentication: API key
- Features: Invoice creation, customer sync
- Rate Limit: Server configuration dependent

### 3. The Vault (File System)
The Vault serves as both storage and communication mechanism.

#### Directory Structure:
```
AI_Employee_Vault/
├── Needs_Action/           # Input queue
│   ├── Business/
│   ├── Personal/
│   └── Strategic/
├── Pending_Approval/       # AI drafts
│   ├── Email/
│   ├── LinkedIn/
│   ├── Facebook/
│   ├── X/
│   └── WhatsApp/
├── Approved/              # Execution trigger
├── Done/                  # Completed actions
├── In_Progress/           # Active sessions
├── Briefings/            # CEO reports
├── Playbooks/            # AI instructions
├── Config/               # Credentials & state
└── Logs/                 # System logs
```

#### File Naming Convention:
```
{PLATFORM}_{YYYYMMDD}_{HHMMSS}_{TYPE}_{HASH}.{EXT}

Examples:
- GMAIL_20240301_143022_INVOICE_abc123.md
- LINKEDIN_20240301_150000_POST_def456.md
- FACEBOOK_20240301_153000_COMMENT_ghi789.md
```

### 4. Ralph Wiggum AI Loop
The autonomous reasoning engine that processes items and generates responses.

#### Processing Pipeline:
```
1. Read Item → 2. Analyze Context → 3. Generate Plan → 4. Execute Tools → 5. Create Draft
```

#### Key Components:
- **Context Builder**: Gathers relevant information
- **Plan Generator**: Creates execution plans
- **Tool Executor**: Interfaces with MCP servers
- **Draft Creator**: Generates platform-specific content

### 5. MCP Servers
Model Context Protocol servers that provide tool capabilities.

#### Available Servers:
- **Email Server**: Send, draft, label emails
- **Facebook Server**: Post content, respond to comments on Facebook
- **LinkedIn Server**: Post content, respond to comments on LinkedIn
- **X Server**: Post content, respond to comments on X (Twitter)
- **Odoo Server**: Create invoices, manage customers
- **Browser Server**: Navigate pages, extract data

---

## Data Flow

### 1. Inbound Flow (Perception)
```mermaid
sequenceDiagram
    participant P as Platform
    participant W as Watcher
    participant V as Vault
    participant O as Orchestrator

    P->>W: New Event
    W->>W: Authenticate
    W->>W: Process Event
    W->>V: Write to Needs_Action
    V->>O: Notify Event
    O->>RL: Trigger Analysis
```

### 2. Processing Flow (Cognition)
```mermaid
sequenceDiagram
    participant RL as Ralph Loop
    participant V as Vault
    participant MCP as MCP Server
    participant PA as Pending_Approval

    RL->>V: Read Item
    RL->>V: Gather Context
    RL->>MCP: Invoke Tools
    MCP->>RL: Return Results
    RL->>RL: Generate Plan
    RL->>PA: Write Draft
```

### 3. Outbound Flow (Action)
```mermaid
sequenceDiagram
    participant H as Human
    participant AP as Approved
    participant W as Watcher
    participant P as Platform

    H->>AP: Move File
    AP->>W: Trigger Execution
    W->>P: Execute Action
    P->>W: Confirm Success
    W->>V: Archive to Done
```

---

## Threading Model

### Thread Architecture
```
Main Thread (Orchestrator)
├── Gmail Watcher Thread
├── WhatsApp Watcher Thread
├── LinkedIn Watcher Thread
├── Facebook Watcher Thread
├── X/Twitter Watcher Thread
├── Odoo Watcher Thread
└── Health Monitor Thread
```

### Thread Safety
- Event Bus uses thread-safe queues
- File operations are atomic
- State updates use locks
- No shared mutable state

### Concurrency Control
```python
import threading
from queue import Queue

class EventBus:
    def __init__(self):
        self.queue = Queue()
        self.lock = threading.Lock()

    def publish(self, event: Event):
        with self.lock:
            self.queue.put(event)

    def consume(self) -> Event:
        return self.queue.get(timeout=1)
```

---

## State Management

### 1. Platform State
Each platform maintains its own state file:
```json
{
  "last_scan": "2024-03-01T14:30:00Z",
  "last_item_id": "msg_123",
  "session_valid": true,
  "rate_limit_remaining": 249,
  "error_count": 0
}
```

### 2. Global State
System-wide state in `state_file.json`:
```json
{
  "system_status": "healthy",
  "active_platforms": ["gmail", "linkedin", "odoo"],
  "total_processed": 1523,
  "last_briefing": "2024-03-01T09:00:00Z",
  "emergency_stop": false
}
```

### 3. Session Persistence
Browser sessions stored using Playwright's storage state:
```python
# Save session
await context.storage_state(path=f"state_{platform}.json")

# Load session
context = await browser.new_context(
    storage_state=f"state_{platform}.json"
)
```

---

## Security Architecture

### 1. Authentication Security
- OAuth 2.0 for API-based platforms
- Session persistence for browser platforms
- Encrypted storage for sensitive data
- Automatic token refresh

### 2. Human-in-the-Loop
```python
def approve_action(action: Action) -> bool:
    # Write to Pending_Approval
    draft_path = write_draft(action)

    # Wait for human approval
    approved_path = watch_for_approval(draft_path)

    if approved_path:
        return True
    return False
```

### 3. Audit Trail
Every action is logged with:
- Timestamp
- Platform
- Action type
- Content hash
- Approval evidence
- Execution result

### 4. Emergency Controls
```python
class EmergencyStop:
    def check(self) -> bool:
        stop_file = Path("AI_Employee_Vault/Config/EMERGENCY_STOP")
        return stop_file.exists()

    def trigger(self):
        Path("AI_Employee_Vault/Config/EMERGENCY_STOP").touch()
```

---

## Performance Characteristics

### Resource Usage
| Component | CPU | RAM | Network | Storage |
|-----------|-----|-----|---------|---------|
| Orchestrator | 1-5% | 50MB | Minimal | 1MB/day |
| Gmail Watcher | 2-10% | 100MB | 10MB/hour | 5MB/day |
| Social Media Watchers (FB, LI, X) | 5-15% | 300MB | 50MB/hour | 10MB/day |
| Odoo Watcher | 1-3% | 50MB | 5MB/hour | 2MB/day |

### Scaling Considerations
- Each browser instance uses 300-500MB RAM
- Recommended max: 3 parallel browsers per CPU core
- Network usage scales with platform activity
- Storage grows linearly with processed items

### Optimization Strategies
1. **Batch Operations**: Group API calls when possible
2. **Smart Polling**: Adjust intervals based on activity
3. **Cache Results**: Store frequently accessed data
4. **Lazy Loading**: Initialize components only when needed

---

## Extension Points

### 1. Adding New Platforms
```python
class NewPlatformWatcher(BaseWatcher):
    async def authenticate(self):
        # Platform-specific auth

    async def scan(self):
        # Platform-specific scanning

    async def execute(self, action):
        # Platform-specific execution
```

### 2. Custom MCP Servers
```python
from mcp.server import Server

server = Server("custom-server")

@server.tool()
async def custom_tool(param: str) -> str:
    # Custom implementation
    return result
```

### 3. Custom Playbooks
Create markdown files in `AI_Employee_Vault/Playbooks/`:
```markdown
# Brand Voice Guide

## Tone
- Professional but friendly
- Use active voice
- Avoid jargon

## Style
- Short sentences
- Bullet points for lists
- Clear calls to action
```

### 4. Event Hooks
```python
# Pre-processing hook
def before_process(item: Item) -> Item:
    # Modify item before processing
    return modified_item

# Post-processing hook
def after_process(result: Result) -> Result:
    # Log or modify result
    return result
```

---

## Monitoring & Observability

### Health Checks
```python
class HealthMonitor:
    def check_platform_health(self, platform: str) -> HealthStatus:
        # Check connectivity
        # Verify authentication
        # Test basic operations
        return HealthStatus(status="healthy", details={})
```

### Metrics Collection
- Items processed per hour
- Average processing time
- Error rates by platform
- Approval rates
- Resource utilization

### Alerting
- Platform connectivity loss
- Authentication failures
- High error rates
- Resource exhaustion
- Emergency stop activation

---

*This architecture supports the autonomous operation of HamzAI while maintaining security, reliability, and extensibility. The modular design allows for easy platform additions and feature enhancements without disrupting core functionality.*