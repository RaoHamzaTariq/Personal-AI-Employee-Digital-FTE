# 👁️ HamzAI Watchers: Complete Technical Guide

Watchers are HamzAI's sensory system - they monitor platforms, detect changes, and execute approved actions. This guide covers architecture, configuration, and optimization.

---

## 🎯 Watcher Overview

### What Watchers Do
1. **Monitor**: Continuously scan platforms for new activity
2. **Analyze**: Process and categorize detected items
3. **Queue**: Create action items in the Vault
4. **Execute**: Perform approved actions
5. **Report**: Log all activities

### Watcher Types
- **API Watchers**: Use official APIs (Gmail, Odoo)
- **Browser Watchers**: Use Playwright automation (Social platforms)
- **Hybrid Watchers**: Combine both methods

---

## 🔄 The Sentinel Lifecycle

### Detailed Execution Flow
```mermaid
graph TD
    A[Start Cycle] --> B{Health Check}
    B -->|Healthy| C[Check Rate Limits]
    B -->|Unhealthy| Z[Enter Recovery Mode]
    C -->|Under Limit| D[Fetch New Items]
    C -->|At Limit| W[Wait & Retry]
    D --> E{Deduplication Check}
    E -->|New Item| F[Create Vault Entry]
    E -->|Duplicate| G[Skip Item]
    F --> H[Update State]
    H --> I[Scan for Approved Actions]
    I -->|Found| J[Execute Action]
    I -->|Empty| K[Sleep Interval]
    J --> L[Verify Success]
    L -->|Success| M[Archive to Done]
    L -->|Failed| N[Retry or Log Error]
    M --> K
    N --> K
    K --> A
```

---

## 🔧 Platform-Specific Configurations

### Gmail Watcher

#### Technical Details
- **API**: Gmail REST API v1
- **Authentication**: OAuth 2.0
- **Monitoring**: Push notifications + polling
- **Rate Limit**: 250 quota units/second

#### Configuration Options
```json
{
  "gmail_watcher": {
    "enabled": true,
    "scan_interval": 60,
    "batch_size": 50,
    "labels_to_monitor": ["INBOX", "UNREAD"],
    "auto_label_rules": {
      "invoices": ["invoice", "payment", "bill"],
      "support": ["help", "support", "issue"],
      "sales": ["pricing", "quote", "demo"]
    },
    "response_templates": {
      "acknowledgment": "Thanks for reaching out...",
      "pricing": "Please find our pricing attached..."
    }
  }
}
```

#### Advanced Features
1. **Smart Categorization**
   - Analyzes email content
   - Suggests appropriate labels
   - Routes to correct vault section

2. **Thread Management**
   - Maintains conversation context
   - Groups related emails
   - Tracks response status

3. **Attachment Processing**
   - Extracts text from PDFs
   - Processes invoice attachments
   - Validates document types

### LinkedIn Watcher

#### Technical Details
- **Method**: Browser automation + API
- **Authentication**: Session cookies
- **Capabilities**: Posts, messages, connections
- **Rate Limits**: 100 connections/week (recommended)

#### Configuration
```json
{
  "linkedin_watcher": {
    "enabled": true,
    "scan_interval": 900,
    "browser_profile": "./Config/linkedin_session",
    "auto_actions": {
      "accept_connections": false,
      "send_thank_you": true,
      "endorse_skills": false
    },
    "content_rules": {
      "max_post_length": 3000,
      "hashtag_limit": 5,
      "mention_limit": 3
    }
  }
}
```

#### Content Creation Features
1. **Post Generation**
   - Industry-specific content
   - Trending topic integration
   - Optimal timing suggestions

2. **Connection Management**
   - Personalized request messages
   - Industry-based targeting
   - Follow-up sequences

3. **Analytics Tracking**
   - Post engagement metrics
   - Profile view increases
   - Connection acceptance rates

### Facebook Watcher

#### Technical Details
- **Method**: Browser automation
- **Scope**: Pages (not personal profiles)
- **Features**: Posts, comments, messages
- **Limitations**: No ad management

#### Page Management
```json
{
  "facebook_watcher": {
    "enabled": true,
    "scan_interval": 600,
    "pages": ["page_id_1", "page_id_2"],
    "auto_responses": {
      "enabled": true,
      "response_delay": 300,
      "keywords": {
        "price": "Please DM for pricing",
        "hours": "We're open 9-5 EST",
        "phone": "Call us at 555-0123"
      }
    }
  }
}
```

#### Community Management
1. **Comment Moderation**
   - Auto-hide spam comments
   - Respond to FAQs
   - Escalate negative feedback

2. **Message Handling**
   - Instant acknowledgment
   - FAQ automation
   - Human handoff for complex issues

3. **Content Scheduling**
   - Optimal posting times
   - Content calendar integration
   - Performance tracking

### X/Twitter Watcher

#### Technical Details
- **API**: v2 with elevated access
- **Features**: Tweets, mentions, DMs
- **Rate Limit**: 500K tweets/month (Essential)
- **Real-time**: 5-second polling

