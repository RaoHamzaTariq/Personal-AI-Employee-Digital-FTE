---
name: gmail-responder
description: Autonomously analyze and draft Gmail replies for pending emails in Needs_Action/. Creates approval files in Pending_Approval/ instead of asking user. Follows handbook rules.
---

# Gmail Responder Skill

Use this skill when you need to autonomously analyze and draft Gmail responses for pending emails in Needs_Action/ folder. This skill creates approval files instead of asking user for input, following the Gold Tier autonomous pattern.

## When to Use This Skill

Use when HamzAI needs to:
- (1) Process email files in `AI_Employee_Vault/Needs_Action/` without user interaction
- (2) Autonomously draft email responses following Company_Handbook.md rules
- (3) Create approval files in `Pending_Approval/` for human review
- (4) Follow automated email response workflow with proper classification

## Workflow

### 1. Email Response Creation (Autonomous Mode)
When responding to an existing email in the vault:
1. Read the email file fully (YAML frontmatter + content) from `AI_Employee_Vault/Needs_Action/`
2. Analyze category (business/general/personal/strategic) from subfolder path or content
3. Decide if auto-reply possible or needs human review
4. Draft a polite, professional reply following Company_Handbook.md tone rules
5. Create approval file in `AI_Employee_Vault/Pending_Approval/Email/` named `EMAIL_reply_[safe-subject]_[date].md`
6. Move original Needs_Action file to /In_Progress/ (or /Done/ if no reply needed)
7. The orchestrator will process approved emails via the MCP server

### 2. Approval File Structure
The skill creates approval files with this exact structure:

---
type: email_reply_approval
original_file: [path to original Needs_Action file]
to: [recipient email]
subject: Re: [original subject]
category: [business/general/personal/strategic]
priority: [high/medium/low - decide based on keywords/urgency]
drafted_at: [iso timestamp]
status: pending
---

## Drafted Reply

[Full email body here - professional, concise, with signature if in handbook]

## Attachments (if any)
- List any suggested attachments

## To Approve
Move this file to /Approved/ to send the reply via email-mcp.

## To Edit/Reject
Edit body then move to /Approved/, or move to /Rejected/

## Integration with Email Processing

The skill integrates with the email processing pipeline:
- Detects emails in `Needs_Action/Personal/`, `Needs_Action/Business/`, `Needs_Action/General/`, `Needs_Action/Strategic/` folders
- Auto-extracts sender information, subject and content from existing email files
- Creates approval files that follow the proper approval workflow
- Works with the orchestrator to send emails via Gmail API after human approval

## Implementation

### Autonomous Processing

The Gmail responder skill processes emails without user interaction:

1. **Process Email Files**: The skill automatically processes email files in:
   - `AI_Employee_Vault/Needs_Action/Personal/`
   - `AI_Employee_Vault/Needs_Action/Business/`
   - `AI_Employee_Vault/Needs_Action/General/`
   - `AI_Employee_Vault/Needs_Action/Strategic/`

2. **Extract Information**: For each email file, the skill extracts the sender, subject, content and category from the frontmatter and path.

3. **Draft Response**: The skill creates a response based on Company_Handbook.md rules without asking for user input.

### Usage (Autonomous)

When you call this skill with an email file path:

`/gmail-responder path/to/email.md`

The skill will:
1. Read the email file
2. Analyze its content and category
3. Draft an appropriate response following Company_Handbook.md rules
4. Create an approval file in `AI_Employee_Vault/Pending_Approval/Email/`
5. Move the original email to the appropriate processed folder

### Helper Functions

The skill provides these functions via the importable module:

```python
from .gmail_responder_skill import process_email_file, analyze_email_category, draft_response_from_email, create_approval_file

# Process a specific email file and create approval request
result = process_email_file(
    email_file_path="AI_Employee_Vault/Needs_Action/Business/incoming_email.md"
)

# Analyze the category of an email
category = analyze_email_category(
    email_file_path="AI_Employee_Vault/Needs_Action/incoming_email.md"
)

# Draft a response to a specific email
drafted_content = draft_response_from_email(
    original_email_path="AI_Employee_Vault/Needs_Action/incoming_email.md",
    category="business"
)

# Create an approval file for human review
approval_file = create_approval_file(
    original_file="AI_Employee_Vault/Needs_Action/incoming_email.md",
    to_email="sender@example.com",
    subject="Re: Original Subject",
    content="Drafted response content...",
    category="business",
    priority="medium"
)
```

## Safety & Approval Workflow

This skill ensures that:
1. All email responses are created as approval files (not sent directly)
2. Email content follows Company_Handbook.md rules
3. All necessary information is included for human review and approval
4. The approval workflow is maintained for system consistency and human oversight

## Integration with MCP Server

The orchestrator will automatically:
1. Detect approved email files in `AI_Employee_Vault/Approved/Email/`
2. Extract email parameters (to, subject, content)
3. Call the Gmail MCP server to send the email
4. Log the action in the audit system
5. Move the approval file to Done/Email/ upon successful sending

## Gold Tier Rules

The skill follows these autonomous processing rules:
- Always be polite and professional (from Company_Handbook.md)
- For business: focus on action items, invoices, follow-ups; keep short
- For personal: friendly but concise
- For strategic: thoughtful, suggest next steps
- Never send money requests, attachments without approval, or sensitive info
- Flag high-priority (urgent, payment, complaint) as high and suggest quick reply
- Auto-archive low-priority newsletters/marketing if no action needed
- Signature: "Best regards, Rao Hamza | AI-assisted reply"