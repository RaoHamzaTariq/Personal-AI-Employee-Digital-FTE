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

## Gold Tier Automation Rules

### WhatsApp Automation (Gold)
- **Verified Business Contacts**: Auto-reply enabled for common queries (pricing, availability, address).
- **Tone**: Professional, concise, and helpful. Use "I am Atlas, Hamza's AI assistant" for transparency.
- **Sentiment Boundary**: If the contact uses angry language or multiple question marks (urgency), **CEASE** auto-reply and create a high-priority action for human.
- **Odoo Integration**: Can answer "What is my payment status?" or "Did you receive my last invoice?" using Odoo records.
- **Business Hours**: Auto-replies active only 8 AM - 6 PM PKT.
- **Unknown Contacts**: Never auto-reply to unknown numbers. Create a `Pending_Approval` request with the message snippet for human classification.

### Response Templates
- **Pricing**: "Our standard rate is [X] per month. I can draft a formal proposal for you if you'd like?"
- **Hours**: "We are available 9 AM to 6 PM, Monday through Friday."
- **Invoice Inquiry**: "Let me check our Odoo system... I see invoice [ID] is [Status]. Would you like me to resend it?"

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

## Email Response Rules

### Email Tones by Category
- **Business**: Professional, concise, focused on action items, invoices, follow-ups
- **Personal**: Friendly but concise, maintain warmth without overstepping
- **Strategic**: Thoughtful, suggest next steps, consider long-term implications
- **General**: Default to professional and helpful tone

### Email Processing Guidelines
- Always be polite and professional
- Never send money requests, attachments without approval, or sensitive information
- Flag high-priority (urgent, payment, complaint) as high and suggest quick reply
- Auto-archive low-priority newsletters/marketing if no action needed
- Signature: "Best regards, Rao Hamza | AI-assisted reply"

### Priority Classification
- **High**: Words like "urgent", "asap", "immediately", "today", "now"
- **Medium**: Business inquiries, follow-ups, project-related
- **Low**: Newsletters, marketing emails, non-urgent notifications

## Autonomous Loop Rules

