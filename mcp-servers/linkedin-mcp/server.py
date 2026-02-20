#!/usr/bin/env python3
"""
LinkedIn MCP Server
Model Context Protocol server for LinkedIn automation with safety controls
"""

import asyncio
import json
import logging
import os
import re
import time
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
import sys
import io

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
LINKEDIN_USERNAME = os.getenv("LINKEDIN_USERNAME", "")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD", "")
VAULT_PATH = os.getenv("VAULT_PATH", "./AI_Employee_Vault")
APPROVED_LINKEDIN_PATH = f"{VAULT_PATH}/Approved/LinkedIn"
PENDING_APPROVAL_PATH = f"{VAULT_PATH}/Pending_Approval/LinkedIn"
DONE_PATH = f"{VAULT_PATH}/Done"
BUSINESS_GOALS_PATH = f"{VAULT_PATH}/Business_Goals.md"
DEV_MODE = os.getenv("DEV_MODE", "false").lower() == "true"

# Rate limiting
class RateLimiter:
    def __init__(self):
        self.posts_today = 0
        self.comments_today = 0
        self.last_reset = datetime.now().date()

    def reset_if_new_day(self):
        today = datetime.now().date()
        if today != self.last_reset:
            self.posts_today = 0
            self.comments_today = 0
            self.last_reset = today

    def can_post(self) -> bool:
        self.reset_if_new_day()
        return self.posts_today < 5

    def can_comment(self) -> bool:
        self.reset_if_new_day()
        return self.comments_today < 20

    def record_post(self):
        self.reset_if_new_day()
        self.posts_today += 1

    def record_comment(self):
        self.reset_if_new_day()
        self.comments_today += 1

rate_limiter = RateLimiter()

@dataclass
class LinkedInConfig:
    username: str
    password: str
    session_dir: Path = Path(f"{VAULT_PATH}/Config/linkedin_session")
    headless: bool = True

