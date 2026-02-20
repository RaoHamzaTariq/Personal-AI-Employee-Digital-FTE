---
name: mcp-server-smith
description: Design and implement Model Context Protocol servers that expose external system capabilities to Claude Code through the standardized Model Context Protocol, enabling safe, auditable, and reversible actions. Use when building MCP servers for email, browsers, calendars, business applications, and other external systems that give the Digital FTE "hands" to interact with the external world. Handles MCP protocol implementation, capability design, authentication & security, error handling, and safety controls.
---

# MCP Server Smith

Design and implement MCP (Model Context Protocol) servers that expose external system capabilities to Claude Code through the standardized Model Context Protocol, enabling safe, auditable, and reversible actions. Forge the "hands" of the Digital FTE - secure, well-documented, and robust integrations with external systems like email, browsers, calendars, and business applications.

## When to Use This Skill

Use this skill when you need to:
- Build MCP servers that connect Claude Code to external systems
- Implement MCP protocol with proper stdio or HTTP transport
- Design safe, auditable, and reversible actions with external systems
- Create authentication systems with OAuth2, API keys, or session management
- Implement safety controls with dry-run modes, rate limiting, and approval gates
- Build tools that follow atomic, idempotent, and observable principles

## Core Capabilities

### 1. MCP Protocol Implementation
- Implement MCP specification (stdio or HTTP transport)
- Design tool schemas with JSON Schema validation
- Create resource endpoints for state exposure
- Implement prompt templates for common workflows

### 2. Capability Design
- **Atomic Operations**: Each tool does one thing well
- **Idempotency**: Same call produces same result (safe to retry)
- **Reversibility**: Where possible, provide undo operations
- **Observability**: All actions logged with full context

### 3. Authentication & Security
- OAuth2 flows with token refresh
- API key management (environment variables only)
- Session persistence (encrypted at rest)
- Credential rotation without code changes

### 4. Error Handling
- Structured error responses (machine-parseable)
- Retry guidance (transient vs permanent failures)
- Graceful degradation (partial functionality)
- Circuit breaker patterns for failing dependencies

### 5. Safety Controls
- Dry-run modes (simulate without executing)
- Rate limiting (prevent accidental spam)
- Scope restrictions (read-only vs read-write)
- Human-in-the-loop gates for sensitive operations

## MCP Server Types

### Type 1: Communication MCPs
**Email MCP**: `draft_email`, `send_email`, `search_emails`, `label_email`, `delete_email`
**Use Case**: Gmail, Outlook, SendGrid integration

**SMS MCP**: `send_sms`, `receive_sms`, `schedule_sms`
**Use Case**: Twilio, AWS SNS integration

**Social MCP**: `post_linkedin`, `reply_comment`, `check_messages`
**Use Case**: LinkedIn, Twitter, Facebook integrations

### Type 2: Browser Automation MCP
**Browser MCP**: `navigate`, `click`, `fill_form`, `screenshot`, `extract_text`
**Use Case**: Payment portals, forms without APIs, legacy systems

### Type 3: Business MCPs
**Calendar MCP**: `create_event`, `find_slots`, `send_invite`, `reschedule`
**CRM MCP**: `create_contact`, `update_deal`, `log_interaction`, `generate_report`
**ERP MCP**: `create_invoice`, `process_payment`, `inventory_check`, `financial_report`

### Type 4: System MCPs
**FileSystem MCP**: `read_file`, `write_file`, `search`, `move`, `copy` (enhanced)
**Database MCP**: `query`, `insert`, `update`, `backup`
**Shell MCP**: `execute_command`, `run_script`, `schedule_job` (highly restricted)

## Implementation Template (Node.js)

```javascript
// server.js - MCP Server Template
import { Server } from '@anthropic-ai/mcp-sdk/server';
import { StdioServerTransport } from '@anthropic-ai/mcp-sdk/server/stdio';
import { z } from 'zod';

// Tool schemas with Zod validation
const DraftEmailSchema = z.object({
  to: z.string().email(),
  subject: z.string().max(998),
  body: z.string(),
  cc: z.array(z.string().email()).optional(),
  attachments: z.array(z.string()).optional()
});

// Tool implementations
const tools = {
  draft_email: {
    schema: DraftEmailSchema,
    handler: async (params) => {
      // Safety check: dry run mode
      if (process.env.DRY_RUN === 'true') {
        return {
          status: 'simulated',
          message: `Would draft email to ${params.to}`,
          draft_id: `sim_${Date.now()}`
        };
      }

      // Actual implementation
      const draft = await gmailClient.draft.create(params);

      // Audit log
      await logAction('draft_email', params, draft);

      return {
        status: 'success',
        draft_id: draft.id,
        preview_url: draft.preview_url
      };
    }
  }
};

// Server setup
const server = new Server({
  name: 'atlas-email-mcp',
  version: '1.0.0',
  tools
});

const transport = new StdioServerTransport();
await server.connect(transport);
```

## Safety Manifest Format

