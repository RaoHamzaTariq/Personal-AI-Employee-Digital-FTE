import asyncio
import os
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from mcp.server import Server, NotificationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("calendar-mcp")

class EventParams(BaseModel):
    title: str = Field(..., description="Event title")
    start_time: str = Field(..., description="ISO 8601 start time")
    duration: int = Field(60, description="Duration in minutes")

class RescheduleParams(BaseModel):
    event_id: str = Field(..., description="Unique ID of the event to move")
    new_start: str = Field(..., description="ISO 8601 new start time")

def create_server():
    server = Server("hamzai-calendar-mcp")

    @server.list_tools()
    async def handle_list_tools() -> List[Tool]:
        return [
            Tool(
                name="book_meeting",
                description="Book a new meeting on the calendar",
                inputSchema=EventParams.schema()
            ),
            Tool(
                name="reschedule_event",
                description="Move an existing event to a new time",
                inputSchema=RescheduleParams.schema()
            )
        ]

    @server.call_tool()
    async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
        if name == "book_meeting":
            logger.info(f"Booking {arguments['title']} at {arguments['start_time']}")
            return [TextContent(type="text", text=f"SUCCESS: Meeting '{arguments['title']}' booked.")]
        elif name == "reschedule_event":
            logger.info(f"Rescheduling {arguments['event_id']} to {arguments['new_start']}")
            return [TextContent(type="text", text=f"SUCCESS: Event {arguments['event_id']} moved to {arguments['new_start']}.")]
        return [TextContent(type="text", text="ERROR: Tool not found.")]

    return server

async def main():
    async with stdio_server() as (read, write):
        await create_server().run(read, write, NotificationOptions())

if __name__ == "__main__":
    asyncio.run(main())
