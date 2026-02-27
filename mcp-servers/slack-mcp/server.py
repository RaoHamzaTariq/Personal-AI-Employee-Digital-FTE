import asyncio
import os
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from mcp.server import Server, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("slack-mcp")

class MsgParams(BaseModel):
    channel: str = Field(..., description="Target channel (e.g., #ops, #general)")
    text: str = Field(..., description="Message text")

def create_server():
    server = Server("hamzai-slack-mcp")

    @server.list_tools()
    async def handle_list_tools() -> List[Tool]:
        return [
            Tool(
                name="send_slack_message",
                description="Send a message to a Slack channel",
                inputSchema=MsgParams.schema()
            )
        ]

    @server.call_tool()
    async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        if name == "send_slack_message":
            logger.info(f"Sending to {arguments['channel']}: {arguments['text']}")
            return [TextContent(type="text", text=f"SUCCESS: Message sent to {arguments['channel']}.")]
        return [TextContent(type="text", text="ERROR: Tool not found.")]

    return server

async def main():
    async with stdio_server() as (read, write):
        await create_server().run(read, write, NotificationOptions())

if __name__ == "__main__":
    asyncio.run(main())
