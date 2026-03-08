#!/usr/bin/env python3
"""
LinkedIn MCP Server – stdio transport for local Claude Desktop / Claude Code
Created: 2026-03-04
Handles approval workflow for LinkedIn posts without actually posting
"""

import os
import json
import logging
import time
from datetime import datetime
from typing import Any, Optional, List, Dict
from pathlib import Path
import hashlib

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# ─── Configuration ────────────────────────────────────────────────
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("linkedin-mcp")

DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes", "on")

# Load your service credentials / endpoints
VAULT_PATH = os.getenv("VAULT_PATH", "./AI_Employee_Vault")

logger.info(f"LinkedIn MCP Server starting...")
logger.info(f"DRY_RUN: {DRY_RUN}")

# ─── MCP Server ───────────────────────────────────────────────────
mcp = FastMCP(
    name="LinkedIn MCP",
    json_response=True
)

# ─── Helper Functions ─────────────────────────────────────────────

def create_approval_file(action_type: str, content: str, filename_prefix: str = "LINKEDIN") -> str:
    """Create a Pending_Approval file for HITL workflow"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{VAULT_PATH}/Pending_Approval/LinkedIn/{filename_prefix}_{timestamp}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    logger.info(f"Created approval file: {filename}")
    return filename


def check_approval_exists(content: str) -> Dict[str, Any]:
    """Check if approval exists for content"""
    approved_dir = Path(f"{VAULT_PATH}/Approved/LinkedIn/")

    if not approved_dir.exists():
        return {"approved": False}

    for file_path in approved_dir.glob("*.md"):
        try:
            file_content = file_path.read_text(encoding='utf-8')
            if content in file_content:
                return {"approved": True, "approval_file": str(file_path)}
        except Exception as e:
            logger.error(f"Error checking approval file {file_path}: {e}")

    return {"approved": False}


def mark_as_approved(content: str) -> Dict[str, Any]:
    """Create an approved file for content"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = hashlib.md5(content.encode()).hexdigest()[:8]
    filename = f"{VAULT_PATH}/Approved/LinkedIn/LINKEDIN_approved_{timestamp}_{unique_id}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    approval_content = f"""---
action: linkedin_post
status: approved
created: {datetime.now().isoformat()}
---

# LinkedIn Post Approved

## Content
{content}

---
*Approved by AI Employee System*
"""

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(approval_content)

    logger.info(f"Created approved file: {filename}")
    return {"success": True, "approval_file": filename}


@mcp.tool()
def reject_linkedin_post(content: str) -> str:
    """
    Mark a LinkedIn post as rejected by creating a rejected file.

    Args:
        content: Content of the post to reject

    Returns:
        JSON status with rejection result
    """
    logger.info(f"reject_linkedin_post: content length={len(content)}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = hashlib.md5(content.encode()).hexdigest()[:8]
    filename = f"{VAULT_PATH}/Rejected/LinkedIn/LINKEDIN_rejected_{timestamp}_{unique_id}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    rejection_content = f"""---
action: linkedin_post
status: rejected
created: {datetime.now().isoformat()}
---

# LinkedIn Post Rejected

## Content
{content}

---
*Rejected by AI Employee System*
"""

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(rejection_content)

    logger.info(f"Created rejected file: {filename}")
    
    result = {
        "success": True,
        "rejection_file": filename,
        "message": "Post rejected successfully"
    }
    return json.dumps(result, default=str)


# ─── Tools ────────────────────────────────────────────────────────

@mcp.tool()
def draft_post(
    content: str,
    topic: str = ""
) -> str:
    """
    Draft a LinkedIn post and create a pending approval file.
    The actual posting is handled by the orchestrator after approval.

    Args:
        content: Content of the post
        topic: Topic/category of the post (optional)

    Returns:
        JSON status with approval file info
    """
    logger.info(f"draft_post: content length={len(content)}, topic={topic}")

    # Create approval file for HITL
    approval_content = f"""---
action: linkedin_post
status: pending_approval
created: {datetime.now().isoformat()}
topic: "{topic}"
---

# LinkedIn Post Draft

## Content
{content}

## Action Required

### To Approve (Post to LinkedIn)
Move this file to: `/Approved/LinkedIn/`

### To Reject
Move this file to: `/Rejected/LinkedIn/`

