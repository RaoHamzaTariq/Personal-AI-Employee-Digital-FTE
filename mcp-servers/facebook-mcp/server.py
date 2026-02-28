#!/usr/bin/env python3
"""
Facebook MCP Server
Model Context Protocol server for Facebook automation with safety controls
"""

import json
import logging
import os
import hashlib
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
from playwright.async_api import async_playwright

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
VAULT_PATH = os.getenv("VAULT_PATH", "./AI_Employee_Vault")
APPROVED_FB_PATH = f"{VAULT_PATH}/Approved/Facebook"
PENDING_APPROVAL_PATH = f"{VAULT_PATH}/Pending_Approval/Facebook"
DEV_MODE = os.getenv("DRY_RUN", "true").lower() == "true"
FACEBOOK_USERNAME = os.getenv("FACEBOOK_USERNAME", "")
FACEBOOK_PASSWORD = os.getenv("FACEBOOK_PASSWORD", "")
SESSION_DIR = Path(f"{VAULT_PATH}/Config/facebook_session")

class ToolResult:
    """Result from executing a tool"""
    def __init__(self, content, is_error=False):
        self.content = content
        self.is_error = is_error

class FacebookMCPServer:
    def __init__(self):
        self.tools = self._create_tools()
        
        # Ensure directories exist
        Path(APPROVED_FB_PATH).mkdir(parents=True, exist_ok=True)
        Path(PENDING_APPROVAL_PATH).mkdir(parents=True, exist_ok=True)
        SESSION_DIR.mkdir(parents=True, exist_ok=True)

    async def _post_via_playwright(self, content: str) -> bool:
        """Automate posting to Facebook using Playwright"""
        logger.info("Starting Facebook Playwright Automation...")
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                
                # Check for saved session state
                storage_state_path = SESSION_DIR / "storage_state.json"
                if storage_state_path.exists():
                    context = await browser.new_context(storage_state=str(storage_state_path))
                else:
                    context = await browser.new_context()
                
                page = await context.new_page()
                await page.goto("https://www.facebook.com/", timeout=15000)
                
                # Check if logged in by looking for "What's on your mind" box
                try:
                    await page.wait_for_selector("div[role='button']:has-text(\"What's on your mind\")", timeout=5000)
                    logged_in = True
                except:
                    logged_in = False

                if not logged_in:
                    logger.info("Not logged in to Facebook. Attempting login...")
                    if not FACEBOOK_USERNAME or not FACEBOOK_PASSWORD:
                        logger.error("FACEBOOK_USERNAME and FACEBOOK_PASSWORD not found in .env")
                        return False
                        
                    await page.fill("input[name='email']", FACEBOOK_USERNAME)
                    await page.fill("input[name='pass']", FACEBOOK_PASSWORD)
                    await page.click("button[name='login']")
                    
                    # Wait for successful login
                    await page.wait_for_selector("div[role='button']:has-text(\"What's on your mind\")", timeout=15000)
                    
                    # Save session
                    state = await context.storage_state()
                    with open(storage_state_path, 'w') as f:
                        json.dump(state, f, indent=2)
                        
                # Write post
                logger.info("Logged in. Writing post...")
                # Open create post dialog
                await page.click("div[role='button']:has-text(\"What's on your mind\")")
                await page.wait_for_selector("div[aria-label=\"What's on your mind?\"]", timeout=5000)
                
                # Fill content
                await page.fill("div[aria-label=\"What's on your mind?\"]", content)
                
                # Click Post (it usually has an aria-label of Post)
                await page.click("div[aria-label='Post']")
                
                # Wait a bit for it to send
                await page.wait_for_timeout(5000)
                
                logger.info("Successfully posted to Facebook!")
                await browser.close()
                return True
        except Exception as e:
            logger.error(f"Playwright automation failed: {e}")
            return False

    def _create_tools(self):
        return {
            "draft_facebook_post": {
                "description": "Draft a Facebook post for approval",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string"},
                        "content": {"type": "string"}
                    },
                    "required": ["topic", "content"]
                },
                "handler": self._draft_facebook_post_handler
            },
            "schedule_facebook_post": {
                "description": "Execute or schedule an approved Facebook post.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "content": {"type": "string"}
                    },
                    "required": ["content"]
                },
                "handler": self._schedule_facebook_post_handler
            },
            "generate_facebook_summary": {
                "description": "Generate a summary of Facebook engagement",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "days": {"type": "integer", "default": 7}
                    }
                },
                "handler": self._generate_facebook_summary_handler
            }
        }

    async def _draft_facebook_post_handler(self, params: Dict[str, Any]) -> ToolResult:
        try:
            content = params.get("content", "")
            topic = params.get("topic", "")
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            unique_id = hashlib.md5(content.encode()).hexdigest()[:8]
            filepath = Path(PENDING_APPROVAL_PATH) / f"FACEBOOK_post_{timestamp}_{unique_id}.md"
            
            approval_content = f"""---
action_type: "facebook_post"
created: "{datetime.now().isoformat()}"
status: "pending_approval"
topic: "{topic}"
---

# Facebook Post Draft
{content}
---
Generated by Atlas Facebook MCP Server
"""
            filepath.write_text(approval_content)
            return ToolResult(
                content={"status": "draft_created", "message": f"Draft created at {filepath}"},
                is_error=False
            )
        except Exception as e:
            return ToolResult(content={"error": str(e)}, is_error=True)

    async def _schedule_facebook_post_handler(self, params: Dict[str, Any]) -> ToolResult:
        try:
            content = params.get("content", "")
            content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
            approved_files = list(Path(APPROVED_FB_PATH).glob("*.md"))
            
            approved = False
            file_to_remove = None
            for fp in approved_files:
                try:
                    fc = fp.read_text()
                    if content in fc or content_hash in str(fp):
                        approved = True
                        file_to_remove = fp
                        break
                except Exception:
                    pass
            
            if not approved and not DEV_MODE:
                return ToolResult(content={"error": "No approval file found"}, is_error=True)
                
            if DEV_MODE:
                logger.info(f"DEV MODE: Would post to Facebook: {content}")
                return ToolResult(content={"status": "scheduled", "message": "Simulated post (Dev Mode)"}, is_error=False)
                
            logger.info(f"Posting to Facebook: {content}")
            
            # Start Playwright automation
            success = await self._post_via_playwright(content)
            
            if success:
                if file_to_remove:
                    file_to_remove.unlink()
                return ToolResult(content={"status": "posted"}, is_error=False)
            else:
                return ToolResult(content={"error": "Playwright posting failed"}, is_error=True)
                
        except Exception as e:
            return ToolResult(content={"error": str(e)}, is_error=True)

    async def _generate_facebook_summary_handler(self, params: Dict[str, Any]) -> ToolResult:
        days = params.get("days", 7)
        summary = f"Social Engagement Summary (Facebook) - Last {days} days:\\n- Mentions: 25"
        return ToolResult(content={"summary": summary}, is_error=False)

    async def run_server(self):
        logger.info("Facebook MCP Server ready...")
        while True:
            try:
                line = sys.stdin.readline()
                if not line: break
                request = json.loads(line.strip())
                
                if request.get("method") == "tool_call":
                    tool_name = request.get("tool_name")
                    params = request.get("params", {})
                    
                    if tool_name in self.tools:
                        result = await self.tools[tool_name]["handler"](params)
                        print(json.dumps({"result": {"content": result.content, "is_error": result.is_error}}), flush=True)
                    else:
                        print(json.dumps({"result": {"content": {"error": f"Unknown tool: {tool_name}"}, "is_error": True}}), flush=True)
                        
                elif request.get("method") == "get_capabilities":
                    capabilities = {
                        "tools": [{"name": k, "description": v["description"], "input_schema": v["input_schema"]} for k,v in self.tools.items()],
                        "resources": True
                    }
                    print(json.dumps({"capabilities": capabilities}), flush=True)
                else:
                    print(json.dumps({"result": {"content": {"error": "Unknown method"}, "is_error": True}}), flush=True)
            except Exception as e:
                print(json.dumps({"result": {"content": {"error": str(e)}, "is_error": True}}), flush=True)

async def main():
    server = FacebookMCPServer()
    await server.run_server()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
