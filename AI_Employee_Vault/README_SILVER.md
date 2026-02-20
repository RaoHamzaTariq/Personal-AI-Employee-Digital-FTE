# Atlas Digital FTE - Silver Tier

Welcome to your Atlas Digital FTE Silver Tier installation! This system provides an enhanced AI employee that monitors multiple channels, processes information across personal and business domains, and manages external actions through safe approval workflows.

## Key Enhancements from Bronze Tier

### 🚀 New Capabilities
- **Multi-Source Monitoring**: Gmail, WhatsApp, and LinkedIn in addition to file system
- **External Action Execution**: Email sending and LinkedIn posting via MCP servers
- **Domain Classification**: Automatic sorting of items into Personal/Business/General categories
- **Approval Workflows**: Human-in-the-loop for all external actions
- **Enhanced Planning**: Complex multi-step plans with dependencies

### 📁 New Folder Structure
```
AI_Employee_Vault/
├── 00_Inbox/                          # File drops (existing)
├── 01_Needs_Action/                   # Action items by domain
│   ├── Personal/                      # Personal domain items
│   ├── Business/                      # Business domain items
│   └── General/                       # Items needing classification
├── 02_Plans/                         # Enhanced planning with dependencies
├── 03_Pending_Approval/              # New - External actions awaiting approval
│   ├── Email/                        # Email drafts awaiting approval
│   └── LinkedIn/                     # LinkedIn content awaiting approval
├── 04_Approved/                      # New - Ready for MCP execution
│   ├── Email/                        # Approved emails
│   └── LinkedIn/                     # Approved LinkedIn content
├── 05_Done/                          # Completed items (existing)
├── 06_Rejected/                      # Rejected items (existing)
├── Config/                          # New - Configuration files
│   ├── mcp.json                     # MCP server configurations
│   ├── watchers.yaml                # Watcher settings
│   └── orchestrator.yaml            # Orchestrator settings
├── Scripts/                         # New - Helper scripts
│   ├── setup_silver.sh             # Setup script (Linux/Mac)
│   └── setup_silver.bat            # Setup script (Windows)
├── Templates/                       # New - Template files
│   └── APPROVAL_TEMPLATE.md        # Approval workflow template
└── Logs/                            # Audit logs (existing)
```

### 🤖 New Skills
- **Skill 05**: EmailManagement - Draft and send emails via MCP
- **Skill 06**: LinkedInAutomation - Generate and schedule LinkedIn content
- **Skill 07**: DomainClassification - Automatic personal/business classification

## 🚀 Quick Start Guide

### Prerequisites
- Python 3.13 or higher
- Pip package manager
- Node.js (for Email MCP server)
- Python libraries (see requirements.txt)

### Initial Setup
1. Review and update configuration files in `./Config/`
2. Run the setup validation:
   ```bash
   # Navigate to the vault directory
   cd AI_Employee_Vault

   # Run Silver tier setup
   bash Scripts/setup_silver.sh  # On Linux/Mac
   # or
   Scripts\setup_silver.bat      # On Windows
   ```

### Running the System

#### 1. Start MCP Servers
First, start the MCP servers that handle external actions:
```bash
# Email MCP Server
cd mcp-servers/email-mcp
npm install
npm start

# LinkedIn MCP Server
cd mcp-servers/linkedin-mcp
python -m pip install -r requirements.txt
python server.py
```

#### 2. Start Watchers
Run the multi-source watchers:
```bash
python gmail_watcher.py
python whatsapp_watcher.py
python linkedin_watcher.py
python filesystem_watcher.py
```

#### 3. Start Orchestrator (Primary Controller)
Run the main coordination loop:
```bash
# Run continuously (daemon mode)
python orchestrator.py --daemon

# Run once and exit
python orchestrator.py --once

# Run with Silver tier config
python orchestrator.py --config Config/orchestrator.yaml
```

## 📋 Expected Silver Tier Workflow

### 1. Multi-Source Detection
1. **Gmail**: Watcher detects new important email → Creates action item in `/Needs_Action/`
2. **WhatsApp**: Watcher scans for keywords → Creates urgent action in `/Needs_Action/`
3. **LinkedIn**: Watcher monitors engagement → Creates content suggestion
4. **File System**: Legacy watcher continues monitoring `/Inbox/`

