# 🚀 HamzAI Gold Tier: Complete Setup Guide

This comprehensive guide walks you through deploying your autonomous Digital FTE. Follow each phase sequentially for a production-ready installation.

> **⚠️ Important**: Complete each phase before proceeding to the next. This ensures system stability and security.

---

---

## 📋 Pre-Installation Checklist

Before beginning, ensure you have:
- [ ] Administrative access to your system
- [ ] Stable internet connection (50+ Mbps recommended)
- [ ] Access to all platform accounts you want to integrate
- [ ] 2-4 hours for complete setup
- [ ] Basic familiarity with command line operations

---

## 🏗️ Phase 1: Infrastructure & Prerequisites

Before initiating the set up, ensure your host environment meets the following granular specifications. This ensures the multi-threaded Orchestrator and multiple Playwright browser instances have sufficient headroom.

### 💻 Hardware Requirements

| Component | Minimum | Recommended | Notes |
|-----------|---------|-------------|-------|
| **CPU** | 4 Cores | 8+ Cores | More cores = better multi-platform performance |
| **RAM** | 8GB | 16GB | Each browser instance uses 300-500MB |
| **Storage** | 10GB SSD | 50GB NVMe | For database + logs + browser profiles |
| **Network** | 10 Mbps | 50+ Mbps | For real-time platform sync |
| **OS** | See below | Latest version | 64-bit required |

#### Operating System Support
- **Windows**: 10 Pro/Enterprise (for Docker Desktop)
- **Linux**: Ubuntu 22.04 LTS or newer
- **macOS**: 12.0 (Monterey) or newer

### 🛠️ Software Prerequisites

