# 🔌 MCP Servers Guide

## What Are MCP Servers?

MCP (Model Context Protocol) servers are your AI employee's **hands**. While watchers observe and reason, MCP servers actually *do things*: posting on LinkedIn, sending emails, creating Odoo invoices, or replying on X.

Each MCP server is a Python process that listens on standard I/O for JSON tool calls from the Claude Code agent and returns structured JSON responses.

---

## Active MCP Servers

| Server | Directory | Capabilities |
|---|---|---|
| **LinkedIn MCP** | `mcp-servers/linkedin-mcp/` | Draft post, schedule post, reply, analytics |
| **Facebook MCP** | `mcp-servers/facebook-mcp/` | Draft post, schedule post, engagement summary |
| **X MCP** | `mcp-servers/x-mcp/` | Draft tweet, schedule tweet, engagement summary |
| **Email MCP** | `mcp-servers/email-mcp/` | Send email, draft email, search inbox |
| **Odoo MCP** | `mcp-servers/odoo-mcp/` | Create invoice, record payment, create expense, financial report |

---

## Tool-by-Tool Reference

### LinkedIn MCP
| Tool | What It Does | Approval Required? |
|---|---|---|
| `draft_linkedin_post` | Creates a post draft in `/Pending_Approval/LinkedIn/` | Creates approval file |
| `schedule_linkedin_post` | Publishes approved post via Playwright | ✅ Yes (Human moves file to `/Approved/`) |

### Facebook MCP
| Tool | What It Does | Approval Required? |
|---|---|---|
| `draft_facebook_post` | Creates a post draft in `/Pending_Approval/Facebook/` | Creates approval file |
| `schedule_facebook_post` | Publishes approved post via Playwright (Chromium) | ✅ Yes |
| `generate_facebook_summary` | Summarizes recent Facebook engagement | ❌ No |

### X MCP
| Tool | What It Does | Approval Required? |
|---|---|---|
| `draft_x_post` | Creates a tweet draft in `/Pending_Approval/X/` | Creates approval file |
| `schedule_x_post` | Posts approved tweet via Playwright (Chromium) | ✅ Yes |
| `generate_x_summary` | Summarizes recent X engagement | ❌ No |

### Email MCP
| Tool | What It Does | Approval Required? |
|---|---|---|
| `send_email` | Sends email via Gmail API | ✅ Yes (new contacts) |
| `draft_email` | Creates draft in Gmail | ❌ No |

### Odoo MCP
| Tool | What It Does | Approval Required? |
|---|---|---|
| `create_invoice` | Creates a draft invoice in Odoo | Creates approval file |
| `record_payment` | Records payment against invoice | ✅ Yes (high risk) |
| `create_expense` | Submits business expense | ✅ Yes |
| `get_financial_report` | Fetches revenue/expenses summary | ❌ No |

---

## Running an MCP Server Directly (for Testing)

Each MCP server can be tested independently:

```bash
# Start the X MCP and send it a raw tool call
cd mcp-servers/x-mcp
python server.py
```

Then type this JSON in stdin (press Enter):
```json
{"method": "get_capabilities"}
```

You should receive a JSON response listing all available tools.

---

## How the HITL (Human-in-the-Loop) Pattern Works

1. **Agent drafts:** The AI uses an MCP tool (e.g., `draft_x_post`) to create a file in `/Pending_Approval/`.
2. **Human approves:** You review the draft and move it to `/Approved/`.
3. **Watcher executes:** The platform Watcher (which is always running) sees the file in `/Approved/`, grabs its contents, and executes the action natively (using its existing Playwright browser or API session).
4. **Cleanup:** The Watcher moves the file to `/Done/` automatically.

> **Note:** Executing via the Watcher is much faster and more reliable than calling an MCP tool manually, as the Watcher already has the necessary browser sessions open and authenticated.

See `DOCS/APPROVAL_WORKFLOW.md` for the full approval process.

---

## Safety Manifests

Each MCP server has a `SAFETY_MANIFEST.json` file that documents:
- Risk level of each tool (low / medium / high)
- Whether approval is required
- Rate limits (posts per day, etc.)

```bash
# View the X MCP safety manifest
cat mcp-servers/x-mcp/SAFETY_MANIFEST.json
```
