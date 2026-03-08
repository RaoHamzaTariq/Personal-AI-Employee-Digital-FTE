#!/usr/bin/env python3
"""
Utility script for Gmail responder skill - creates email approval files (Gold Tier autonomous version)
"""
import datetime
from pathlib import Path
import sys
import re

def create_email_approval_file(to_email: str, subject: str, content: str, category: str = "general", priority: str = "medium", original_email_path: str = None):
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

def main():
    if len(sys.argv) < 4:
        print("Usage: python create_email_response.py <to_email> <subject> <content> [category] [priority] [original_email_path]")
        print("Example: python create_email_response.py 'client@example.com' 'Re: Project Inquiry' 'Thank you for your inquiry...' 'business' 'high'")
        return

    to_email = sys.argv[1]
    subject = sys.argv[2]
    content = sys.argv[3]
    category = sys.argv[4] if len(sys.argv) > 4 else "general"
    priority = sys.argv[5] if len(sys.argv) > 5 else "medium"
    original_email_path = sys.argv[6] if len(sys.argv) > 6 else None

    approval_file = create_email_approval_file(to_email, subject, content, category, priority, original_email_path)
    print(f"Email response created and placed in Pending Approval: {approval_file}")
    print("Move to /Approved/ to send the email via the Gmail MCP server.")

if __name__ == "__main__":
    main()