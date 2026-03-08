"""
Gmail Responder Skill Implementation
Autonomous skill for responding to emails with approval workflow
"""
import datetime
from pathlib import Path
import json
import re
import os

def extract_email_info(email_file_path: str) -> dict:
    """
    Extract sender and subject information from an existing email file.
    """
    try:
        email_path = Path(email_file_path)
        if not email_path.exists():
            return {}

        content = email_path.read_text(encoding='utf-8')

        # Look for email information in the frontmatter
        lines = content.split('\n')
        frontmatter_start = -1
        frontmatter_end = -1

        for i, line in enumerate(lines):
            if line.strip() == '---':
                if frontmatter_start == -1:
                    frontmatter_start = i
                elif frontmatter_end == -1:
                    frontmatter_end = i
                    break

        if frontmatter_start != -1 and frontmatter_end != -1:
            frontmatter_lines = lines[frontmatter_start+1:frontmatter_end]

            # Parse frontmatter
            email_details = {}
            for line in frontmatter_lines:
                if ':' in line and line.strip():
                    key, value = line.split(':', 1)
                    email_details[key.strip()] = value.strip().strip('"').strip("'")

            # Extract useful information
            sender = email_details.get('from', email_details.get('sender', email_details.get('source', '')))
            subject = email_details.get('subject', email_details.get('title', ''))

            # Extract the full email content (excluding frontmatter)
            email_body = '\n'.join(lines[frontmatter_end+1:]).strip()

            return {
                'from': sender,
                'subject': subject,
                'file_path': str(email_path),
                'body': email_body
            }

    except Exception as e:
        print(f"Error extracting email info: {e}")

    return {}

def find_email_files():
    """Find all email files that might need responses."""
    email_dirs = [
        Path("AI_Employee_Vault/Inbox"),
        Path("AI_Employee_Vault/Inbox/Personal"),
        Path("AI_Employee_Vault/Inbox/Business"),
        Path("AI_Employee_Vault/Inbox/General"),
        Path("AI_Employee_Vault/Inbox/Strategic"),
        Path("AI_Employee_Vault/Needs_Action"),
        Path("AI_Employee_Vault/Needs_Action/Personal"),
        Path("AI_Employee_Vault/Needs_Action/Business"),
        Path("AI_Employee_Vault/Needs_Action/General"),
        Path("AI_Employee_Vault/Needs_Action/Strategic")
    ]

    email_files = []
    for email_dir in email_dirs:
        if email_dir.exists():
            for email_file in email_dir.glob("*.md"):
                if email_file.name.lower() != "readme.md":
                    email_info = extract_email_info(email_file)
                    if email_info.get('from'):
                        # Get the relative path from vault to show the category
                        try:
                            relative_path = email_file.relative_to(Path("AI_Employee_Vault"))
                            category = str(relative_path).split('/')[1] if len(str(relative_path).split('/')) > 1 else 'unknown'
                        except:
                            category = 'unknown'

                        email_files.append({
                            'path': str(email_file),
                            'sender': email_info['from'],
                            'subject': email_info.get('subject', 'No Subject'),
                            'name': email_file.name,
                            'category': category,
                            'body': email_info.get('body', '')
                        })

    return email_files


def analyze_email_category(email_file_path: str) -> str:
    """
    Analyze the category of an email based on its folder path or content.
    """
    email_path = Path(email_file_path)

    # First try to determine from the path
    try:
        relative_path = email_path.relative_to(Path("AI_Employee_Vault"))
        path_parts = str(relative_path).split('/')
        if len(path_parts) > 1:
            # Check if the second directory is a category
            folder_category = path_parts[1].lower()
            if folder_category in ['personal', 'business', 'general', 'strategic']:
                return folder_category
    except:
        pass

    # If path doesn't determine category, analyze content
    email_info = extract_email_info(email_file_path)
    email_body = email_info.get('body', '').lower()

    # Keywords for each category
    business_keywords = ['client', 'customer', 'revenue', 'sales', 'project', 'business', 'company', 'employee', 'meeting', 'schedule', 'work', 'order', 'quote', 'contract', 'proposal']
    personal_keywords = ['family', 'spouse', 'kids', 'home', 'personal', 'private', 'health', 'medical', 'doctor', 'appointment', 'vacation', 'trip']
    strategic_keywords = ['strategy', 'planning', 'future', 'vision', 'investment', 'growth', 'market', 'opportunity']

    # Count keyword matches
    business_matches = sum(1 for keyword in business_keywords if keyword in email_body)
    personal_matches = sum(1 for keyword in personal_keywords if keyword in email_body)
    strategic_matches = sum(1 for keyword in strategic_keywords if keyword in email_body)

    # Return the category with the most matches
    if business_matches >= personal_matches and business_matches >= strategic_matches:
        return 'business'
    elif personal_matches >= strategic_matches:
        return 'personal'
    elif strategic_matches > 0:
        return 'strategic'
    else:
        return 'general'