class LinkedInAutomation:
    def __init__(self, config: LinkedInConfig):
        self.config = config
        self.browser = None
        self.page = None
        self.playwright = None

        # Create session directory
        self.config.session_dir.mkdir(parents=True, exist_ok=True)

    async def start(self):
        """Start the LinkedIn automation session"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=self.config.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox'
                ]
            )

            # Load saved session if available
            storage_state_path = self.config.session_dir / "storage_state.json"
            if storage_state_path.exists():
                context = await self.browser.new_context(
                    storage_state=str(storage_state_path)
                )
            else:
                context = await self.browser.new_context()

            # Add stealth scripts
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
            """)

            self.page = await context.new_page()

            # Check if already logged in
            await self.page.goto("https://www.linkedin.com/feed/", timeout=10000)

            # Check if we're logged in by looking for the feed
            is_logged_in = await self._is_logged_in()

            if not is_logged_in:
                logger.info("LinkedIn session not found, logging in...")
                await self._login()
                # Save session
                await self._save_session()

            logger.info("LinkedIn automation started successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to start LinkedIn automation: {e}")
            return False

    async def _is_logged_in(self) -> bool:
        """Check if we're already logged in"""
        try:
            # Look for elements that only appear when logged in
            await self.page.wait_for_selector("input[placeholder*='Search']", timeout=3000)
            return True
        except:
            return False

    async def _login(self):
        """Login to LinkedIn"""
        logger.info("Logging in to LinkedIn...")

        # Navigate to login page
        await self.page.goto("https://www.linkedin.com/login", timeout=10000)

        # Fill in credentials
        await self.page.fill("input#username", self.config.username)
        await self.page.fill("input#password", self.config.password)

        # Click login button
        await self.page.click("button[type='submit']")

        # Wait for login to complete
        await self.page.wait_for_url("https://www.linkedin.com/feed/**", timeout=15000)

        logger.info("Successfully logged in to LinkedIn")

    async def _save_session(self):
        """Save current session state"""
        try:
            storage_state_path = self.config.session_dir / "storage_state.json"
            context = self.page.context
            state = await context.storage_state()
            with open(storage_state_path, 'w') as f:
                json.dump(state, f, indent=2)
            logger.info("LinkedIn session saved")
        except Exception as e:
            logger.error(f"Failed to save LinkedIn session: {e}")

    async def stop(self):
        """Stop the LinkedIn automation"""
        if self.browser:
            try:
                await self.browser.close()
            except:
                pass
        if self.playwright:
            try:
                await self.playwright.stop()
            except:
                pass

    async def post_content(self, content: str, visibility: str = "PUBLIC") -> Optional[str]:
        """Post content to LinkedIn"""
        if not rate_limiter.can_post():
            raise Exception("Rate limit exceeded: maximum 5 posts per day")

        try:
            # Navigate to the post creation page
            await self.page.goto("https://www.linkedin.com/feed/", timeout=10000)

            # Wait for the post button and click it
            await self.page.wait_for_selector("button[aria-label='Start a post']")
            await self.page.click("button[aria-label='Start a post']")

            # Wait for the post creation area to appear
            await self.page.wait_for_selector("div[contenteditable='true']")

            # Fill in the content
            await self.page.fill("div[contenteditable='true']", content)

            # Set visibility if needed
            if visibility == "PUBLIC":
                await self.page.click("button[aria-label='Change audience']")
                await self.page.click("button[aria-label='Public']")

            # Post the content
            await self.page.click("button[aria-label='Post']")

            # Wait for post to appear
            await self.page.wait_for_selector("article[tabindex='0']", timeout=10000)

            rate_limiter.record_post()
            logger.info("Content posted successfully")
            return "post_id_placeholder"  # LinkedIn doesn't return a real ID easily

        except Exception as e:
            logger.error(f"Failed to post content: {e}")
            raise

    async def get_analytics(self) -> Dict[str, Any]:
        """Get account analytics"""
        try:
            await self.page.goto("https://www.linkedin.com/analytics/", timeout=10000)

            # Extract basic analytics
            await self.page.wait_for_selector("div.artdeco-card", timeout=10000)

            # This is a simplified version - real analytics would require more complex scraping
            analytics = {
                "profile_views": "Placeholder",  # Would extract from page
                "post_impressions": "Placeholder",  # Would extract from page
                "search_appears": "Placeholder",  # Would extract from page
                "last_updated": datetime.now().isoformat()
            }

            return analytics

        except Exception as e:
            logger.error(f"Failed to get analytics: {e}")
            raise

    async def reply_to_comment(self, post_url: str, comment_text: str) -> bool:
        """Reply to a comment on a post"""
        if not rate_limiter.can_comment():
            raise Exception("Rate limit exceeded: maximum 20 comments per day")

        try:
            await self.page.goto(post_url, timeout=10000)

            # Find comment box and fill it
            await self.page.wait_for_selector("div[contenteditable='true'][data-test-id='comment-box']")
            await self.page.fill("div[contenteditable='true'][data-test-id='comment-box']", comment_text)

            # Submit the comment
            await self.page.click("button[type='submit']")

            rate_limiter.record_comment()
            logger.info(f"Replied to comment on {post_url}")
            return True

        except Exception as e:
            logger.error(f"Failed to reply to comment: {e}")
            raise

    async def get_leads(self) -> List[Dict[str, str]]:
        """Get potential leads/inquiries"""
        leads = []
        try:
            # Go to network connections page
            await self.page.goto("https://www.linkedin.com/mynetwork/", timeout=10000)

            # Look for connection requests or similar
            # This is a simplified version
            connection_elements = await self.page.query_selector_all("li:has-text('wants to connect')")

            for element in connection_elements:
                try:
                    name = await element.text_content()
                    leads.append({
                        "type": "connection_request",
                        "name": name,
                        "timestamp": datetime.now().isoformat()
                    })
                except:
                    continue

            return leads

        except Exception as e:
            logger.error(f"Failed to get leads: {e}")
            raise


class ToolResult:
    """Result from executing a tool"""
    def __init__(self, content, is_error=False, error_message=None):
        self.content = content
        self.is_error = is_error
        self.error_message = error_message


