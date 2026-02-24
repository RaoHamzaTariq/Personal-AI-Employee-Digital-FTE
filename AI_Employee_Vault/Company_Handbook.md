# Company Handbook - Silver Tier

## Domain Classification Rules

### Personal Domain
- Family-related content
- Personal finance (non-business)
- Health/medical information
- Home maintenance
- Personal relationships
- Personal hobbies/interests
- Keywords: "family", "spouse", "kids", "home", "personal", "private", "health", "medical", "doctor", "appointment", "vacation", "trip"

### Business Domain
- Client communications
- Work-related projects
- Business finances
- Professional networking
- Company operations
- Sales/revenue discussions
- Keywords: "client", "customer", "revenue", "sales", "project", "business", "company", "employee", "meeting", "schedule", "work", "order", "quote", "contract", "proposal"

### General Domain
- Unclear classification (confidence <80%)
- Mixed personal/business content
- Technical issues requiring human review
- Content that doesn't fit clear categories

## Silver Tier Safety Rules

### Email Safety
- **NEVER** send to new contacts without approval
- **ALWAYS** include signature: "Sent by Atlas AI on behalf of [Your Name]"
- **DRAFT FIRST** for all replies >100 words
- **RATE LIMIT**: Max 10 emails/hour, max 50/day

### LinkedIn Safety
- **BUSINESS ONLY** - no personal LinkedIn automation
- **APPROVE EVERY POST** - no auto-publishing
- **NO DM AUTOMATION** - replies only, no cold outreach
- **RATE LIMIT**: Max 5 posts/day, max 20 comments/day

### WhatsApp Safety
- **READ-ONLY** in Silver tier - monitoring only
- **NO AUTO-REPLIES** - human handles all responses
- **KEYWORD TRIGGER**: Only "urgent", "invoice", "payment", "asap" create actions
- **PRIVACY**: Never log message content, only metadata and keywords

### Domain Classification Rules
- **Personal**: Family emails, personal WhatsApp, non-work files
- **Business**: Client emails, LinkedIn, work-related WhatsApp, business documents
- **UNCERTAIN** (confidence <80%): Route to /Needs_Action/General/ for manual sort

## Approval Process

### For External Actions
1. Draft created in /Pending_Approval/[Type]/
2. Human reviews and approves
3. Moved to /Approved/[Type]/
4. MCP server executes action
5. Confirmation logged, originals moved to /Done/

### Risk Assessment
- **Low Risk** (0-29): Basic review, faster processing
- **Medium Risk** (30-69): Standard approval process
- **High Risk** (70-100): Senior approval required, 4-hour expiry

## Priority System

### Priority Levels
- **Low**: Routine tasks, can wait
- **Normal**: Standard business tasks
- **High**: Important business matters
- **Urgent**: Time-sensitive matters requiring immediate attention

### Priority Factors
- Source priority: WhatsApp > Gmail > LinkedIn > File
- Urgent keywords: "urgent", "asap", "deadline", "immediately", "today", "now"
- Age factor: Older items gain priority over time
- Business domain bonus during business hours (8 AM - 6 PM)

## Emergency Procedures

### If Rate Limits Exceeded:
1. Pause affected watcher for 1 hour
2. Queue actions locally in /Needs_Action/Queue/
3. Notify human via Dashboard
4. Resume with reduced frequency

### If Domain Classification Uncertain:
1. Route to /Needs_Action/General/
2. Flag with "REQUIRES_MANUAL_CLASSIFICATION"
3. Human moves to correct folder
4. Log for model improvement

### If System Overloaded:
1. Process urgent items first
2. Queue normal items
3. Notify human of processing delays
4. Resume normal operations when load decreases
