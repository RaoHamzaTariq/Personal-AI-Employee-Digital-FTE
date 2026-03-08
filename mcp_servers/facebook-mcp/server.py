#!/usr/bin/env python3
"""
Facebook MCP Server – stdio transport for local Claude Desktop / Claude Code
Created: 2026-03-04
Handles approval workflow for Facebook posts without actually posting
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
logger = logging.getLogger("facebook-mcp")

DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes", "on")

# Load your service credentials / endpoints
VAULT_PATH = os.getenv("VAULT_PATH", "./AI_Employee_Vault")

logger.info(f"Facebook MCP Server starting...")
logger.info(f"DRY_RUN: {DRY_RUN}")

# ─── MCP Server ───────────────────────────────────────────────────
mcp = FastMCP(
    name="Facebook MCP",
    json_response=True
)

# ─── Helper Functions ─────────────────────────────────────────────

def create_approval_file(action_type: str, content: str, filename_prefix: str = "FACEBOOK") -> str:
    """Create a Pending_Approval file for HITL workflow"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{VAULT_PATH}/Pending_Approval/Facebook/{filename_prefix}_{timestamp}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(content)

    logger.info(f"Created approval file: {filename}")
    return filename


def check_approval_exists(content: str) -> Dict[str, Any]:
    """Check if approval exists for content"""
    approved_dir = Path(f"{VAULT_PATH}/Approved/Facebook/")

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
    filename = f"{VAULT_PATH}/Approved/Facebook/FACEBOOK_approved_{timestamp}_{unique_id}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    approval_content = f"""---
action: facebook_post
status: approved
created: {datetime.now().isoformat()}
---

# Facebook Post Approved

## Post Content
{content}

---
*Approved by AI Employee System*
"""

    with open(filename, 'w', encoding='utf-8') as f:
        f.write(approval_content)

    logger.info(f"Created approved file: {filename}")
    return {"success": True, "approval_file": filename}


@mcp.tool()
def reject_facebook_post(content: str) -> str:
    """
    Mark a Facebook post as rejected by creating a rejected file.

    Args:
        content: Content of the post to reject

    Returns:
        JSON status with rejection result
    """
    logger.info(f"reject_facebook_post: content length={len(content)}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = hashlib.md5(content.encode()).hexdigest()[:8]
    filename = f"{VAULT_PATH}/Rejected/Facebook/FACEBOOK_rejected_{timestamp}_{unique_id}.md"

    os.makedirs(os.path.dirname(filename), exist_ok=True)

    rejection_content = f"""---
action: facebook_post
status: rejected
created: {datetime.now().isoformat()}
---

# Facebook Post Rejected

## Post Content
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
def draft_facebook_post(
    content: str,
    topic: str = ""
) -> str:
    """
    Draft a Facebook post and create a pending approval file.
    The actual posting is handled by the orchestrator after approval.

    Args:
        content: Content of the post
        topic: Topic/category of the post (optional)

    Returns:
        JSON status with approval file info
    """
    logger.info(f"draft_facebook_post: content length={len(content)}, topic={topic}")

    # Create approval file for HITL
    approval_content = f"""---
action: facebook_post
status: pending_approval
created: {datetime.now().isoformat()}
topic: "{topic}"
---

# Facebook Post Draft

## Content
{content}

## Action Required

### To Approve (Post to Facebook)
Move this file to: `/Approved/Facebook/`

### To Reject
Move this file to: `/Rejected/Facebook/`

---
*Generated by AI Employee | Approved by Rao Hamza*
"""

    approval_file = create_approval_file("facebook_post", approval_content, f"FACEBOOK_draft_{int(time.time())}")

    result = {
        "success": True,
        "approval_file": approval_file,
        "message": f"Draft created and approval file generated: {approval_file}"
    }

    logger.info(f"Draft created, approval file: {approval_file}")
    return json.dumps(result, default=str)


@mcp.tool()
def approve_facebook_post(
    content: str
) -> str:
    """
    Mark a Facebook post as approved by creating an approved file.
    The orchestrator will handle the actual posting.

    Args:
        content: Content of the post to approve

    Returns:
        JSON status with approval result
    """
    logger.info(f"approve_facebook_post: content length={len(content)}")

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
def check_facebook_post_status(
    content: str
) -> str:
    """
    Check if a Facebook post has been approved.

    Args:
        content: Content of the post to check

    Returns:
        JSON status with approval information
    """
    logger.info(f"check_facebook_post_status: content length={len(content)}")

    approval = check_approval_exists(content)

    result = {
        "approved": approval["approved"],
        "approval_file": approval.get("approval_file", None),
        "message": "Approved" if approval["approved"] else "Not approved"
    }

    return json.dumps(result, default=str)


@mcp.tool()
def schedule_facebook_post(
    content: str,
    schedule_time: str
) -> str:
    """
    Schedule a Facebook post for a specific time.
    Requires human approval via the file-based HITL workflow.

    Args:
        content: Content of the post
        schedule_time: ISO format timestamp or descriptive time (e.g., 'tomorrow at 10am')

    Returns:
        JSON status with approval file info
    """
    logger.info(f"schedule_facebook_post: content length={len(content)}, time={schedule_time}")

    # Create approval file for HITL
    approval_content = f"""---
action: schedule_facebook_post
status: pending_approval
scheduled_for: "{schedule_time}"
created: {datetime.now().isoformat()}
---

# Facebook Scheduled Post Approval

## Content
{content}

## Schedule Time
{schedule_time}

## Action Required

### To Approve
Move this file to: `/Approved/Facebook/`

### To Reject
Move this file to: `/Rejected/Facebook/`

---
*Generated by AI Employee | Approved by Rao Hamza*
"""

    approval_file = create_approval_file("schedule_facebook_post", approval_content, f"FACEBOOK_sched_{int(time.time())}")

    result = {
        "success": True,
        "approval_file": approval_file,
        "message": f"Post scheduled and approval file generated: {approval_file}"
    }

    return json.dumps(result, default=str)


@mcp.tool()
def generate_facebook_summary(
    topic: str = ""
) -> str:
    """
    Get insights and summaries for Facebook content trends.

    Args:
        topic: Specific topic to get insights for (optional)

    Returns:
        JSON with content summary and insights
    """
    logger.info(f"generate_facebook_summary: topic={topic}")

    # For now, return a placeholder summary as we are in dry-run/bootstrap mode
    insights = {
        "summary": f"Content insights for {topic or 'general'} Facebook trends.",
        "top_themes": ["AI Automation", "Digital FTEs", "MCP Servers"],
        "engagement_forecast": "High - growing interest in agentic workflows",
        "last_updated": datetime.now().isoformat()
    }

    return json.dumps(insights, default=str)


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