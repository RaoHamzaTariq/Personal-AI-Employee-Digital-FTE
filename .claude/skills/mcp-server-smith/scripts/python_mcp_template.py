#!/usr/bin/env python3
"""
Template for creating Python-based Model Context Protocol servers.

This template provides a foundation for building MCP servers that can
integrate with external services like email, social media, and business
applications for the Digital FTE system.
"""

import asyncio
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from mcp import stdio, Server
from mcp.server import NotificationOptions
from mcp.types import CallToolResult, Tool, TextContent, Error
from pydantic import BaseModel, Field, ValidationError
import aiohttp
import pydantic


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple rate limiter implementation."""

    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.requests = {}

    async def is_allowed(self, key: str) -> bool:
        """Check if a request is allowed based on rate limits."""
        now = datetime.now().timestamp()
        if key not in self.requests:
            self.requests[key] = []

        # Remove requests older than 1 minute
        minute_ago = now - 60
        self.requests[key] = [
            req_time for req_time in self.requests[key]
            if req_time > minute_ago
        ]

        # Check if under limit
        if len(self.requests[key]) < self.requests_per_minute:
            self.requests[key].append(now)
            return True

        return False


class SafetyManager:
    """Manages safety controls for MCP server."""

    def __init__(self):
        self.dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'
        self.approval_dir = Path(os.getenv('VAULT_PATH', '.')) / 'Pending_Approval'
        self.approved_dir = Path(os.getenv('VAULT_PATH', '.')) / 'Approved'

    def is_dry_run(self) -> bool:
        """Check if server is in dry-run mode."""
        return self.dry_run

    async def request_approval(self, operation_id: str, tool_name: str, params: Dict[str, Any]) -> str:
        """Create an approval request file."""
        if not self.approval_dir.exists():
            self.approval_dir.mkdir(parents=True)

        approval_file = self.approval_dir / f"APPROVAL_{int(datetime.now().timestamp())}_{operation_id}.md"

        content = f"""---
id: {operation_id}
tool: {tool_name}
status: pending_approval
request_timestamp: "{datetime.now().isoformat()}"
---
## Action Required: {tool_name}

**Operation ID:** {operation_id}

**Parameters:**
```json
{json.dumps(params, indent=2)}
```

**Action:**
Please review the above parameters and move this file to the `{self.approved_dir}` folder to approve, or to the `Rejected` folder to deny.