def analyze_email_priority(email_content: str) -> str:
    """
    Analyze the priority of an email based on keywords and content.
    """
    email_content_lower = email_content.lower()

    # High priority keywords
    high_priority_keywords = ['urgent', 'asap', 'immediately', 'today', 'now', 'emergency', 'critical', 'crucial', 'payment', 'complaint', 'deadline']
    medium_priority_keywords = ['important', 'request', 'inquiry', 'follow', 'reply', 'response', 'meeting', 'schedule', 'invoice', 'billing']

    # Count keyword matches
    high_matches = sum(1 for keyword in high_priority_keywords if keyword in email_content_lower)
    medium_matches = sum(1 for keyword in medium_priority_keywords if keyword in email_content_lower)

    if high_matches > 0:
        return 'high'
    elif medium_matches > 0:
        return 'medium'
    else:
        return 'low'


def draft_response_from_email(original_email_path: str, category: str) -> str:
    """
    Draft a professional response to an email based on its category and content.
    """
    email_info = extract_email_info(original_email_path)
    original_subject = email_info.get('subject', 'No Subject')
    original_body = email_info.get('body', '')
    sender = email_info.get('from', 'Unknown Sender')

    # Determine the tone based on category using rules from Company_Handbook.md
    if category == 'business':
        # Professional, concise, focused on action items
        response_template = f"""Thank you for your email regarding "{original_subject}".

I have reviewed your message and will take appropriate action based on your request.

If you require any specific follow-up or additional information, please let me know.

Best regards,
Rao Hamza
AI-assisted reply"""
    elif category == 'personal':
        # Friendly but concise
        response_template = f"""Thank you for reaching out regarding "{original_subject}".

I appreciate you contacting me. I have noted your message and will respond appropriately.

Best regards,
Rao Hamza
AI-assisted reply"""
    elif category == 'strategic':
        # Thoughtful, suggest next steps
        response_template = f"""Thank you for your strategic inquiry about "{original_subject}".

I appreciate you taking the time to share this information. This looks interesting and I will consider the implications carefully.

I suggest we follow up on this in the near future to explore potential next steps.

Best regards,
Rao Hamza
AI-assisted reply"""
    else:  # general
        # Professional and helpful
        response_template = f"""Thank you for your email regarding "{original_subject}".

I have reviewed your message and appreciate you contacting me.

If there's a specific action needed, I will address it accordingly.

Best regards,
Rao Hamza
AI-assisted reply"""

    return response_template


def create_approval_file(original_file: str, to_email: str, subject: str, content: str, category: str, priority: str):
    """
    Create an email approval file that will be processed by the orchestrator.
    """
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')

    # Create approval file in pending approval folder
    pending_approval_dir = Path("AI_Employee_Vault/Pending_Approval/Email")
    pending_approval_dir.mkdir(parents=True, exist_ok=True)

    # Create a safe subject for the filename
    safe_subject = re.sub(r'[^\w\s-]', '', subject.replace('Re: ', '')).replace(' ', '_')[:50]
    approval_file = pending_approval_dir / f"EMAIL_reply_{safe_subject}_{timestamp}.md"

    approval_content = f"""---
type: email_reply_approval
original_file: "{original_file}"
to: "{to_email}"
subject: "{subject}"
category: "{category}"
priority: "{priority}"
drafted_at: "{datetime.datetime.now().isoformat()}"
status: pending
---

## Drafted Reply

{content}

## To Approve
Move this file to /Approved/ to send the reply via email-mcp.

## To Edit/Reject
Edit body then move to /Approved/, or move to /Rejected/"""

    approval_file.write_text(approval_content)
    return approval_file