#### Tweet Management
```json
{
  "x_watcher": {
    "enabled": true,
    "scan_interval": 5,
    "auto_engagement": {
      "like_mentions": true,
      "retweet_relevant": false,
      "follow_customers": false
    },
    "content_rules": {
      "max_tweet_length": 280,
      "thread_length": 10,
      "hashtag_strategy": "relevant"
    }
  }
}
```

#### Engagement Features
1. **Mention Monitoring**
   - Brand mention alerts
   - Sentiment analysis
   - Response drafting

2. **Trend Participation**
   - Industry trend identification
   - Safe trend participation
   - Hashtag optimization

3. **Thread Creation**
   - Multi-tweet stories
   - Automatic numbering
   - Engagement tracking

### WhatsApp Watcher

#### Technical Details
- **Method**: WhatsApp Web automation
- **Scope**: Business accounts
- **Features**: Messages, media, status
- **Limitation**: No group management

#### Business Messaging
```json
{
  "whatsapp_watcher": {
    "enabled": true,
    "scan_interval": 30,
    "business_profile": {
      "description": "Your business description",
      "email": "contact@company.com",
      "address": "Business address",
      "website": "https://company.com"
    },
    "auto_responses": {
      "welcome": "Thanks for contacting us!",
      "away": "We're currently away...",
      "hours": "Mon-Fri 9-5 EST"
    }
  }
}
```

#### Messaging Features
1. **Template Messages**
   - Pre-approved formats
   - Quick replies
   - Personalized variables

2. **Media Handling**
   - Image optimization
   - Document sharing
   - Voice note transcription

3. **Business Hours**
   - Away messages
   - Auto-scheduling
   - Timezone awareness

### Odoo Watcher

#### Technical Details
- **API**: JSON-RPC 2.0
- **Scope**: Full ERP integration
- **Features**: Invoices, customers, inventory
- **Rate**: Real-time sync

#### ERP Integration
```json
{
  "odoo_watcher": {
    "enabled": true,
    "sync_interval": 300,
    "modules": {
      "invoicing": true,
      "sales": true,
      "inventory": false,
      "purchase": false
    },
    "automation": {
      "auto_invoice": true,
      "payment_reminders": true,
      "stock_alerts": false
    }
  }
}
```

#### Business Automation
1. **Invoice Generation**
   - Automatic from emails
   - Payment tracking
   - Reminder sequences

2. **Customer Management**
   - Lead to customer conversion
   - Contact synchronization
   - Activity tracking

3. **Financial Reporting**
   - Revenue tracking
   - Expense categorization
   - Profit analysis

---

## ⚙️ Configuration Management

### Environment Variables
```bash
# Platform Enablement
ENABLE_GMAIL=true
ENABLE_LINKEDIN=true
ENABLE_FACEBOOK=true
ENABLE_X=true
ENABLE_WHATSAPP=true
ENABLE_ODOO=true

# Scan Intervals (seconds)
GMAIL_INTERVAL=60
LINKEDIN_INTERVAL=900
FACEBOOK_INTERVAL=600
X_INTERVAL=5
WHATSAPP_INTERVAL=30
ODOO_INTERVAL=300

# Performance Tuning
MAX_PARALLEL_BROWSERS=3
BROWSER_TIMEOUT=30
RETRY_ATTEMPTS=3
BACKOFF_FACTOR=2
```

### Platform-Specific Settings

#### Gmail Advanced
```bash
# Filtering
GMAIL_LABELS="INBOX,UNREAD"
GMAIL_EXCLUDE_LABELS="SPAM,TRASH"
GMAIL_QUERY="is:unread -is:spam"

# Processing
GMAIL_BATCH_SIZE=50
GMAIL_MAX_RESULTS=100
GMAIL_INCLUDE_SPAM=false
```

#### Social Media Advanced
```bash
# Content
MAX_POST_LENGTH_LINKEDIN=3000
MAX_POST_LENGTH_FACEBOOK=5000
MAX_TWEET_LENGTH=280
MAX_THREAD_LENGTH=25

# Engagement
AUTO_LIKE=false
AUTO_FOLLOW=false
AUTO_RETWEET=false
RESPONSE_DELAY=300
```

#### WhatsApp Advanced
```bash
# Business Profile
WHATSAPP_BUSINESS=true
WHATSAPP_CATALOG=true
WHATSAPP_PAYMENTS=false

# Messaging
WHATSAPP_READ_RECEIPTS=true
WHATSAPP_TYPING_INDICATOR=true
WHATSAPP_VOICE_TRANSCRIPTION=true
```

---

## 📊 Performance Optimization

### Tuning Guidelines

#### 1. Scan Intervals
- **High Volume**: Reduce interval (more frequent)
- **Low Volume**: Increase interval (save resources)
- **Real-time Needs**: X/Twitter = 5 seconds
- **Batch Processing**: LinkedIn = 15 minutes