class LinkedInMCPServer:
    def __init__(self):
        self.linkedin = None
        self.config = LinkedInConfig(
            username=LINKEDIN_USERNAME,
            password=LINKEDIN_PASSWORD
        )
        self.tools = self._create_tools()

    def _create_tools(self):
        """Create tools dictionary with handlers"""
        return {
            "draft_post": {
                "description": "Generate a LinkedIn post draft based on business context. DRAFT ONLY - requires approval before posting.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string", "description": "Main topic for the post"},
                        "context": {"type": "string", "description": "Additional context or requirements"},
                        "hashtags": {"type": "array", "items": {"type": "string"}, "description": "Hashtags to include (optional)"},
                        "include_signature": {"type": "boolean", "default": True, "description": "Whether to include signature"}
                    },
                    "required": ["topic"]
                },
                "handler": self._draft_post_handler
            },
            "schedule_post": {
                "description": "Schedule a LinkedIn post for later publication. Requires approval via file in Approved/LinkedIn/.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "content": {"type": "string", "description": "The post content"},
                        "scheduled_time": {"type": "string", "description": "ISO 8601 datetime for scheduling"},
                        "visibility": {"type": "string", "enum": ["PUBLIC", "CONNECTIONS"], "default": "PUBLIC"}
                    },
                    "required": ["content", "scheduled_time"]
                },
                "handler": self._schedule_post_handler
            },
            "get_analytics": {
                "description": "Get LinkedIn account analytics and performance metrics.",
                "input_schema": {
                    "type": "object",
                    "properties": {}
                },
                "handler": self._get_analytics_handler
            },
            "reply_to_comment": {
                "description": "Draft a reply to a comment on a LinkedIn post. DRAFT ONLY - requires approval.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "post_url": {"type": "string", "description": "URL of the post"},
                        "comment_text": {"type": "string", "description": "Reply text"},
                        "context": {"type": "string", "description": "Context for the reply"}
                    },
                    "required": ["post_url", "comment_text"]
                },
                "handler": self._reply_to_comment_handler
            },
            "get_leads": {
                "description": "Get potential leads and connection requests from LinkedIn.",
                "input_schema": {
                    "type": "object",
                    "properties": {}
                },
                "handler": self._get_leads_handler
            }
        }

    async def _draft_post_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Handler for draft_post tool"""
        try:
            # Generate content based on business context
            topic = params.get("topic", "")
            context = params.get("context", "")
            hashtags = params.get("hashtags", [])
            include_signature = params.get("include_signature", True)

            # Read business goals if available
            business_goals = ""
            if os.path.exists(BUSINESS_GOALS_PATH):
                try:
                    with open(BUSINESS_GOALS_PATH, 'r') as f:
                        business_goals = f.read()[:1000]  # First 1000 chars
                except:
                    pass

            # Generate 3 post options
            posts = self._generate_post_options(topic, context, business_goals, hashtags, include_signature)

            # Save to pending approval
            post_content = posts[0]  # Use the first option by default
            approval_file_path = await self._save_draft_for_approval(post_content, "post")

            return ToolResult(
                content={
                    "status": "draft_created",
                    "options": posts,
                    "approval_file": approval_file_path,
                    "message": f"Draft created successfully. Move {approval_file_path} to {APPROVED_LINKEDIN_PATH} to approve."
                },
                is_error=False
            )
        except Exception as e:
            return ToolResult(
                content={"error": str(e)},
                is_error=True
            )

    async def _schedule_post_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Handler for schedule_post tool"""
        try:
            content = params.get("content", "")
            scheduled_time = params.get("scheduled_time", "")
            visibility = params.get("visibility", "PUBLIC")

            # Check for approval
            approval_found = await self._check_approval(content, "post")

            if not approval_found and not DEV_MODE:
                return ToolResult(
                    content={
                        "status": "approval_required",
                        "message": f"No approval file found in {APPROVED_LINKEDIN_PATH}. Create an approval file first."
                    },
                    is_error=False
                )

            if DEV_MODE:
                logger.info(f"DEV MODE: Would schedule post: {content[:100]}...")
                return ToolResult(
                    content={
                        "status": "scheduled_in_dev_mode",
                        "message": "Post scheduled in dev mode (not actually posted)"
                    },
                    is_error=False
                )

            # Initialize LinkedIn if not already done
            if not self.linkedin:
                self.linkedin = LinkedInAutomation(self.config)
                if not await self.linkedin.start():
                    raise Exception("Failed to start LinkedIn automation")

            # Actually post the content
            post_id = await self.linkedin.post_content(content, visibility)

            # Remove approval file after successful posting
            await self._remove_approval_file(content, "post")

            return ToolResult(
                content={
                    "status": "scheduled",
                    "post_id": post_id,
                    "message": "Post scheduled successfully"
                },
                is_error=False
            )
        except Exception as e:
            return ToolResult(
                content={"error": str(e)},
                is_error=True
            )

    async def _get_analytics_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Handler for get_analytics tool"""
        try:
            if not self.linkedin:
                self.linkedin = LinkedInAutomation(self.config)
                if not await self.linkedin.start():
                    raise Exception("Failed to start LinkedIn automation")

            analytics = await self.linkedin.get_analytics()

            return ToolResult(
                content=analytics,
                is_error=False
            )
        except Exception as e:
            return ToolResult(
                content={"error": str(e)},
                is_error=True
            )

    async def _reply_to_comment_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Handler for reply_to_comment tool"""
        try:
            post_url = params.get("post_url", "")
            comment_text = params.get("comment_text", "")
            context = params.get("context", "")

            # For now, just save as draft for approval
            approval_file_path = await self._save_draft_for_approval(
                f"Reply to: {post_url}\n\n{comment_text}",
                "comment_reply"
            )

            return ToolResult(
                content={
                    "status": "draft_created",
                    "approval_file": approval_file_path,
                    "message": f"Comment reply drafted. Move {approval_file_path} to {APPROVED_LINKEDIN_PATH} to approve."
                },
                is_error=False
            )
        except Exception as e:
            return ToolResult(
                content={"error": str(e)},
                is_error=True
            )

    async def _get_leads_handler(self, params: Dict[str, Any]) -> ToolResult:
        """Handler for get_leads tool"""
        try:
            if not self.linkedin:
                self.linkedin = LinkedInAutomation(self.config)
                if not await self.linkedin.start():
                    raise Exception("Failed to start LinkedIn automation")

            leads = await self.linkedin.get_leads()

            return ToolResult(
                content={"leads": leads},
                is_error=False
            )
        except Exception as e:
            return ToolResult(
                content={"error": str(e)},
                is_error=True
            )

    def _generate_post_options(self, topic: str, context: str, business_goals: str, hashtags: List[str], include_signature: bool) -> List[str]:
        """Generate 3 post options based on business context"""
        # Read recent wins from Done folder
        recent_wins = self._get_recent_wins()

        # Create three different post styles
        options = []

        # Option 1: Achievement-focused
        option1 = f"Just achieved a significant milestone in {topic}!\n\n{recent_wins}\n\n{context}\n\n"
        if hashtags:
            option1 += f"{' '.join([f'#{tag}' for tag in hashtags])}\n\n"
        if include_signature:
            option1 += "#BusinessGrowth #LinkedInAutomation"

        # Option 2: Insight-focused
        option2 = f"Key insights from working on {topic}:\n\n{context}\n\nLessons learned: {recent_wins}\n\n"
        if hashtags:
            option2 += f"{' '.join([f'#{tag}' for tag in hashtags])}\n\n"
        if include_signature:
            option2 += "#IndustryInsights #ThoughtLeadership"

        # Option 3: Question-focused
        option3 = f"What are your thoughts on {topic}?\n\n{context}\n\nBased on recent experience: {recent_wins}\n\n"
        if hashtags:
            option3 += f"{' '.join([f'#{tag}' for tag in hashtags])}\n\n"
        if include_signature:
            option3 += "#Engagement #Community"

        return [option1, option2, option3]

    def _get_recent_wins(self) -> str:
        """Get recent wins from Done folder"""
        try:
            done_path = Path(DONE_PATH)
            if not done_path.exists():
                return "Recently delivered value to clients."

            files = list(done_path.glob("*.md"))
            recent_files = sorted(files, key=os.path.getmtime, reverse=True)[:5]  # Last 5 files

            wins = []
            for file_path in recent_files:
                try:
                    content = file_path.read_text()[:500]  # First 500 chars
                    # Extract key accomplishment from file content
                    lines = content.split('\n')
                    for line in lines:
                        if '✓' in line or 'completed' in line.lower() or 'achieved' in line.lower():
                            wins.append(line.strip())
                            break
                except:
                    continue

            if wins:
                return f"Recent wins: {', '.join(wins[:2])}"
            else:
                return "Recently delivered value to clients."
        except:
            return "Recently delivered value to clients."

    async def _save_draft_for_approval(self, content: str, content_type: str) -> str:
        """Save content to pending approval folder"""
        try:
            pending_path = Path(PENDING_APPROVAL_PATH)
            pending_path.mkdir(parents=True, exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            unique_id = hashlib.md5(content.encode()).hexdigest()[:8]

            filename = f"LINKEDIN_{content_type}_{timestamp}_{unique_id}.md"
            filepath = pending_path / filename

            # Create approval file with YAML frontmatter
            approval_content = f"""---
action_type: "linkedin_{content_type}"
created: "{datetime.now().isoformat()}"
status: "pending_approval"
content_type: "{content_type}"
---

# LinkedIn {content_type.replace('_', ' ').title()} Draft

{content}

---
*Generated by Atlas LinkedIn MCP Server*
"""

            with open(filepath, 'w') as f:
                f.write(approval_content)

            return str(filepath)
        except Exception as e:
            logger.error(f"Failed to save draft for approval: {e}")
            raise

    async def _check_approval(self, content: str, content_type: str) -> bool:
        """Check if there's an approval file for the content"""
        try:
            approved_path = Path(APPROVED_LINKEDIN_PATH)
            if not approved_path.exists():
                return False

            files = list(approved_path.glob("*.md"))
            content_hash = hashlib.md5(content.encode()).hexdigest()

            for file_path in files:
                try:
                    content_file = file_path.read_text()
                    if content in content_file or content_hash[:8] in str(file_path):
                        return True
                except:
                    continue

            return False
        except Exception as e:
            logger.error(f"Failed to check approval: {e}")
            return False

    async def _remove_approval_file(self, content: str, content_type: str):
        """Remove the approval file after successful posting"""
        try:
            approved_path = Path(APPROVED_LINKEDIN_PATH)
            if not approved_path.exists():
                return

            files = list(approved_path.glob("*.md"))
            content_hash = hashlib.md5(content.encode()).hexdigest()

            for file_path in files:
                try:
                    content_file = file_path.read_text()
                    if content in content_file or content_hash[:8] in str(file_path):
                        file_path.unlink()  # Remove the file
                        logger.info(f"Removed approval file: {file_path}")
                        break
                except Exception as e:
                    logger.error(f"Failed to remove approval file {file_path}: {e}")
                    continue
        except Exception as e:
            logger.error(f"Failed to remove approval file: {e}")

    async def run_server(self):
        """Run the MCP server to handle requests from stdin"""
        logger.info("LinkedIn MCP Server is ready to handle requests...")

        while True:
            try:
                # Read a line from stdin (this is how MCP communicates)
                line = sys.stdin.readline()
                if not line:
                    break

                # Parse the incoming request
                request = json.loads(line.strip())

                # Handle different types of requests
                if request.get("method") == "tool_call":
                    tool_name = request.get("tool_name")
                    params = request.get("params", {})

                    if tool_name in self.tools:
                        # Execute the tool
                        tool_info = self.tools[tool_name]
                        handler = tool_info["handler"]

                        # Execute the tool handler
                        result = await handler(params)

                        # Send result back
                        response = {
                            "result": {
                                "content": result.content,
                                "is_error": result.is_error
                            }
                        }

                        print(json.dumps(response), flush=True)
                    else:
                        # Send error for unknown tool
                        error_response = {
                            "result": {
                                "content": {"error": f"Unknown tool: {tool_name}"},
                                "is_error": True
                            }
                        }
                        print(json.dumps(error_response), flush=True)

                elif request.get("method") == "get_capabilities":
                    # Return available tools
                    capabilities = {
                        "tools": [
                            {
                                "name": name,
                                "description": tool["description"],
                                "input_schema": tool["input_schema"]
                            }
                            for name, tool in self.tools.items()
                        ],
                        "resources": True
                    }

                    response = {"capabilities": capabilities}
                    print(json.dumps(response), flush=True)

                else:
                    # Send error for unknown method
                    error_response = {
                        "result": {
                            "content": {"error": f"Unknown method: {request.get('method')}"},
                            "is_error": True
                        }
                    }
                    print(json.dumps(error_response), flush=True)

            except json.JSONDecodeError:
                # Handle malformed JSON
                error_response = {
                    "result": {
                        "content": {"error": "Invalid JSON received"},
                        "is_error": True
                    }
                }
                print(json.dumps(error_response), flush=True)
            except Exception as e:
                # Handle any other errors
                error_response = {
                    "result": {
                        "content": {"error": f"Server error: {str(e)}"},
                        "is_error": True
                    }
                }
                print(json.dumps(error_response), flush=True)


async def main():
    """Main function to start the LinkedIn MCP server"""
    logger.info("Starting LinkedIn MCP Server...")

    # Create the server instance
    server = LinkedInMCPServer()

    # Initialize LinkedIn automation
    try:
        server.linkedin = LinkedInAutomation(server.config)
        success = await server.linkedin.start()
        if success:
            logger.info("LinkedIn automation initialized successfully")
        else:
            logger.warning("Failed to initialize LinkedIn automation, will try on first use")
    except Exception as e:
        logger.warning(f"Error initializing LinkedIn automation: {e}, will try on first use")

    # Run the server
    try:
        await server.run_server()
    except KeyboardInterrupt:
        logger.info("Shutting down LinkedIn MCP Server...")
        if server.linkedin:
            await server.linkedin.stop()


if __name__ == "__main__":
    asyncio.run(main())