# WhatsApp MCP Server

WhatsApp Web automation for HamzAI (Gold Tier).

## Features

- **Message Sending**: Send WhatsApp messages via Playwright automation.
- **Read Marking**: Mark chats as read.
- **HITL Approval**: All messages require human approval before sending.

## Safety Controls (HITL Gatekeeper)

- **Mandatory Approval**: All WhatsApp messages require explicit human approval.
- **Dry-Run Mode**: Simulate actions without sending actual messages.
- **Audit Logging**: All actions are recorded in `AI_Employee_Vault/Logs/whatsapp_audit_YYYYMM.jsonl`.

## Configuration

The server uses environment variables defined in `.env`:

- `WHATSAPP_SESSION_PATH`: Path to WhatsApp session data
- `VAULT_PATH`: Path to AI Employee Vault
- `DRY_RUN`: Enable/disable actual message sending

## Implementation Details

- **Language**: Python 3.10+
- **Transport**: Stdio
- **Library**: `mcp[stdio]`
- **WhatsApp Access**: Playwright automation of WhatsApp Web

## Available Tools

| Tool | Description |
|------|-------------|
| `whatsapp_send_message` | Send message with approval file creation |
| `whatsapp_mark_read` | Mark chat as read |
