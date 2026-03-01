# ⚙️ Advanced Setup & Configuration Guide

This guide provides an exhaustive, technical breakdown of the configuration required to run the **HamzAI Gold Tier Digital FTE**. It covers every environment variable, secure credential path, and platform-specific authentication protocol.

---

## 📄 The Environment Blueprint (.env)

The `.env` file is the master control panel for the system. Below is a detailed technical reference for every required and optional key.

### 1. Global System Toggles
- `HAMZ_TIER`: Set to `gold` to enable Odoo accounting, strategic briefings, and the full multi-threaded sensor array.
- `DRY_RUN`: If `true`, the system will perform 100% of the reasoning but **skip** the final `click()` or `send()` action in the browser/API. Use this for testing.
- `DEV_MODE`: If `true`, allows for "Direct Ingestion" (bypassing deduplication) for faster debugging.
- `LOG_LEVEL`: `DEBUG`, `INFO`, `WARNING`, or `ERROR`. `INFO` is recommended for standard operations.

### 2. Odoo 17 (Accounting Layer)
- `ODOO_URL`: The full URL to your Docker instance (typically `http://localhost:8069`).
- `ODOO_DB`: The name of the database created in the Odoo manager (e.g., `hamzai_odoo`).
- `ODOO_USERNAME`: Your Odoo admin email.
- `ODOO_PASSWORD`: The plaintext password for the admin account (transmitted securely over localhost XML-RPC).

### 3. Messaging & Social Credentials
*Note: These are used primarily for the initial login flow. After the first run, the session is stored in the Vault.*
- `GMAIL_CREDENTIALS_PATH`: Absolute path to `gmail_credentials.json`.
- `GMAIL_TOKEN_PATH`: Absolute path to the auto-generated `gmail_token.pickle`.
- `FACEBOOK_USERNAME` / `FACEBOOK_PASSWORD`
- `X_USERNAME` / `X_PASSWORD`
- `LINKEDIN_USERNAME` / `LINKEDIN_PASSWORD`

---

## 🗄️ Vault Structure & Permission Mapping

The `AI_Employee_Vault/` must have **Read/Write** permissions for the user running the orchestrator.

### Primary Directory Purpose
| Path | Logic Level | Technical Role |
| :--- | :--- | :--- |
| `Needs_Action/` | Sensory | Entry point for all Watcher triggers. |
| `Needs_Action/Plans/` | Logical | Stores high-level AI task instructions (Jinja2 Templates). |
| `Pending_Approval/` | Governance | Staging area for AI drafts waiting for human Review. |
| `Approved/` | **Execution** | The Watcher polling root for native execution triggers. |
| `Done/` | Archival | Permanent record of all successful transactions. |
| `Config/` | State | Binary cookie dumps and ID checksum databases. |
| `Logs/` | Diagnostic | Rotating log files for overall system health. |

---

## 🗝️ Secure Platform Authentication (Scoped Sessions)

HamzAI uses **Scoped Session Persistence**. Unlike standard cookie management, this captures the entire "Storage State" of a browser.

### 1. Initial Login Flow (`hamzai.py`)
To establish a secure link, run:
```powershell
python hamzai.py login [platform]
```
**Options**: `whatsapp`, `facebook`, `linkedin`, `x`.

### 2. The Capture Mechanism
1. A **New Browser Context** is created with `headless=False`.
2. The user performs the manual login and 2FA.
3. Once logged in, the `SessionManager` executes `context.storage_state(path=...)`.
4. The cookies, local storage, and session tokens are dumped into `AI_Employee_Vault/Config/[platform]_session/storage_state.json`.

### 3. Security Note
These session files are unencrypted on your local drive. **NEVER** commit the `AI_Employee_Vault/Config/` folder to GitHub or share these JSON files, as they allow full account access without a password.

---

## 🐳 Docker Stack Deployment (Odoo)

The Odoo accounting engine requires a stable Docker environment.

### 1. Verification
```powershell
# Ensure the stack is healthy
docker-compose ps
```

### 2. Manual Data Sync
If you need to force a synchronization of your Odoo data into the AI's context:
```powershell
python hamzai.py run odoo --force-sync
```

---

## 🛡️ The Emergency Kill-Switch

The `EMERGENCY_STOP` protocol is a hardware-level safety. It is monitored by a dedicated `SignalWatcher` thread.

- **Trigger**: `echo "" > AI_Employee_Vault/Config/EMERGENCY_STOP`
- **Effect**: Immediately sends a `shutdown` signal to all 6 platform sentinels.
- **Grace Period**: Threads have 10 seconds to close browser pages before being forcibly terminated by the main process.

---

## 📊 Next Steps
Now that your environment is configured, proceed to:
- **[TESTING_GUIDE.md](TESTING_GUIDE.md)** to verify your credentials.
- **[HAMZAI_MANUAL.md](HAMZAI_MANUAL.md)** to configure your AI's persona.