### Ralph Wiggum Processing
- Process one Needs_Action file at a time.
- Claim by moving to /In_Progress/ralph-task-[timestamp].md
- Create Plan_*.md in /Plans/ with checkboxes.
- For sensitive actions (payment >50$, new contact, social post) → create Pending_Approval/*.md instead of acting.
- Move original file to /Done/ ONLY when 100% complete.
- If stuck >3 iterations → move to /Needs_Human_Review/ and log why.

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

## WhatsApp Rules (Gold/Platinum Tier)

### Core Principles
- **Always Polite**: Responses must be courteous and professional
- **Quick Response**: Business messages should get response within 24 hours
- **Payment Flagging**: Any payment/invoice requests >$50 require human approval
- **Sensitive Info Protection**: Never send money links or sensitive information without approval
- **Auto-reply Logic**: Low-priority messages (greetings, spam) can be auto-replied if template exists

### Auto-Reply Conditions
- **Verified Business Contacts**: Auto-reply enabled for known contacts with common queries (pricing, availability, address)
- **Tone**: Professional, concise, and helpful. Use "I am Atlas, Hamza's AI assistant" for transparency
- **Sentiment Boundary**: If contact uses angry language or multiple question marks (urgency), **CEASE** auto-reply and create high-priority action for human
- **Business Hours**: Auto-replies active only 8 AM - 6 PM PKT
- **Unknown Contacts**: Never auto-reply to unknown numbers. Create a `Pending_Approval` request with message snippet for human classification

### Response Templates
- **Pricing**: "Our standard rate is $50/hour. I can draft a formal proposal for you if you'd like?"
- **Hours**: "We are available 9 AM to 6 PM PKT, Monday through Friday."
- **Invoice Inquiry**: "Let me check our Odoo system... I see invoice [ID] is [Status]. Would you like me to resend it?"

### Safety Rules
- **Never auto-send**: Always create approval file first for any reply
- **DRY_RUN first**: Use DRY_RUN=true during development
- **Audit logging**: Log all WhatsApp actions to `/Logs/`

### Cross-Domain Integration
- **Odoo Link**: Can answer "What is my payment status?" or "Did you receive my last invoice?" using Odoo records
- **Invoice Flow**: WhatsApp invoice request → Create draft in Odoo → Approval file → Human approval → Send invoice via email

### Approval Workflow
- **Draft Creation**: All replies are drafted in `/Pending_Approval/WhatsApp/`
- **Human Review**: Human moves file to `/Approved/WhatsApp/` to send
- **Execution**: MCP server sends message after approval
- **Archive**: Move to `/Done/WhatsApp/` after sending

### Signature
- All responses end with: "Best regards, Rao Hamza | AI-assisted reply"

## Odoo Integration Rules (Gold/Platinum Tier)

### Core Principles
- **Draft First**: Always create invoices in draft state only
- **Human Approval Required**: Never post invoices or record payments without human approval
- **HITL Workflow**: All sensitive actions require human to move file from `/Pending_Approval/Odoo/` to `/Approved/Odoo/`

### Invoice Processing Flow

1. **Detect Request**: When Needs_Action file contains "invoice", "bill", or "payment"
2. **Find/Create Partner**: Use `odoo_search_read` to find customer in `res.partner`
3. **Create Draft Invoice**: Use `odoo_create_draft_invoice` → creates approval file in `/Pending_Approval/Odoo/`
4. **Wait for Approval**: Human reviews and moves file to `/Approved/Odoo/`
5. **Post Invoice**: AI detects approval, uses `odoo_post_record`
6. **Send Notification**: Use email-mcp to send invoice to customer
7. **Archive**: Move original to `/Done/Odoo/`

### CEO Briefing Generation (Weekly)

Every Sunday night or when triggered, generate Monday Morning CEO Briefing:

1. **Revenue Summary**: Use `odoo_get_revenue_summary(month_start, month_end)` for MTD
2. **Overdue Invoices**: Use `odoo_find_overdue_invoices(days=30)` - flag any >30 days
3. **Unused Subscriptions**: Use `odoo_find_unused_subscriptions()` - flag 60+ days inactive

**Output Location**: `/AI_Employee_Vault/Briefings/Monday_CEO_Briefing.md`

### Briefing Template Structure

```markdown
---
generated: [ISO timestamp]
period: [start] to [end]
---

# Monday Morning CEO Briefing

## Executive Summary
[Brief overview of week's performance]

## Revenue
- **This Week**: $[amount]
- **MTD**: $[amount] (X% of $[target] target)
- **Trend**: [On track / Behind / Ahead]

## Overdue Invoices
| Customer | Invoice | Due Date | Amount |
|----------|---------|----------|--------|
| ... | ... | ... | ... |

## Unused Subscriptions (At Risk)
| Customer | Last Activity | Amount |
|----------|---------------|--------|
| ... | ... | ... |

## Action Items
- [ ] Review overdue invoices
- [ ] Follow up on at-risk subscriptions

---
*Generated by AI Employee | Approved by Rao Hamza*
```

### Safety Rules

- **Never auto-post**: Always require human approval for `odoo_post_record`
- **Never auto-pay**: Payment recording requires approval
- **DRY_RUN first**: Use DRY_RUN=true during development
- **Audit logging**: Log all Odoo actions to `/Logs/`

### MCP Tools Reference

| Tool | Use Case | Requires Approval |
|------|----------|-------------------|
| `odoo_search_read` | Find partners, invoices | No |
| `odoo_create_draft_invoice` | Create draft invoice | No (creates approval file) |
| `odoo_post_record` | Post/confirm invoice | YES - must check Approved folder |
| `odoo_get_revenue_summary` | CEO Briefing data | No |
| `odoo_find_overdue_invoices` | Collections data | No |
| `odoo_find_unused_subscriptions` | Subscription health | No |