**Note:** This operation requires approval due to its sensitive nature.
"""

        async with aiofiles.open(approval_file, 'w') as f:
            await f.write(content)

        return str(approval_file)


class AuditLogger:
    """Logs all MCP server actions for auditing."""

    def __init__(self, log_dir: str = "./logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.log_file = self.log_dir / f"mcp_audit_{datetime.now().strftime('%Y%m%d')}.log"

    async def log_action(self, action: str, params: Dict[str, Any], result: Any):
        """Log an action with its parameters and result."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "params": self._sanitize_params(params),
            "result": result,
            "server": os.getenv('SERVER_NAME', 'python-mcp-template')
        }

        async with aiofiles.open(self.log_file, 'a') as f:
            await f.write(json.dumps(log_entry) + '\n')

    def _sanitize_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive information from params before logging."""
        sanitized = params.copy()
        sensitive_keys = ['password', 'token', 'key', 'secret', 'authorization']

        for key in sensitive_keys:
            if key in sanitized:
                sanitized[key] = '[REDACTED]'

        return sanitized


class MCPServerTemplate:
    """Template for creating MCP servers."""

    def __init__(self):
        self.server = Server(
            name=os.getenv('SERVER_NAME', 'atlas-generic-mcp'),
            version='1.0.0'
        )
        self.rate_limiter = RateLimiter(
            requests_per_minute=int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))
        )
        self.safety_manager = SafetyManager()
        self.audit_logger = AuditLogger()
        self.session: Optional[aiohttp.ClientSession] = None

    async def initialize(self):
        """Initialize the MCP server."""
        self.session = aiohttp.ClientSession()

        # Register tools
        await self._register_tools()

    async def _register_tools(self):
        """Register available tools with the server."""
        # Example: A simple echo tool (can be removed in actual implementation)
        class EchoParams(BaseModel):
            message: str = Field(..., description="Message to echo back")

        async def echo_handler(params: EchoParams) -> Dict[str, Any]:
            return {"echoed": params.message, "timestamp": datetime.now().isoformat()}

        self.server.register_tool(
            "echo",
            EchoParams,
            echo_handler,
            "Echo back a message"
        )

        # Example: Email draft tool
        class DraftEmailParams(BaseModel):
            to: str = Field(..., description="Recipient email address")
            subject: str = Field(..., max_length=998, description="Email subject")
            body: str = Field(..., description="Email body content")
            cc: Optional[List[str]] = Field(default=[], description="CC recipients")
            bcc: Optional[List[str]] = Field(default=[], description="BCC recipients")

        async def draft_email_handler(params: DraftEmailParams) -> Dict[str, Any]:
            try:
                # Check rate limit
                rate_key = f"email:{params.to}"
                if not await self.rate_limiter.is_allowed(rate_key):
                    raise ValueError("Rate limit exceeded")

                # Dry-run mode
                if self.safety_manager.is_dry_run():
                    result = {
                        "status": "simulated",
                        "message": f"Would draft email to {params.to}",
                        "draft_id": f"sim_{int(datetime.now().timestamp())}"
                    }
                else:
                    # Actual implementation would go here
                    result = {
                        "status": "drafted",
                        "draft_id": f"draft_{int(datetime.now().timestamp())}",
                        "preview_url": "https://example.com/preview"
                    }

                # Log the action
                await self.audit_logger.log_action(
                    "draft_email",
                    params.dict(),
                    result
                )

                return result
            except ValidationError as e:
                raise ValueError(f"Invalid parameters: {e}")

        self.server.register_tool(
            "draft_email",
            DraftEmailParams,
            draft_email_handler,
            "Create an email draft"
        )

        # Example: High-risk operation that requires approval
        class SendEmailParams(BaseModel):
            to: str = Field(..., description="Recipient email address")
            subject: str = Field(..., max_length=998, description="Email subject")
            body: str = Field(..., description="Email body content")

        async def send_email_handler(params: SendEmailParams) -> Dict[str, Any]:
            try:
                # High-risk operations require approval
                operation_id = f"send_{int(datetime.now().timestamp())}"

                if self.safety_manager.is_dry_run():
                    result = {
                        "status": "simulated",
                        "message": f"Would send email to {params.to}",
                        "operation_id": operation_id
                    }
                else:
                    # Create approval request
                    approval_file = await self.safety_manager.request_approval(
                        operation_id,
                        "send_email",
                        params.dict()
                    )

                    result = {
                        "status": "approval_required",
                        "operation_id": operation_id,
                        "approval_file": approval_file
                    }

                # Log the action
                await self.audit_logger.log_action(
                    "send_email",
                    params.dict(),
                    result
                )

                return result
            except ValidationError as e:
                raise ValueError(f"Invalid parameters: {e}")

        self.server.register_tool(
            "send_email",
            SendEmailParams,
            send_email_handler,
            "Send an email (requires approval)"
        )

    async def run(self):
        """Run the MCP server."""
        await self.initialize()

        logger.info("Starting MCP server...")

        try:
            # Set up stdio transport
            async with stdio.stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    NotificationOptions()
                )
        except Exception as e:
            logger.error(f"Server error: {e}")
            raise
        finally:
            if self.session:
                await self.session.close()


async def main():
    """Main entry point."""
    server = MCPServerTemplate()

    try:
        await server.run()
    except KeyboardInterrupt:
        logger.info("Server interrupted by user")
    except Exception as e:
        logger.error(f"Server failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # We need to install aiofiles for async file operations
    try:
        import aiofiles
    except ImportError:
        print("This template requires the 'aiofiles' package. Please install it:")
        print("pip install aiofiles")
        sys.exit(1)

    asyncio.run(main())