# MCP Server Smith Skill

This skill provides comprehensive tools for designing and implementing Model Context Protocol (MCP) servers that give the Digital FTE "hands" to interact with external systems in a safe, auditable, and reversible way.

## Overview

The MCP Server Smith skill helps create secure, well-documented, and robust integrations with external systems like email, browsers, calendars, and business applications. The skill emphasizes:

- MCP protocol implementation with proper stdio or HTTP transport
- Safe, auditable, and reversible actions with external systems
- Authentication and security with OAuth2, API keys, and session management
- Error handling with structured responses and retry guidance
- Safety controls including dry-run modes, rate limiting, and approval gates

## Key Capabilities

1. **MCP Protocol Implementation** - Implement stdio or HTTP transport with JSON Schema validation
2. **Capability Design** - Build atomic, idempotent, reversible, and observable tools
3. **Authentication & Security** - Handle OAuth2, API keys, and credential management
4. **Error Handling** - Provide structured error responses and circuit breakers
5. **Safety Controls** - Implement dry-run modes, rate limiting, and approval gates

## MCP Server Types

### Communication MCPs
- **Email MCP**: `draft_email`, `send_email`, `search_emails`, `label_email`, `delete_email`
- **SMS MCP**: `send_sms`, `receive_sms`, `schedule_sms`
- **Social MCP**: `post_linkedin`, `reply_comment`, `check_messages`

### Browser Automation MCP
- **Browser MCP**: `navigate`, `click`, `fill_form`, `screenshot`, `extract_text`

### Business MCPs
- **Calendar MCP**: `create_event`, `find_slots`, `send_invite`, `reschedule`
- **CRM MCP**: `create_contact`, `update_deal`, `log_interaction`, `generate_report`
- **ERP MCP**: `create_invoice`, `process_payment`, `inventory_check`, `financial_report`

### System MCPs
- **FileSystem MCP**: `read_file`, `write_file`, `search`, `move`, `copy` (enhanced)
- **Database MCP**: `query`, `insert`, `update`, `backup`
- **Shell MCP**: `execute_command`, `run_script`, `schedule_job` (highly restricted)

## Usage Examples

### Creating an MCP server:
```bash
# Use the templates provided in scripts/
cp scripts/node_mcp_template.js ./my-server/server.js
```

### Registering MCP servers in configuration:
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

### Testing MCP servers:
```bash
# Run unit tests
node test_server.js

# Run integration tests
node test_integration.js

# Run safety tests
node test_safety.js

# Manual testing
node test_cli.js
```

## Reference Materials

- `references/implementation-patterns.md` - Detailed implementation patterns and examples
- `references/testing-configuration.md` - Complete testing and configuration schemas

## Scripts Included

- `python_mcp_template.py` - Python MCP server template
- `node_mcp_template.js` - Node.js MCP server template