### 2. Domain Classification
1. **DomainClassifier** analyzes content and determines Personal/Business/General
2. **Auto-routes** to appropriate subfolder (`/Needs_Action/Personal/` or `/Needs_Action/Business/`)
3. **Uncertain items** routed to `/Needs_Action/General/` for manual classification

### 3. Processing and Planning
1. **Orchestrator** processes items from all subfolders
2. **TaskPlanner** creates plans with enhanced dependency tracking
3. **MCP Integration** when external actions needed

### 4. Approval Workflow (HITL)
1. **External actions** (emails, LinkedIn posts) drafted and saved to `/Pending_Approval/`
2. **Human reviews** drafts in Dashboard
3. **Move to `/Approved/`** to execute, or `/Rejected/` to discard
4. **MCP servers** execute approved actions

### 5. Status Updates
1. **Dashboard.md** updated with multi-source status
2. **Audit logs** maintained for all actions
3. **Metrics** tracked for performance monitoring

## ⚙️ Configuration Files

### `Config/mcp.json`
- MCP server configurations for Email and LinkedIn
- Rate limiting settings
- Approval requirements
- API credentials (not included in version control)

### `Config/watchers.yaml`
- Settings for each watcher (Gmail, WhatsApp, LinkedIn, FileSystem)
- Check intervals and rate limiting
- Keyword scanning patterns
- Privacy and security settings

### `Config/orchestrator.yaml`
- Silver tier orchestrator settings
- Domain classification thresholds
- Approval workflow configurations
- Performance and safety settings

## 🛡️ Safety Features

### Human-in-the-Loop (HITL)
- **All external actions** require explicit human approval
- **No auto-execution** of emails or LinkedIn posts
- **Audit trail** maintained for every action

### Rate Limiting
- **Email**: Max 10/hour, 50/day
- **LinkedIn**: Max 5 posts/day, 20 comments/day
- **API friendly**: Respects service rate limits

### Domain Separation
- **Personal/Business** classification with 80%+ confidence required
- **Appropriate responses** based on domain
- **Separate approval queues** for different domains

## 📊 Dashboard Updates

The Silver tier Dashboard now shows:
- **Multi-source status** (Gmail, WhatsApp, LinkedIn, File System)
- **Approval pipeline** metrics
- **Domain classification accuracy**
- **MCP server health status**

## 🔧 Troubleshooting Common Issues

### Watcher Not Detecting Sources
- Verify configuration in `Config/watchers.yaml`
- Check API credentials and permissions
- Review rate limiting and error logs
- Ensure sufficient permissions for all sources

### MCP Servers Not Responding
- Verify MCP servers are running
- Check network connectivity
- Review authentication credentials
- Check rate limiting status

### Domain Classification Issues
- Review classification confidence scores
- Update Company_Handbook.md with domain indicators
- Fine-tune classification thresholds in orchestrator config
- Check for misclassified items in General folder

## 🚀 Silver Tier Features

### Multi-Source Monitoring
- Continuous monitoring across Gmail, WhatsApp, LinkedIn, and File System
- Intelligent prioritization based on content analysis
- Context-aware responses

### MCP Integration
- Safe execution of external actions through Model Context Protocol
- Comprehensive approval workflows
- Detailed audit logging

### Enhanced Planning
- Multi-step plans with dependency tracking
- Cross-domain awareness
- Business rule compliance

## 🏅 Silver Tier Success Metrics

- [ ] Multi-source watchers operational (Gmail, WhatsApp, LinkedIn)
- [ ] Domain classification accuracy >90%
- [ ] Approval workflows functional (draft → pending → execute)
- [ ] MCP servers integrated and responsive
- [ ] Dashboard shows multi-source status
- [ ] All safety features operational
- [ ] Rate limiting enforced
- [ ] Zero unauthorized external actions

For additional support, consult the log files or refer to the `Company_Handbook.md` for operational procedures.

---
*Atlas Digital FTE - Silver Tier v2.0*
*Built for reliability, transparency, and safety*