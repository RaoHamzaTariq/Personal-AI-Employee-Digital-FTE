# 🐳 Odoo Setup Guide (Docker Compose)

## What is Odoo?
Odoo Community Edition is a free, open-source ERP used here as your business accounting system — storing invoices, recording payments, and tracking expenses. Your AI employee talks to it via the Odoo JSON-RPC API.

---

## Step 1: Prerequisites

- **Docker Desktop** installed: https://www.docker.com/products/docker-desktop/

Verify:
```powershell
docker --version
docker compose version
```

---

## Step 2: Start Odoo with Docker

From the project root, run:

```powershell
docker-compose up -d
```

Wait ~30 seconds, then open: **http://localhost:8069**

---

## Step 3: Create the Database

When the Odoo **Database Manager** page opens:

| Field | Value |
|---|---|
| Master Password | Any password you choose — save it! |
| Database Name | `hamzai_odoo` |
| Email | `admin@hamzai.com` |
| Password | Your admin password |
| Language | English |
| Demo Data | ❌ Leave unchecked |

Click **"Create Database"** — this takes 1–2 minutes.

---

## Step 4: Install the Invoicing Module

After the database is created and you are logged in:

1. Go to the **Apps** menu (top navigation)
2. Search: `Invoicing`
3. Click **Install**
4. Wait for installation to complete

---

## Step 5: Configure Your `.env` File

You authenticate with Odoo using your **admin email and password** (not an API key — API keys require MFA which is not needed here).

Edit your `.env` file:

```env
ODOO_URL=http://localhost:8069
ODOO_DB=hamzai_odoo
ODOO_USERNAME=admin@hamzai.com
ODOO_PASSWORD=your_admin_password_here
```

> **Note:** `ODOO_PASSWORD` replaces `ODOO_API_KEY`. The JSON-RPC API accepts username + password directly.

---

## Step 6: Test the Connection

```powershell
python -c "
import xmlrpc.client
url = 'http://localhost:8069'
db = 'hamzai_odoo'
username = 'admin@hamzai.com'
password = 'your_admin_password_here'

common = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/common')
uid = common.authenticate(db, username, password, {})
print(f'Connected! UID: {uid}')
"
```

If it prints `Connected! UID: 2` (or any number), Odoo is ready.

---

## Step 7: Verify the Odoo MCP Server

```powershell
cd mcp-servers/odoo-mcp
python server.py
```

Type this JSON and press Enter:
```json
{"method": "tool_call", "tool_name": "get_financial_report", "params": {"report_type": "profit_loss", "date_from": "2026-01-01", "date_to": "2026-02-28"}}
```

With `DRY_RUN=true` you'll see a simulation message. With `DRY_RUN=false` and real credentials, it returns actual Odoo data.

---

## Docker Management Commands

```powershell
# Start containers
docker-compose up -d

# Stop containers (keeps data)
docker-compose down

# Stop and WIPE all data (fresh start)
docker-compose down -v

# View Odoo logs
docker-compose logs -f odoo

# Check container status
docker-compose ps
```

---

## Troubleshooting

| Issue | Fix |
|---|---|
| Port 8069 already in use | Edit `docker-compose.yml`: change `"8069:8069"` to `"8070:8069"`, update `ODOO_URL` in `.env` |
| Database creation fails | Run `docker-compose ps` — confirm `hamzai_postgres` shows as **healthy** |
| Authentication fails in MCP | Double-check `ODOO_USERNAME` and `ODOO_PASSWORD` in `.env` match what you set in Step 3 |
| "Cannot connect" error | Confirm Docker containers are running: `docker-compose ps` |
