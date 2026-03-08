---
name: mcp-builder
description: Build reusable MCP servers with stdio transport for local Claude Code. Use when creating new MCP servers (e.g., Odoo, Gmail, LinkedIn) with @modelcontextprotocol/python-sdk, MCPServer/FastMCP, stdio default transport, tool definitions, DRY_RUN support, .env loading, and Pending_Approval workflow integration.
---

# MCP Builder Skill (Stdio Server for Local Claude Code)

Builds production-ready MCP servers using **stdio transport** for local Claude Code integration.

## Context7 Sourced Syntax (Stdio Transport)

### FastMCP Recommended Approach (Gold Standard)

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    name="Service Name MCP",
    description="Short description of what this server can do",
    json_response=True
)


@mcp.tool()
def tool_name(param1: str, param2: int = 10) -> str:
    """Tool description"""
    return json.dumps({"result": f"Result: {param1}", "param2": param2})


@mcp.resource("resource://{name}")
def get_resource(name: str) -> str:
    """Resource handler"""
    return json.dumps({"greeting": f"Hello, {name}!"})


@mcp.prompt()
def create_prompt(name: str, style: str = "friendly") -> str:
    """Prompt template"""
    return f"Write a {style} greeting for {name}."


# stdio is DEFAULT - no transport arg needed
if __name__ == "__main__":
    mcp.run()
```

### MCPServer Alternative (More Complex)

```python
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("Server Name", json_response=True)


@mcp.tool()
def tool_name(param1: str, param2: int = 10) -> str:
    """Tool description"""
    return json.dumps({"result": f"Result: {param1}", "param2": param2})


# stdio is DEFAULT - no transport arg needed
if __name__ == "__main__":
    mcp.run()
```

## When to Use This Skill

- Building a new MCP server for Odoo, Gmail, LinkedIn, etc.
- Creating tool definitions with pydantic schemas
- Setting up stdio transport for Claude Code integration
- Adding DRY_RUN support and .env handling
- Implementing Pending_Approval workflow hooks

## Workflow

### Step 1: Collect Requirements
Ask the user for:
1. Server name (e.g., "odoo")
2. Main tools needed (list with descriptions)
3. Target library/API (e.g., Odoo 19 JSON-2)

### Step 2: Generate Folder Structure
Create `/mcp_servers/[name]-mcp/` with:
- `package.json` (dependencies: @modelcontextprotocol/sdk, zod)
- `src/index.js` or `src/server.py` (full working MCP server)
- `.env.example`
- `README.md`

### Step 3: Implement MCP Server
- Use proper tool decorators with pydantic schemas
- Support DRY_RUN=true environment variable
- Load .env for configuration
- Add error logging

### Step 4: Output Registration Command
Provide the exact `claude mcp add` command to register the server.

## MCP Server Template (Python - FastMCP)

```python
#!/usr/bin/env python3
"""
{SERVICE_NAME} MCP Server – stdio transport for local Claude Desktop / Claude Code
Created: {YYYY-MM-DD}
"""

import os
import json
import logging
from typing import Any

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

# ─── Configuration ────────────────────────────────────────────────
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("{service}-mcp")

DRY_RUN = os.getenv("DRY_RUN", "false").lower() in ("true", "1", "yes", "on")

# Load your service credentials / endpoints
{SERVICE_ENV_VARS}

# ─── MCP Server ───────────────────────────────────────────────────
mcp = FastMCP(
    name="{Nice Service Name} MCP",
    description="{Short description what this server can do}",
    json_response=True
)

# ─── Tools ────────────────────────────────────────────────────────

@mcp.tool()
def example_tool(param1: str, param2: int = 10) -> str:
    """Tool description"""
    logger.info(f"Called example_tool with param1={param1}, param2={param2}")

    if DRY_RUN:
        logger.info("DRY_RUN enabled - simulating action")
        return json.dumps({"status": "dry_run", "param1": param1, "param2": param2})

    # Actual implementation here - return JSON string
    result = {"result": f"Processed {param1} with {param2}"}
    return json.dumps(result)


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
```

## Claude Code Registration (Stdio)

For local Claude Code, add via:

```bash
claude mcp add [name] python /path/to/server.py
```

Or in `claude.json`:

```json
{
  "mcpServers": {
    "[name]": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```

## Odoo JSON-RPC Integration

See [references/odoo_json2.md](references/odoo_json2.md) for complete Odoo JSON-RPC examples including:
- Standard JSON-RPC (Odoo 17/18/19 Community) - Most compatible
- JSON-2 API (Odoo 19+ Enterprise)
- Invoice creation, posting, search_read examples
- Complete MCP server template with all features

## Pending_Approval Workflow

When the MCP server needs human approval:
1. Create approval file in `/AI_Employee_Vault/Pending_Approval/[platform]/`
2. Wait for human to move file to `/Approved/`
3. Execute the action
4. Log to `/Done/`

## Output Requirements

After building, provide:
1. Complete folder at `/mcp_servers/[name]-mcp/`
2. Package.json with proper scripts
3. Full working server code
4. `.env.example` with all required variables
5. README.md with run commands
6. Exact `claude mcp add` command
