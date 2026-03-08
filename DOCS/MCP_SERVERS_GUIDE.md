# 🔌 MCP Servers: Technical Specification & Protocol Guide

The **Model Context Protocol (MCP)** is the communication standard that allows the HamzAI AI (The Brain) to interact with external services (The Hands). This guide provides a deep-dive into the technical implementation, JSON-RPC schemas, and safety architectures of every active server in the Gold Tier system.

---

## 🛰️ The Communication Protocol (JSON-RPC 2.0)

HamzAI MCP servers operate as secondary Python processes that communicate with the main Orchestrator over **Standard Input (stdin)** and **Standard Output (stdout)**.

### 1. The Execution Lifecycle
1. **Request**: The AI agent sends a JSON request to the server's `stdin`.
2. **Parsing**: The server validates the request against the JSON-RPC 2.0 specification.
3. **Execution**: The server performs the logic (e.g., querying Odoo or writing a Vault file).
4. **Response**: The server returns a JSON object to the orchestrator's `stdout`.

### 2. Request Schema Example (Tool Call)
```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "draft_linkedin_post",
    "arguments": {
      "content": "Professional update regarding my FTE...",
      "metadata": {"source": "ceo_briefing"}
    }
  },
  "id": "req_12345"
}
```

---

## 🛠️ Exhaustive Tool Specification

Each MCP server provides a unique "Capability Set". Below are the granular schemas for every active tool.

### 1. Odoo ERP Server (`mcp-servers/odoo-mcp/`)
Logic: Communicates over XML-RPC 2.0 to the Docker-based Odoo 17 instance.

| Tool Name | Arguments | Output |
| :--- | :--- | :--- |
| `get_financial_report` | `report_type` (profit_loss/balance_sheet), `days` (int) | Markdown summary of Revenue/Expenses. |
| `search_partners` | `query` (name/email) | Array of JSON objects from `res.partner`. |
| `create_odoo_invoice` | `partner_id` (int), `amount` (float), `description` (str) | ID of the created Draft Invoice. |

### 2. LinkedIn Strategic Server (`mcp-servers/linkedin-mcp/`)
Logic: Operates at Level 2 (Drafting only). Does NOT send directly.

| Tool Name | Arguments | Output |
| :--- | :--- | :--- |
| `draft_linkedin_post` | `content` (str), `media_paths` (list, optional) | Success message + Absolute Path to the MD draft. |
| `get_post_analytics` | `post_url` (str) | Structured engagement stats (Likes, Shares, Comments). |

### 3. Email Engine Server (`mcp-servers/email-mcp/`)
Logic: Interfaces with the Google API Client.

| Tool Name | Arguments | Output |
| :--- | :--- | :--- |
| `search_emails` | `query` (str), `max_results` (int) | Snippets of matching emails + Thread IDs. |
| `draft_gmail_reply` | `thread_id` (str), `body` (str) | Success confirmation message. |

### 4. Social Media Servers (Facebook, LinkedIn & X)
Logic: Handles approval workflow for social media posts and engagement.

| Tool Name | Arguments | Output |
| :--- | :--- | :--- |
| `draft_facebook_post` | `content` (str), `topic` (str, optional) | Success message + Absolute Path to the MD draft in `Pending_Approval/Facebook/`. |
| `draft_linkedin_post` | `content` (str), `topic` (str, optional) | Success message + Absolute Path to the MD draft in `Pending_Approval/LinkedIn/`. |
| `draft_x_post` | `content` (str), `topic` (str, optional) | Success message + Absolute Path to the MD draft in `Pending_Approval/X/`. |
| `approve_facebook_post` | `content` (str) | Marks a Facebook post as approved by creating a file in `Approved/Facebook/`. |
| `approve_linkedin_post` | `content` (str) | Marks a LinkedIn post as approved by creating a file in `Approved/LinkedIn/`. |
| `approve_x_post` | `content` (str) | Marks an X post as approved by creating a file in `Approved/X/`. |
| `reject_facebook_post` | `content` (str) | Marks a Facebook post as rejected by creating a file in `Rejected/Facebook/`. |
| `reject_linkedin_post` | `content` (str) | Marks a LinkedIn post as rejected by creating a file in `Rejected/LinkedIn/`. |
| `reject_x_post` | `content` (str) | Marks an X post as rejected by creating a file in `Rejected/X/`. |
| `check_facebook_post_status` | `content` (str) | Checks if a Facebook post has been approved. |
| `check_linkedin_post_status` | `content` (str) | Checks if a LinkedIn post has been approved. |
| `check_x_post_status` | `content` (str) | Checks if an X post has been approved. |

---

## 🛡️ The Safety Manifest Architecture

Every MCP server includes a `SAFETY_MANIFEST.json` file. This is a technical boundary that the AI cannot modify. It defines the "Permissions" for each tool call.

### Safety Metadata Fields:
- **`risk_level`**: (LOW / MEDIUM / HIGH).
- **`requires_approval`**: (true / false).
- **`idempotent`**: (true / false). Identifies tools that can be called multiple times without side effects.
- **`timeout_ms`**: Maximum execution time before the orchestrator kills the request.

---

## 🧬 Inter-Process Communication (Dev-Level)

The MCP server logic is built on the `mcp.server` Python library. 

### Server Initialization Loop:
1. **`server = Server("odoo-mcp")`**: Instantiates the protocol.
2. **`@server.tool()`**: A decorator that registers a Python function as a tool.
3. **`@server.list_tools()`**: Exposes the manifest to the Claude agent so it knows what it "can" do.
4. **`server.run()`**: Starts the infinite loop listening on `sys.stdin`.

---

## 🧪 Advanced Debugging & Testing

### 1. CLI Handshake Test
To verify an MCP server is functional without running the full HamzAI system:
```powershell
cd mcp-servers/odoo-mcp
python server.py
# Paste this valid JSON into the terminal:
{"jsonrpc": "2.0", "method": "initialize", "params": {}, "id": 1}
```
**Success Response**: A JSON object containing the server info and capabilities.

### 2. Log Analysis
Check the specific MCP log for tool-call failures:
- `AI_Employee_Vault/Logs/mcp_odoo.log`
- `AI_Employee_Vault/Logs/mcp_linkedin.log`

Common Error: `[ERROR] - Broken Pipe`. This usually means the Python process crashed due to a missing dependency in the server's local `requirements.txt`.