#### 2. Resource Management
```python
# Browser Pool Management
MAX_PARALLEL_BROWSERS = min(cpu_cores, 4)
BROWSER_MEMORY_LIMIT = "2GB"
BROWSER_TIMEOUT = 30

# Thread Management
MAX_THREADS = min(platforms_enabled * 2, 12)
THREAD_POOL_SIZE = min(cpu_cores * 2, 16)
```

#### 3. Rate Limit Optimization
```python
# Adaptive Polling
def calculate_interval(platform, last_items):
    if last_items > 50:
        return 30  # Heavy activity
    elif last_items > 10:
        return 300  # Moderate activity
    else:
        return 900  # Light activity
```

### Monitoring Performance

#### Key Metrics
```python
METRICS = {
    "items_per_hour": 0,
    "average_processing_time": 0,
    "error_rate": 0,
    "approval_rate": 0,
    "platform_uptime": 0,
    "memory_usage": 0,
    "cpu_usage": 0
}
```

#### Performance Commands
```bash
# Real-time monitoring
python hamzai.py monitor --real-time

# Platform-specific metrics
python hamzai.py metrics --platform linkedin

# Performance report
python hamzai.py report --period weekly

# Bottleneck analysis
python hamzai.py analyze --performance
```

---

## 🔍 Debugging & Troubleshooting

### Common Issues

#### 1. Authentication Failures
**Symptoms**: "Session expired" errors
**Solutions**:
```bash
# Re-authenticate platform
python hamzai.py login [platform]

# Check credentials
python hamzai.py verify [platform]

# Reset platform state
python hamzai.py reset [platform]
```

#### 2. Rate Limiting
**Symptoms**: "Too many requests" errors
**Solutions**:
```bash
# Increase scan interval
export LINKEDIN_INTERVAL=1800  # 30 minutes

# Enable rate limit backoff
export RATE_LIMIT_BACKOFF=true

# Reduce batch size
export BATCH_SIZE=10
```

#### 3. Memory Issues
**Symptoms**: High RAM usage, system slowdown
**Solutions**:
```bash
# Limit browser instances
export MAX_PARALLEL_BROWSERS=2

# Enable memory cleanup
export BROWSER_MEMORY_CLEANUP=true

# Reduce browser cache
export BROWSER_CACHE_SIZE=100MB
```

### Debug Mode
```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
export DEBUG_PLATFORM=linkedin

# Run with verbose output
python orchestrator.py --daemon --verbose

# Platform-specific debug
python hamzai.py debug --platform facebook
```

### Log Analysis
```bash
# Recent errors
tail -f AI_Employee_Vault/Logs/hamz_orchestrator.log | grep ERROR

# Platform-specific logs
tail -f AI_Employee_Vault/Logs/linkedin_watcher.log

# Performance issues
grep "took" AI_Employee_Vault/Logs/*.log | sort -nr

# Authentication issues
grep -i "auth\|login\|token" AI_Employee_Vault/Logs/*.log
```

---

## 🔧 Advanced Configuration

### Custom Watcher Development

#### 1. Create New Watcher
```python
from Watchers.base_watcher import BaseWatcher

class CustomWatcher(BaseWatcher):
    def __init__(self, config, vault_path):
        super().__init__(config, vault_path)
        self.platform = "custom"

    async def authenticate(self):
        # Authentication logic
        return True

    async def scan(self):
        # Scanning logic
        return items

    async def execute(self, action):
        # Execution logic
        return success
```

#### 2. Register Watcher
```python
# In orchestrator.py
from Watchers.custom_watcher import CustomWatcher

WATCHERS = {
    'gmail': GmailWatcher,
    'linkedin': LinkedInWatcher,
    'custom': CustomWatcher,  # Add here
}
```

### Integration Patterns

#### Webhook Integration
```python
# For real-time updates
async def webhook_handler(request):
    event = await request.json()
    await process_webhook_event(event)
    return {"status": "ok"}
```

#### API Polling Optimization
```python
# Smart polling with backoff
async def smart_poll(interval, max_interval):
    current_interval = interval
    while True:
        items = await scan()
        if items:
            current_interval = interval  # Reset
        else:
            current_interval = min(current_interval * 2, max_interval)
        await asyncio.sleep(current_interval)
```

---

## 📈 Performance Benchmarks

### Platform Performance
| Platform | Items/Hour | Latency | Memory | Reliability |
|----------|------------|---------|--------|-------------|
| Gmail | 500 | 2s | 100MB | 99.9% |
| LinkedIn | 100 | 15s | 300MB | 95% |
| Facebook | 200 | 10s | 250MB | 97% |
| X/Twitter | 1000 | 5s | 150MB | 98% |
| WhatsApp | 800 | 3s | 200MB | 99% |
| Odoo | 1000 | 1s | 80MB | 99.9% |

### Scaling Limits
- **Maximum Platforms**: 6 (Gold Tier)
- **Maximum Items/Day**: 10,000 total
- **Maximum Browsers**: 4 concurrent
- **Maximum Memory**: 2GB recommended
- **Maximum Storage**: 1GB/day with full logging

---

*For platform-specific troubleshooting, see individual platform guides in their respective directories.*