| Software | Version | Download Link | Purpose |
|----------|---------|---------------|---------|
| **Python** | 3.13+ | [python.org](https://www.python.org/downloads/) | Core runtime |
| **Node.js** | 20+ | [nodejs.org](https://nodejs.org/) | MCP server dependencies |
| **Docker Desktop** | Latest | [docker.com](https://www.docker.com/products/docker-desktop/) | Odoo 17 container |
| **Git** | 2.30+ | [git-scm.com](https://git-scm.com/) | Version control |
| **Visual C++** | 2019+ | Windows only | Playwright dependency |

> **Note**: On Windows, run all commands in PowerShell as Administrator

---

## 🏗️ Phase 2: Repository & Dependency Setup

### Step 1: Clone Repository
```bash
# Clone the repository
git clone https://github.com/RaoHamzaTariq/Personal-AI-Employee-Digital-FTE.git
cd Personal-AI-Employee-Digital-FTE

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### Step 2: Install Dependencies
```bash
# Upgrade pip
python -m pip install --upgrade pip

# Install core dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### Step 3: Verify Installation
```bash
# Test basic functionality
python -c "import orchestrator; print('✅ Core modules imported successfully')"

# Check Playwright
python -c "from playwright.sync_api import sync_playwright; print('✅ Playwright ready')"
```

---

## 🔐 Phase 3: Platform Authentication

### Platform Setup Priority
We recommend this order for optimal experience:
1. **Gmail** - Foundation for email processing
2. **Odoo** - Business operations backbone
3. **LinkedIn** - Professional networking
4. **Facebook** - Social media presence
5. **X/Twitter** - Real-time engagement
6. **WhatsApp** - Instant messaging

### 1. Gmail Setup (API Integration)

#### Google Cloud Console Configuration
1. Visit [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project: `HamzAI-FTE-[YourName]`
3. Enable required APIs:
   - Gmail API
   - Google Calendar API (optional)
4. Configure OAuth consent:
   - Type: External
   - App name: HamzAI Digital FTE
   - Support email: Your email
   - Developer contact: Your email

#### Create OAuth Credentials
1. Go to APIs & Services → Credentials
2. Create OAuth Client ID:
   - Application type: Desktop
   - Name: HamzAI Desktop Client
3. Download credentials
4. Rename to `gmail_credentials.json`
5. Place in: `AI_Employee_Vault/Config/`

#### First-Time Authentication
```bash
python hamzai.py login gmail
# Follow the OAuth flow in your browser
```

### 2. Social Platform Setup (Browser Sessions)

#### Session-Based Authentication
HamzAI uses persistent browser sessions to maintain login state:

```bash
# Setup each platform (run one at a time)
python hamzai.py login linkedin
python hamzai.py login facebook
python hamzai.py login x
python hamzai.py login whatsapp
```

#### Authentication Process
1. Browser window opens automatically
2. Log in normally with your credentials
3. Complete any 2FA if required
4. Wait for the main dashboard/feed to load
5. Return to terminal and press **Enter**
6. Session saved to `state_[platform].json`

#### Platform-Specific Notes

**LinkedIn:**
- Use a premium account for best results
- Complete your profile before connecting
- Enable 2FA for security

**Facebook:**
- Ensure you have admin rights to pages you want to manage
- Personal account required (not just business manager)

**X/Twitter:**
- API v2 access recommended
- Elevated access for higher limits

**WhatsApp:**
- WhatsApp Business account preferred
- Keep phone connected to internet
- QR code valid for 2 minutes only

#### Troubleshooting Authentication
- **Session expired**: Run login command again
- **Browser not opening**: Check Playwright installation
- **2FA issues**: Use authenticator app over SMS when possible

---

## 🐳 Phase 4: Odoo ERP Infrastructure

### Docker Setup
```bash
# Start Odoo and PostgreSQL containers
docker-compose up -d

# Verify containers are running
docker ps
# Should show: odoo, postgres containers
```

### Initial Odoo Configuration

#### 1. Database Creation
- Visit: http://localhost:8069
- Master Password: (auto-generated, save this!)
- Database Name: `hamzai_odoo`
- Email: `admin@yourcompany.com`
- Password: [Create strong password]
- Language: English
- Country: Your country

#### 2. Essential Module Installation
Install these modules in order:
1. **Invoicing** - Core financial management
2. **Sales** - Quotation and order management
3. **Contacts** - Customer database
4. **Inventory** - Stock management (if applicable)
5. **Purchase** - Vendor management (if applicable)

#### 3. Basic Configuration
1. **Company Settings**:
   - Settings → Users & Companies → Companies
   - Update your company information
   - Set currency, timezone, address

2. **Chart of Accounts**:
   - Accounting → Configuration → Chart of Accounts
   - Review default accounts
   - Add custom accounts as needed

3. **Taxes**:
   - Accounting → Configuration → Taxes
   - Configure applicable tax rates

#### 4. API Configuration
1. **Create API User**:
   - Settings → Users & Companies → Users
   - Create new user: `hamzai_api`
   - Set strong password
   - Grant access to:
     - Accounting/Billing
     - Sales
     - Contacts

2. **Generate API Key**:
   - Developer Tools → API Keys
   - Generate key for `hamzai_api` user
   - Save key securely (shown only once)

3. **Configure HamzAI**:
   ```bash
   # Edit .env file
   ODOO_URL=http://localhost:8069
   ODOO_DB=hamzai_odoo
   ODOO_USERNAME=hamzai_api
   ODOO_PASSWORD=your_api_password
   ```

#### 5. Test Connection
```bash
python hamzai.py test odoo
# Should show: "✅ Odoo connection successful"
```

---

## ⚙️ Phase 5: Environment Configuration

### Create .env File
Copy the template and configure:
```bash
# Copy template
cp .env.template .env

# Edit with your settings
nano .env  # or use your preferred editor
```

### Configuration Options
```env
# === System Configuration ===
HAMZ_TIER=gold
DRY_RUN=true                    # Keep TRUE during initial testing
VAULT_PATH=./AI_Employee_Vault
LOG_LEVEL=INFO                  # DEBUG, INFO, WARNING, ERROR

# === Platform Integration ===
# Gmail
GMAIL_ENABLED=true
GMAIL_SCAN_INTERVAL=60          # seconds

# LinkedIn
LINKEDIN_ENABLED=true
LINKEDIN_SCAN_INTERVAL=900      # 15 minutes

# Facebook
FACEBOOK_ENABLED=true
FACEBOOK_SCAN_INTERVAL=600      # 10 minutes

# X/Twitter
X_ENABLED=true
X_SCAN_INTERVAL=300             # 5 minutes

# WhatsApp
WHATSAPP_ENABLED=true
WHATSAPP_SCAN_INTERVAL=30       # seconds

# Odoo
ODOO_ENABLED=true
ODOO_URL=http://localhost:8069
ODOO_DB=hamzai_odoo
ODOO_USERNAME=your_api_user
ODOO_PASSWORD=your_api_password

# === AI Configuration ===
CLAUDE_MODEL=claude-3-opus-20240229
MAX_PARALLEL_BROWSERS=3
RESPONSE_TIMEOUT=30

# === Safety Settings ===
REQUIRE_APPROVAL=true
EMERGENCY_STOP_FILE=./AI_Employee_Vault/Config/EMERGENCY_STOP
MAX_DAILY_ACTIONS=1000
```

### Platform-Specific Settings

#### Gmail Configuration
```env
# Gmail API Settings
GMAIL_SCOPES=https://www.googleapis.com/auth/gmail.modify,https://www.googleapis.com/auth/gmail.readonly
GMAIL_TOKEN_PATH=./AI_Employee_Vault/Config/gmail_token.pickle
GMAIL_CREDENTIALS_PATH=./AI_Employee_Vault/Config/gmail_credentials.json

# Processing Rules
GMAIL_AUTO_LABEL=true
GMAIL_ARCHIVE_AFTER_DAYS=30
GMAIL_SPAM_DETECTION=true
```

#### Social Media Settings
```env
# Content Generation
MAX_POST_LENGTH_LINKEDIN=3000
MAX_POST_LENGTH_FACEBOOK=5000
MAX_POST_LENGTH_X=280
MAX_POST_LENGTH_THREAD=2500

# Media Handling
AUTO_GENERATE_IMAGES=false
IMAGE_MAX_SIZE_MB=10
VIDEO_MAX_SIZE_MB=100

# Safety Limits
MAX_CONNECTIONS_PER_DAY_LINKEDIN=50
MAX_COMMENTS_PER_DAY_FACEBOOK=100
MAX_TWEETS_PER_DAY_X=200
```

#### WhatsApp Configuration
```env
# WhatsApp Web Settings
WHATSAPP_SESSION_PATH=./AI_Employee_Vault/Config/whatsapp_session
WHATSAPP_TIMEOUT=60
WHATSAPP_READ_RECEIPTS=true

# Message Templates
WHATSAPP_USE_TEMPLATES=true
WHATSAPP_TEMPLATE_LANGUAGE=en
WHATSAPP_BUSINESS_PROFILE=true
```

#### Odoo Integration
```env
# Odoo API Settings
ODOO_JSONRPC_URL=/jsonrpc
ODOO_TIMEOUT=30
ODOO_RETRY_ATTEMPTS=3

# Module Configuration
ODOO_INVOICING_MODULE=true
ODOO_SALES_MODULE=true
ODOO_INVENTORY_MODULE=false  # Enable if needed
ODOO_PURCHASE_MODULE=false   # Enable if needed

# Sync Settings
ODOO_SYNC_INTERVAL=300       # 5 minutes
ODOO_BATCH_SIZE=50
```

---

## 🏃 Phase 6: Testing & Validation

### Step 1: System Health Check
```bash
# Check all components
python hamzai.py pulse

# Expected output:
# ✅ Gmail: Connected
# ✅ LinkedIn: Connected
# ✅ Facebook: Connected
# ✅ X/Twitter: Connected
# ✅ WhatsApp: Connected
# ✅ Odoo: Connected
# ✅ System: Healthy
```

### Step 2: Individual Platform Tests
```bash
# Test each platform separately
python hamzai.py test gmail
python hamzai.py test linkedin
python hamzai.py test facebook
python hamzai.py test x
python hamzai.py test whatsapp
python hamzai.py test odoo
```

### Step 3: Dry Run Simulation
```bash
# Run once in dry-run mode
python orchestrator.py --once --dry-run

# Check logs
tail -f AI_Employee_Vault/Logs/hamz_orchestrator.log
```

**What to look for:**
- No error messages
- Platform connections successful
- Items detected (if any exist)
- Actions logged but not executed (due to dry-run)

### Step 4: Vault Structure Verification
Check that these directories exist:
```
AI_Employee_Vault/
├── Needs_Action/
│   ├── Business/
│   ├── Personal/
│   └── Strategic/
├── Pending_Approval/
│   ├── Email/
│   ├── LinkedIn/
│   ├── Facebook/
│   ├── X/
│   └── WhatsApp/
├── Approved/
├── Done/
├── In_Progress/
├── Config/
└── Logs/
```

## 🚀 Phase 7: Going Live

### Option 1: Development Mode (Foreground)
```bash
# Run in terminal (visible output)
python orchestrator.py --daemon --no-detach
```

### Option 2: Production Mode (Background)
```bash
# Linux/Mac - Using systemd
sudo systemctl enable hamzai
sudo systemctl start hamzai

# Or using screen/tmux
screen -S hamzai
python orchestrator.py --daemon
# Press Ctrl+A, D to detach

# Windows - Using Task Scheduler
# See: DOCS/WINDOWS_SERVICE_SETUP.md
```

### Option 3: Docker Deployment
```bash
# Build container
docker build -t hamzai:latest .

# Run container
docker run -d \
  --name hamzai \
  --restart unless-stopped \
  -v $(pwd)/AI_Employee_Vault:/app/AI_Employee_Vault \
  -v $(pwd)/.env:/app/.env \
  hamzai:latest
```

---

## 🛡️ Phase 8: Safety & Monitoring

### The Gradual Rollout Strategy

#### Week 1: Observation Mode
- Keep `DRY_RUN=true`
- Monitor `Pending_Approval` folder
- Review AI-generated drafts
- Adjust prompts and settings based on quality

#### Week 2: Limited Approval
- Approve 10% of suggestions
- Monitor execution results
- Fine-tune approval criteria

#### Week 3: Increased Automation
- Approve 50% of suggestions
- Enable auto-approval for low-risk actions

#### Week 4: Full Automation
- Disable dry-run mode
- Enable full automation with oversight

### Safety Controls

#### 1. Emergency Stop
```bash
# Immediate stop (works within 30 seconds)
echo "STOP" > AI_Employee_Vault/Config/EMERGENCY_STOP

# Resume operations
rm AI_Employee_Vault/Config/EMERGENCY_STOP
```

#### 2. Platform Isolation
```bash
# Temporarily disable a platform
export DISABLE_LINKEDIN=true
python orchestrator.py --daemon

# Re-enable
unset DISABLE_LINKEDIN
```

#### 3. Rate Limiting
Automatic rate limiting is enforced:
- Gmail: 500 emails/day
- LinkedIn: 50 connections/day
- Facebook: 100 posts/day
- X: 200 tweets/day
- WhatsApp: 1000 messages/day

### Monitoring Dashboard

#### Key Metrics to Track
```bash
# Daily summary
python hamzai.py stats --daily

# Platform performance
python hamzai.py stats --platform linkedin

# Error analysis
python hamzai.py stats --errors
```

#### Log Analysis
```bash
# Recent errors
grep ERROR AI_Employee_Vault/Logs/hamz_orchestrator.log | tail -20

# Platform-specific issues
grep "LINKEDIN" AI_Employee_Vault/Logs/hamz_orchestrator.log | grep -i error

# Performance metrics
grep "took" AI_Employee_Vault/Logs/hamz_orchestrator.log | tail -10
```

### Backup Strategy

#### Daily Backup Script
```bash
#!/bin/bash
# Save as backup.sh
DATE=$(date +%Y%m%d)
tar -czf "hamzai_backup_$DATE.tar.gz" \
  AI_Employee_Vault/Config/ \
  AI_Employee_Vault/Playbooks/ \
  .env

# Keep only last 7 days
find . -name "hamzai_backup_*.tar.gz" -mtime +7 -delete
```

#### Automated Backup
```bash
# Add to crontab (Linux/Mac)
0 2 * * * /path/to/backup.sh

# Windows Task Scheduler
# Run daily at 2 AM
```

---

## 📚 Next Steps

### Immediate Actions (First Week)
1. **[Monitor the System](WATCHERS_GUIDE.md)** - Understand how sentinels work
2. **[Review Approval Workflow](APPROVAL_WORKFLOW.md)** - Master Human-in-the-Loop governance
3. **[Check Platform Guides](INDEX.md)** - Deep-dive into specific platforms

### Optimization (Second Week)
1. **[Architecture Deep-Dive](ARCHITECTURE.md)** - Understand internal workings
2. **[CEO Briefing Setup](CEO_BRIEFING_GUIDE.md)** - Configure strategic reports
3. **[Troubleshooting Guide](TROUBLESHOOTING_GUIDE.md)** - Handle common issues

### Advanced Configuration (Third Week)
1. **[MCP Servers Guide](MCP_SERVERS_GUIDE.md)** - Extend functionality
2. **[Testing Procedures](TESTING_GUIDE.md)** - Validate performance
3. **[Platform-Specific Guides](INDEX.md)** - Optimize each platform

### Getting Help
- **Documentation**: [Complete Index](INDEX.md)
- **FAQ**: [Common Questions](FAQ.md)
- **Features**: [Capability Matrix](FEATURES_MATRIX.md)
- **Issues**: Report on GitHub

---

## ✅ Setup Completion Checklist

- [ ] All platforms connected and tested
- [ ] Odoo ERP configured
- [ ] Dry-run mode tested
- [ ] Safety controls verified
- [ ] Monitoring dashboard active
- [ ] Backup strategy implemented
- [ ] Emergency procedures tested
- [ ] Team trained on approval workflow

**Estimated Setup Time**: 2-4 hours
**Estimated Testing Period**: 1-2 weeks

---

*Welcome to the future of business automation! Your Digital FTE is now ready to work 24/7.*
