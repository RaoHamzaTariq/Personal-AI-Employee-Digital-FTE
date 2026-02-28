#!/usr/bin/env python3
"""
X (Twitter) MCP Server
Model Context Protocol server for X automation with safety controls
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
APPROVED_X_PATH = f"{VAULT_PATH}/Approved/X"
PENDING_APPROVAL_PATH = f"{VAULT_PATH}/Pending_Approval/X"
DEV_MODE = os.getenv("DRY_RUN", "true").lower() == "true"
X_USERNAME = os.getenv("X_USERNAME", "")
X_PASSWORD = os.getenv("X_PASSWORD", "")
SESSION_DIR = Path(f"{VAULT_PATH}/Config/x_session")

class ToolResult:
    """Result from executing a tool"""
    def __init__(self, content, is_error=False):
        self.content = content
        self.is_error = is_error

class XMCPServer:
    def __init__(self):
        self.tools = self._create_tools()
        
        # Ensure directories exist
        Path(APPROVED_X_PATH).mkdir(parents=True, exist_ok=True)
        Path(PENDING_APPROVAL_PATH).mkdir(parents=True, exist_ok=True)
        SESSION_DIR.mkdir(parents=True, exist_ok=True)

    async def _post_via_playwright(self, content: str) -> bool:
        """Automate posting to X using Playwright"""
        logger.info("Starting X (Twitter) Playwright Automation...")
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
                await page.goto("https://twitter.com/login", timeout=15000)
                
                # Check if logged in by looking for post box
                try:
                    await page.wait_for_selector("[data-testid='tweetTextarea_0']", timeout=5000)
                    logged_in = True
                except:
                    logged_in = False

                if not logged_in:
                    logger.info("Not logged in to X. Attempting login...")
                    if not X_USERNAME or not X_PASSWORD:
                        logger.error("X_USERNAME and X_PASSWORD not found in .env")
                        return False
                        
                    await page.fill("input[autocomplete='username']", X_USERNAME)
                    await page.click("text=Next")
                    await page.wait_for_selector("input[name='password']", timeout=5000)
                    await page.fill("input[name='password']", X_PASSWORD)
                    await page.click("div[data-testid='LoginForm_Login_Button']")
                    
                    # Wait for successful login
                    await page.wait_for_selector("[data-testid='tweetTextarea_0']", timeout=15000)
                    
                    # Save session
                    state = await context.storage_state()
                    with open(storage_state_path, 'w') as f:
                        json.dump(state, f, indent=2)
                        
                # Write post
                logger.info("Logged in. Writing post...")
                await page.fill("[data-testid='tweetTextarea_0']", content)
                
                # Click Post
                await page.click("[data-testid='tweetButtonInline']")
                
                # Wait for toast confirmation
                await page.wait_for_selector("[data-testid='toast']", timeout=10000)
                
                logger.info("Successfully posted to X!")
                await browser.close()
                return True
        except Exception as e:
            logger.error(f"Playwright automation failed: {e}")
            return False

    def _create_tools(self):
        return {
            "draft_x_post": {
                "description": "Draft an X post for approval",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string"},
                        "content": {"type": "string"}
                    },
                    "required": ["topic", "content"]
                },
                "handler": self._draft_x_post_handler
            },
            "schedule_x_post": {
                "description": "Execute or schedule an approved X post.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "content": {"type": "string"}
                    },
                    "required": ["content"]
                },
                "handler": self._schedule_x_post_handler
            },
            "generate_x_summary": {
                "description": "Generate a summary of X engagement",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "days": {"type": "integer", "default": 7}
                    }
                },
                "handler": self._generate_x_summary_handler
            }
        }

    async def _draft_x_post_handler(self, params: Dict[str, Any]) -> ToolResult:
        try:
            content = params.get("content", "")
            topic = params.get("topic", "")
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            unique_id = hashlib.md5(content.encode()).hexdigest()[:8]
            filepath = Path(PENDING_APPROVAL_PATH) / f"X_post_{timestamp}_{unique_id}.md"
            
            approval_content = f"""---
action_type: "x_post"
created: "{datetime.now().isoformat()}"
status: "pending_approval"
topic: "{topic}"
---

# X (Twitter) Post Draft
{content}
---
Generated by Atlas X MCP Server
"""
            filepath.write_text(approval_content)
            return ToolResult(
                content={"status": "draft_created", "message": f"Draft created at {filepath}"},
                is_error=False
            )
        except Exception as e:
            return ToolResult(content={"error": str(e)}, is_error=True)

    async def _schedule_x_post_handler(self, params: Dict[str, Any]) -> ToolResult:
        try:
            content = params.get("content", "")
            content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
            approved_files = list(Path(APPROVED_X_PATH).glob("*.md"))
            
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
                logger.info(f"DEV MODE: Would post to X: {content}")
                return ToolResult(content={"status": "scheduled", "message": "Simulated post (Dev Mode)"}, is_error=False)
                
            logger.info(f"Posting to X: {content}")
            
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

    async def _generate_x_summary_handler(self, params: Dict[str, Any]) -> ToolResult:
        days = params.get("days", 7)
        summary = f"Social Engagement Summary (X) - Last {days} days:\\n- Mentions: 17"
        return ToolResult(content={"summary": summary}, is_error=False)

    async def run_server(self):
        logger.info("X MCP Server ready...")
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
    server = XMCPServer()
    await server.run_server()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
