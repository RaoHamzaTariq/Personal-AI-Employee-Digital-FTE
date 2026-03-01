# 🐳 Odoo 17 Technical Setup & Integration Manual

Odoo 17 Community Edition acts as the **Relational Intelligence Layer** for HamzAI. It stores every client interaction, product price, and financial transaction, providing the AI with the context it needs to make smart business decisions.

---

## 🏗️ Technical Architecture: The Data Bridge

HamzAI does not use the Odoo Web UI for operations; it communicates over the **XML-RPC 2.0 Web Service**.

```mermaid
sequenceDiagram
    participant RL as Ralph Wiggum AI
    participant MCP as Odoo MCP Server
    participant O as Odoo Instance (Docker)
    participant DB as Postgres (Docker)

    RL->>MCP: call_tool(get_financial_data, {model: 'account.move'})
    MCP->>O: XML-RPC common.authenticate(...)
    O-->>MCP: Returns Internal UID
    MCP->>O: execute_kw(db, uid, pass, 'account.move', 'search_read', [...])
    O->>DB: SQL SELECT * FROM account_move WHERE ...
    DB-->>O: Record Set
    O-->>MCP: JSON-Serialized Data
    MCP-->>RL: Structured Context Markdown
```

---

## 🛠️ Phase 1: Docker Stack Configuration

### 1. File: `docker-compose.yml` Detail
The stack consists of two containers. Ensure your volume mapping is set for persistent storage on Windows paths.

```yaml
services:
  hamzai_postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: hamzai_odoo
      POSTGRES_USER: odoo
      POSTGRES_PASSWORD: your_db_password
    volumes:
      - ./odoo-data/db:/var/lib/postgresql/data

  hamzai_odoo:
    image: odoo:17
    depends_on:
      - hamzai_postgres
    ports:
      - "8069:8069"
    environment:
      HOST: hamzai_postgres
      USER: odoo
      PASSWORD: your_db_password
    volumes:
      - ./odoo-data/addons:/mnt/extra-addons
      - ./odoo-data/web:/var/lib/odoo
```

---

## ⚙️ Phase 2: AI-Model Mapping (Advanced)

To enable the AI to understand your Odoo setup, it maps specific "Models" to "Business Concepts".

| Business Concept | Odoo Model Name | AI Logic |
|---|---|---|
| **Customers** | `res.partner` | Checked when a new Email/WhatsApp arrives. |
| **Invoices** | `account.move` | Used for tracking revenue and payment status. |
| **Quotes** | `sale.order` | Drafted when a client asks for a price list. |
| **Inventory** | `stock.quant` | Consulted before promising product availability. |

---

## 🔐 Phase 3: Authentication & Security

HamzAI uses the **Direct Admin Credential Path**. While Odoo supports API Keys, simple username/password authentication over Localhost is preferred for internal Docker networks.

### Required `.env` Variables:
- `ODOO_URL`: `http://localhost:8069`
- `ODOO_DB`: `hamzai_odoo`
- `ODOO_USERNAME`: `admin@hamzai.com`
- `ODOO_PASSWORD`: [Your Admin Password]

---

## 🔍 Phase 4: Verification & Troubleshooting

### 1. The Pulse Test
Verify the AI can "Handshake" with Odoo:
```powershell
python hamzai.py run odoo
```
**Success Log Output**:
`[INFO] - Odoo Connection Established. UID: 2. Version: 17.0-Community.`

### 2. Expert Troubleshooting Matrix

| Error Code | Potential Cause | Fix |
|---|---|---|
| `Fault 1: Access Denied` | Wrong Username/DB Name | Double check `.env` against Step 3 of the database creator. |
| `WinError 10061` | Docker is offline | Run `docker-compose ps`. Ensure both containers show 'Up'. |
| `AttributeError: account.move` | Module not installed | Go to Apps → Search "Invoicing" → Click Install. |
| `DB_NAME not found` | Postgres container sync | Restart the stack: `docker-compose restart`. |

---

## 📈 Expansion: Custom Odoo Addons
If you have custom Odoo modules, you can expose them to the AI by adding the model name to the `ALLOW_LIST` in `mcp-servers/odoo-mcp/config.json`. This allows the FTE to manage custom business logic specific to your industry. 
