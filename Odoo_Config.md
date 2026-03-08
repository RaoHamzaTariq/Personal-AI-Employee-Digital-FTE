# Odoo Integration Setup Guide

Complete setup instructions for Odoo MCP server with Gold/Platinum tier functionality.

## Prerequisites

### 1. Odoo Installation

**Option A: Docker (Recommended for Local)**
```bash
# Create Odoo container
docker run -d \
  --name odoo \
  -p 8069:8069 \
  -p 8072:8072 \
  -e HOST=postgres \
  -e PORT=5432 \
  -e USER=odoo \
  -e PASSWORD=odoo \
  -v odoo-data:/var/lib/odoo \
  odoo:17

# Create postgres container first
docker run -d \
  --name postgres \
  -e POSTGRES_DB=odoo \
  -e POSTGRES_USER=odoo \
  -e POSTGRES_PASSWORD=odoo \
  postgres:16
```

**Option B: Standalone**
- Download from: https://www.odoo.com/page/download
- Install Odoo 17 Community Edition
- Default URL: http://localhost:8069

### 2. Create Odoo Database

1. Open http://localhost:8069
2. Click "Create Database"
3. Fill in:
   - Database Name: `hamzai_odoo`
   - Email: your email
   - Password: admin password
   - Language: English
   - Country: your country

### 3. Generate API Key

1. Log into Odoo
2. Go to Settings → User Profile
3. Scroll to "Account Security"
4. Click "New API Key"
5. Name: "HamzAI MCP"
6. Copy the key (you'll need it for ODOO_PASSWORD or API Key auth)

### 4. Install Required Apps

In Odoo:
- Sales (for quotes/orders)
- Invoicing (for invoices)
- Accounting (for financial reports)

---

## Environment Configuration

### Copy .env file

```bash
cd mcp_servers/odoo-mcp
cp .env.example .env
```

### Edit .env

```bash
# Odoo Connection
ODOO_URL=http://localhost:8069
ODOO_DB=hamzai_odoo
ODOO_USERNAME=admin
ODOO_PASSWORD=your_odoo_password

# Vault Path
VAULT_PATH=AI_Employee_Vault

# Dry Run (set to false for production)
DRY_RUN=true
```

---

## Running the MCP Server

### Option 1: Direct Python

```bash
# Install dependencies
pip install python-dotenv requests mcp

# Run server
python mcp_servers/odoo-mcp/server.py
```

### Option 2: With UV

```bash
# Run with UV
uv run python mcp_servers/odoo-mcp/server.py
```

### Option 3: Claude Code MCP

Add to your Claude Code settings:

**Option A: claude mcp add command**
```bash
claude mcp add odoo python "D:/AI Native Projects/Personal-AI-Employee-Digital-FTE/mcp_servers/odoo-mcp/server.py"
```

**Option B: claude.json config**

Edit `~/.claude.json`:
```json
{
  "mcpServers": {
    "odoo": {
      "command": "python",
      "args": ["D:/AI Native Projects/Personal-AI-Employee-Digital-FTE/mcp_servers/odoo-mcp/server.py"]
    }
  }
}
```

---

## Available Tools

| Tool | Description |
|------|-------------|
| `odoo_search_read` | Search and read records from any model |
| `odoo_create_draft_invoice` | Create draft invoice (auto-creates approval file) |
| `odoo_post_record` | Post/confirm a record (requires approval) |
| `odoo_get_revenue_summary` | Get revenue for CEO Briefing |
| `odoo_find_overdue_invoices` | Find overdue invoices |
| `odoo_find_unused_subscriptions` | Find unused subscriptions |

---

## HITL Workflow

### Invoice Creation Flow

1. **AI detects invoice request** (from Needs_Action file)
2. **Creates draft in Odoo** (via `odoo_create_draft_invoice`)
3. **Creates approval file** in `/Pending_Approval/Odoo/`
4. **Human reviews** and moves to `/Approved/Odoo/`
5. **AI detects approval** and calls `odoo_post_record`
6. **Invoice posted** in Odoo
7. **File moved** to `/Done/Odoo/`

### Test Commands

```bash
# Test search
odoo_search_read model="res.partner" domain=[["name", "ilike", "test"]]

# Create draft invoice (creates approval file)
odoo_create_draft_invoice partner_id=1 invoice_lines=[{"name": "Consulting", "quantity": 5, "price_unit": 100}]

# Get revenue summary (for CEO Briefing)
odoo_get_revenue_summary month_start="2026-01-01" month_end="2026-01-31"

# Find overdue invoices
odoo_find_overdue_invoices days=30
```

---

## Vault Folder Structure

```
AI_Employee_Vault/
├── Pending_Approval/
│   └── Odoo/
│       └── ODOO_INVOICE_*.md   # Approval files
├── Approved/
│   └── Odoo/
│       └── ODOO_INVOICE_*.md   # Approved for posting
├── Done/
│   └── Odoo/
│       └── ODOO_INVOICE_*.md   # Completed
└── Briefings/
    └── Monday_CEO_Briefing.md  # Weekly report
```

---

## Troubleshooting

### "Authentication failed"
- Check ODOO_USERNAME and ODOO_PASSWORD in .env
- Verify user exists in Odoo

### "Connection refused"
- Ensure Odoo is running: http://localhost:8069
- Check ODOO_URL is correct

### "Model not found"
- Install the required Odoo app (Sales, Invoicing, Accounting)
- Check model name is correct (e.g., `account.move` not `account.invoice`)

### Dry run mode
- Set `DRY_RUN=false` in .env for production
- Always test with DRY_RUN=true first