---
*Generated by AI Employee | Approved by Rao Hamza*
"""

    approval_file = create_approval_file("linkedin_post", approval_content, f"LINKEDIN_draft_{int(time.time())}")

    result = {
        "success": True,
        "approval_file": approval_file,
        "message": f"Draft created and approval file generated: {approval_file}"
    }

    logger.info(f"Draft created, approval file: {approval_file}")
    return json.dumps(result, default=str)


@mcp.tool()
def approve_linkedin_post(
    content: str
) -> str:
    """
    Mark a LinkedIn post as approved by creating an approved file.
    The orchestrator will handle the actual posting.

    Args:
        content: Content of the post to approve

    Returns:
        JSON status with approval result
    """
    logger.info(f"approve_linkedin_post: content length={len(content)}")

    # Check if already approved
    existing_approval = check_approval_exists(content)
    if existing_approval["approved"]:
        result = {
            "success": False,
            "message": "Post already approved"
        }
        return json.dumps(result, default=str)

    # Create approved file
    approval_result = mark_as_approved(content)

    result = {
        "success": True,
        "approval_file": approval_result["approval_file"],
        "message": "Post approved successfully"
    }

    return json.dumps(result, default=str)


@mcp.tool()
def check_linkedin_post_status(
    content: str
) -> str:
    """
    Check if a LinkedIn post has been approved.

    Args:
        content: Content of the post to check

    Returns:
        JSON status with approval information
    """
    logger.info(f"check_linkedin_post_status: content length={len(content)}")

    approval = check_approval_exists(content)

    result = {
        "approved": approval["approved"],
        "approval_file": approval.get("approval_file", None),
        "message": "Approved" if approval["approved"] else "Not approved"
    }

    return json.dumps(result, default=str)


@mcp.tool()
def schedule_post(
    content: str,
    schedule_time: str
) -> str:
    """
    Schedule a LinkedIn post for a specific time.
    Requires human approval via the file-based HITL workflow.

    Args:
        content: Content of the post
        schedule_time: ISO format timestamp or descriptive time

    Returns:
        JSON status with approval file info
    """
    logger.info(f"schedule_post: content length={len(content)}, time={schedule_time}")

    approval_content = f"""---
action: schedule_linkedin_post
status: pending_approval
scheduled_for: "{schedule_time}"
created: {datetime.now().isoformat()}
---

# LinkedIn Scheduled Post Approval

## Content
{content}

## Schedule Time
{schedule_time}

## Action Required

### To Approve
Move this file to: `/Approved/LinkedIn/`

### To Reject
Move this file to: `/Rejected/LinkedIn/`

---
*Generated by AI Employee | Approved by Rao Hamza*
"""

    approval_file = create_approval_file("schedule_linkedin_post", approval_content, f"LINKEDIN_sched_{int(time.time())}")

    result = {
        "success": True,
        "approval_file": approval_file,
        "message": f"Post scheduled and approval file generated: {approval_file}"
    }

    return json.dumps(result, default=str)


@mcp.tool()
def get_analytics(
    post_id: Optional[str] = None,
    time_range: str = "last_7_days"
) -> str:
    """
    Retrieve analytics for LinkedIn posts or overall profile.

    Args:
        post_id: ID of specific post (optional)
        time_range: Time period for analytics

    Returns:
        JSON with analytics data
    """
    logger.info(f"get_analytics: post_id={post_id}, range={time_range}")

    # Placeholder for bootstrap/dry-run
    analytics = {
        "views": 1250,
        "engagements": 85,
        "shares": 12,
        "top_demographics": "Software Engineering, AI Research",
        "period": time_range,
        "status": "success"
    }

    return json.dumps(analytics, default=str)


@mcp.tool()
def reply_to_comment(
    comment_id: str,
    reply_text: str
) -> str:
    """
    Reply to a comment on a LinkedIn post.
    Requires human approval for public interactions.

    Args:
        comment_id: ID of the comment to reply to
        reply_text: Content of the reply

    Returns:
        JSON status with approval file info
    """
    logger.info(f"reply_to_comment: id={comment_id}")

    approval_content = f"""---
action: linkedin_reply
status: pending_approval
comment_id: "{comment_id}"
created: {datetime.now().isoformat()}
---

# LinkedIn Reply Approval

## Original Comment ID
{comment_id}

## Your Reply
{reply_text}

## Action Required

### To Approve (Post Reply)
Move this file to: `/Approved/LinkedIn/`

---
*Generated by AI Employee | Approved by Rao Hamza*
"""

    approval_file = create_approval_file("linkedin_reply", approval_content, f"LINKEDIN_reply_{comment_id[:8]}")

    result = {
        "success": True,
        "approval_file": approval_file,
        "message": "Reply drafted and requires approval."
    }

    return json.dumps(result, default=str)


@mcp.tool()
def get_leads() -> str:
    """
    Retrieve recent lead generation data from LinkedIn.

    Returns:
        JSON with lead information
    """
    logger.info("get_leads called")

    # Placeholder
    leads = [
        {"name": "John Doe", "company": "TechCorp", "title": "CTO", "source": "LinkedIn Post"},
        {"name": "Jane Smith", "company": "Innovate AI", "title": "Lead Scientist", "source": "LinkedIn Direct Message"}
    ]

    return json.dumps({"count": len(leads), "leads": leads}, default=str)


# ─── Resources (optional) ─────────────────────────────────────────

# @mcp.resource("resource://{something}/{id}")
# def get_something(id: str) -> dict:
#     ...


# ─── Main ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    logger.info(f"Starting {mcp.name} – DRY_RUN = {DRY_RUN}")
    try:
        mcp.run()           # ← stdio is the default transport
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    except Exception as e:
        logger.exception("Fatal error in MCP server")
        raise