def process_email_file(email_file_path: str):
    """
    Process an email file and create an approval file for human review.
    This is the main autonomous function for the Gold Tier implementation.
    """
    # Extract email info
    email_info = extract_email_info(email_file_path)
    if not email_info:
        return f"Could not extract information from email file: {email_file_path}"

    sender = email_info.get('from', '')
    original_subject = email_info.get('subject', '')
    email_body = email_info.get('body', '')

    if not sender:
        return f"Could not find sender in email file: {email_file_path}"

    # Analyze the email category
    category = analyze_email_category(email_file_path)

    # Analyze the email priority
    priority = analyze_email_priority(email_body)

    # Draft a response based on category
    drafted_response = draft_response_from_email(email_file_path, category)

    # Create reply subject
    if not original_subject.lower().startswith('re:'):
        reply_subject = f"Re: {original_subject}"
    else:
        reply_subject = original_subject

    # Create the approval file
    approval_file = create_approval_file(
        original_file=email_file_path,
        to_email=sender,
        subject=reply_subject,
        content=drafted_response,
        category=category,
        priority=priority
    )

    # Move the original email file to /In_Progress/ or /Done/ based on whether reply is needed
    original_path = Path(email_file_path)
    if priority == 'low' and any(keyword in email_body.lower() for keyword in ['newsletter', 'marketing', 'promotion', 'advertisement']):
        # Auto-archive low-priority marketing emails
        done_dir = Path("AI_Employee_Vault/Done/Email")
        done_dir.mkdir(parents=True, exist_ok=True)
        new_location = done_dir / original_path.name
        original_path.rename(new_location)
        return f"Email classified as low-priority marketing and archived. Approval file created: {approval_file.name}"
    else:
        # Move to In_Progress
        in_progress_dir = Path("AI_Employee_Vault/In_Progress/Email")
        in_progress_dir.mkdir(parents=True, exist_ok=True)
        new_location = in_progress_dir / original_path.name
        original_path.rename(new_location)
        return f"Email processed and moved to In_Progress. Approval file created in Pending_Approval: {approval_file.name}. Please review and approve."

def create_email_approval_file(to_email: str, subject: str, content: str, category: str, priority: str, original_email_path: str = None):
    """
    Create an email approval file that will be processed by the orchestrator.
    """
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')

    # Create approval file in pending approval folder instead of approved
    pending_approval_dir = Path("AI_Employee_Vault/Pending_Approval/Email")
    pending_approval_dir.mkdir(parents=True, exist_ok=True)

    # Create a safe subject for the filename
    safe_subject = re.sub(r'[^\w\s-]', '', subject.replace('Re: ', '')).replace(' ', '_')[:50]
    approval_file = pending_approval_dir / f"EMAIL_reply_{safe_subject}_{timestamp}.md"

    approval_content = f"""---
type: email_reply_approval
original_file: "{original_email_path if original_email_path else 'None'}"
to: "{to_email}"
subject: "{subject}"
category: "{category}"
priority: "{priority}"
drafted_at: "{datetime.datetime.now().isoformat()}"
status: pending
---

## Drafted Reply

{content}

## To Approve
Move this file to /Approved/ to send the reply via email-mcp.

## To Edit/Reject
Edit body then move to /Approved/, or move to /Rejected/"""

    approval_file.write_text(approval_content)
    return approval_file


def suggest_response_to_email(original_email_path: str, user_response: str = None):
    """
    Create a response to a specific email (deprecated - kept for backward compatibility).
    This function is now primarily for backward compatibility, the autonomous function
    process_email_file() should be used for Gold Tier operations.
    """
    email_info = extract_email_info(original_email_path)
    if not email_info:
        return f"Could not extract information from email file: {original_email_path}"

    sender = email_info.get('from', '')
    original_subject = email_info.get('subject', '')

    if not sender:
        return f"Could not find sender in email file: {original_email_path}"

    # Create reply subject
    if not original_subject.lower().startswith('re:'):
        reply_subject = f"Re: {original_subject}"
    else:
        reply_subject = original_subject

    # Use provided response or create a basic one
    if not user_response:
        # This is now part of the old interactive mode
        response_content = f"Thank you for your email regarding '{original_subject}'.\n\nI have received your message and will address it as appropriate.\n\nBest regards,\nRao Hamza\nAI-assisted reply"
    else:
        response_content = f"{user_response}\n\nBest regards,\nRao Hamza\nAI-assisted reply"

    # Analyze category and priority
    category = analyze_email_category(original_email_path)
    email_body = email_info.get('body', '')
    priority = analyze_email_priority(email_body)

    approval_file = create_email_approval_file(
        to_email=sender,
        subject=reply_subject,
        content=response_content,
        category=category,
        priority=priority,
        original_email_path=original_email_path
    )

    # Move original to In_Progress
    original_path = Path(original_email_path)
    in_progress_dir = Path("AI_Employee_Vault/In_Progress/Email")
    in_progress_dir.mkdir(parents=True, exist_ok=True)
    new_location = in_progress_dir / original_path.name
    original_path.rename(new_location)

    return f"Email response created and placed in Pending Approval: {approval_file.name}. The email file has been moved to In_Progress for tracking."


def create_new_email(to_email: str, subject: str, content: str, category: str = "general", priority: str = "medium"):
    """
    Create a new email (not a response) - placed in pending approval for review.
    """
    approval_file = create_email_approval_file(
        to_email=to_email,
        subject=subject,
        content=content,
        category=category,
        priority=priority,
        original_email_path=None
    )

    return f"New email created and placed in Pending Approval: {approval_file.name}. Move to /Approved/ to send via the Gmail MCP server."