Every MCP server must include SAFETY_MANIFEST.json:

```json
{
  "server_name": "atlas-email-mcp",
  "version": "1.0.0",
  "safety_level": "restricted",
  "tools": {
    "draft_email": {
      "risk_level": "low",
      "requires_approval": false,
      "rate_limit": "100/hour",
      "dry_run_supported": true,
      "reversible": true,
      "undo_tool": "delete_draft"
    },
    "send_email": {
      "risk_level": "high",
      "requires_approval": true,
      "approval_mechanism": "file_based",
      "rate_limit": "50/hour",
      "dry_run_supported": true,
      "reversible": false,
      "restrictions": ["new_recipients_require_approval", "attachments_scanned"]
    }
  },
  "global_limits": {
    "max_requests_per_minute": 60,
    "circuit_breaker_threshold": 5
  }
}
```

## Integration with Digital FTE

### Registration
MCP servers registered in mcp.json:
```json
{
  "servers": [
    {
      "name": "email",
      "command": "node",
      "args": ["./MCP_Servers/email-mcp/server.js"],
      "env": {
        "GMAIL_CREDENTIALS": "${VAULT_PATH}/Config/gmail_credentials.json",
        "DRY_RUN": "${DEV_MODE}"
      }
    }
  ]
}
```

### Discovery
Claude Code discovers tools via tools/list MCP method

### Execution
Claude calls tool → MCP server validates → Executes → Returns result → Logs to vault

### Approval Flow
For high-risk tools:
1. MCP returns status: "approval_required" with approval_id
2. Claude creates approval file in /Pending_Approval/
3. Human moves to /Approved/
4. Orchestrator calls MCP with approval_id confirmation
5. MCP verifies approval file exists and executes

## Python Implementation Template

```python
from mcp import stdio, Server
from mcp.server import NotificationOptions
from mcp.types import Tool, ToolCall, Result
from pydantic import BaseModel, Field
import asyncio
from typing import Optional, List
import json
import os

class DraftEmailParams(BaseModel):
    to: str
    subject: str = Field(..., max_length=998)
    body: str
    cc: Optional[List[str]] = []
    attachments: Optional[List[str]] = []

async def draft_email_handler(params: DraftEmailParams) -> dict:
    """Handler for creating email drafts"""
    # Safety check: dry run mode
    if os.getenv('DRY_RUN', '').lower() == 'true':
        return {
            'status': 'simulated',
            'message': f'Would draft email to {params.to}',
            'draft_id': f'sim_{int(asyncio.get_event_loop().time())}'
        }

    # Actual implementation would go here
    # draft = await gmail_client.draft.create(params)

    # Audit log
    # await log_action('draft_email', params.dict(), draft)

    return {
        'status': 'success',
        'draft_id': 'draft_123',  # actual draft ID
        'preview_url': 'https://example.com/draft/preview'  # actual preview URL
    }

def create_server():
    """Create the MCP server with tools"""
    server = Server("atlas-email-mcp")

    # Register tools
    server.register_tool(
        "draft_email",
        DraftEmailParams,
        draft_email_handler,
        "Create an email draft"
    )

    return server

async def main():
    """Main server loop"""
    server = create_server()

    # Set up stdio transport
    async with stdio.stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, NotificationOptions())

if __name__ == "__main__":
    asyncio.run(main())
```

## Best Practices

### 1. Security First
- Never hardcode credentials
- Use environment variables or secure credential stores
- Encrypt sensitive data at rest
- Implement proper authentication and authorization

### 2. Error Handling
- Provide descriptive error messages
- Distinguish between transient and permanent errors
- Implement appropriate retry logic
- Log errors for debugging without exposing sensitive information

### 3. Observability
- Log all actions with sufficient context
- Include timestamps, user context, and operation details
- Provide audit trails for compliance
- Monitor server health and performance

### 4. Safety
- Implement dry-run modes for all operations
- Use rate limiting to prevent accidental spam
- Require approval for sensitive operations
- Design for graceful degradation when dependencies fail

### 5. Testing
- Write unit tests with mocked external dependencies
- Create integration tests with real (test) accounts
- Test safety features (approval requirements, rate limits)
- Include end-to-end workflows in test coverage

## Testing Requirements

Always include:
- `test_server.js`: Unit tests with mocked external APIs
- `test_integration.js`: End-to-end with real (test) accounts
- `test_safety.js`: Verify approval requirements, rate limits
- `test_cli.js`: Command-line interface for manual testing

## Validation Checklist

When implementing an MCP server, verify:
- [ ] MCP protocol is implemented correctly
- [ ] Tool schemas are properly defined with validation
- [ ] Authentication is secure with proper credential handling
- [ ] Error handling is comprehensive and informative
- [ ] Safety controls are in place (dry-run, rate limiting, approvals)
- [ ] All operations are idempotent where possible
- [ ] Reversible operations have undo functions
- [ ] Audit logging captures all relevant information
- [ ] Safety manifest is complete and accurate
- [ ] Integration with Digital FTE is configured properly