"""
Model Context Protocol implementation for LinkedIn MCP Server
"""

from dataclasses import dataclass
from typing import Dict, List, Any, Callable, Optional, Union
import json
import sys
import asyncio


@dataclass
class ToolResult:
    """Result from executing a tool"""
    content: Union[Dict[str, Any], str]
    is_error: bool = False
    error_message: Optional[str] = None


@dataclass
class Tool:
    """Definition of an MCP tool"""
    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: Callable[[Dict[str, Any]], ToolResult]


@dataclass
class Resource:
    """Definition of an MCP resource"""
    uri: str
    name: str
    mime_type: str
    size: Optional[int] = None
    created_at: Optional[str] = None


class BaseServer:
    """Base MCP server class"""

    def __init__(self):
        self.tools: Dict[str, Tool] = {}
        self.resources: List[Resource] = []

    def add_tool(self, tool: Tool):
        """Add a tool to the server"""
        self.tools[tool.name] = tool

    async def execute_tool(self, tool_name: str, params: Dict[str, Any]) -> ToolResult:
        """Execute a tool with the given parameters"""
        if tool_name not in self.tools:
            return ToolResult(
                content={"error": f"Tool {tool_name} not found"},
                is_error=True
            )

        try:
            tool = self.tools[tool_name]
            result = tool.handler(params)
            return result
        except Exception as e:
            return ToolResult(
                content={"error": str(e)},
                is_error=True
            )


class StdioTransport:
    """Transport layer for MCP over stdio"""

    def __init__(self):
        pass

    async def send_response(self, response: Dict[str, Any]):
        """Send response to MCP client"""
        print(json.dumps(response), flush=True)

    async def read_request(self) -> Optional[Dict[str, Any]]:
        """Read request from MCP client"""
        try:
            line = sys.stdin.readline()
            if not line:
                return None
            return json.loads(line.strip())
        except:
            return None


class MCPServer:
    """Complete MCP server implementation"""

    def __init__(self, server: BaseServer):
        self.server = server
        self.transport = StdioTransport()

    async def handle_request(self, request: Dict[str, Any]):
        """Handle an incoming MCP request"""
        request_type = request.get("method")

        if request_type == "tool_call":
            tool_name = request.get("tool_name")
            params = request.get("params", {})

            result = await self.server.execute_tool(tool_name, params)

            response = {
                "result": {
                    "content": result.content,
                    "is_error": result.is_error
                }
            }

        elif request_type == "list_resources":
            resources = self.server.get_resources()
            response = {
                "resources": [r.__dict__ for r in resources]
            }

        elif request_type == "get_capabilities":
            response = {
                "tools": [name for name in self.server.tools.keys()],
                "supports_resources": True
            }

        else:
            response = {
                "error": f"Unknown request type: {request_type}"
            }

        await self.transport.send_response(response)

    async def run(self):
        """Run the MCP server"""
        print("MCP Server Ready", file=sys.stderr)

        while True:
            request = await self.transport.read_request()
            if request is None:
                break

            await self.handle_request(request)