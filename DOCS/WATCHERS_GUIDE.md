# 👁️ Watchers (Sentinels): Technical Architecture & Implementation

Watchers (also known as Sentinels) are the primary sensory and execution engines of HamzAI. They run as independent, stateful threads that bridge the gap between external platforms and the Vault.

---

## 🔄 The Sentinel Lifecycle: Advanced Mechanics

Every watcher follows a standardized 5-phase execution loop. This ensures that the system is resilient to network failures and prevents duplicate processing of communications.

```mermaid
graph TD
    A[Start Cycle] --> B{Health Check}
    B -- OK --> C[Perception: Fetch New Items]
    B -- FAIL --> Z[Log Critical & Enter Backoff]
    C --> D[Deduplication: Check Hash against state_*.json]
    D -- NEW --> E[Ingestion: Create MD File in Needs_Action/]
    D -- OLD --> F[Execution: Scan approved/ subfolder]
    E --> F
    F -- FOUND --> G[Native Action: Post/Send via Playwright]
    G --> H[Verification: Confirm Success UI & Move to Done/]
    F -- EMPTY --> I[Graceful Sleep: 30s - 300s]
    H --> I
    I --> A
```

---

## 🛡️ Technical Implementation Details

### 1. The Base Class (`Watchers/base_watcher.py`)
All watchers inherit from `BaseWatcher`. This provides the thread management and logging infrastructure.
- **`self.state`**: A persistent JSON dictionary.
- **`self.browser`**: A shared or scoped Playwright browser context.
- **`self.is_running`**: A safety flag used by the Orchestrator to stop threads cleanly.

### 2. Implementation: GmailWatcher
- **Method**: Uses the `service.users().messages().list()` API.
- **Deduplication**: Uses the Google-provided `message_id`.
- **Targeting**: Filters for `labelIds=['UNREAD', 'IMPORTANT']`.

### 3. Implementation: WhatsAppWatcher
- **Method**: DOM Scraping via Playwright (`page.locator('.unread-badge')`).
- **Identity**: Matches phone numbers against Odoo's `res.partner` records to identify known clients.
- **Key Logic**: Only ingests messages containing keywords defined in `Config.URGENT_KEYWORDS`.

### 4. Implementation: Social Meta-Watchers (LinkedIn/Facebook/X)
- **Shared Profile**: These watchers use the same "Scoped Browser Session" stored in `AI_Employee_Vault/Config/social_session/`.
- **Execution Mechanism**:
  1. Opens the platform URL.
  2. Injects the draft content into the DOM element (e.g., `#tweet-textarea` or `.share-box`).
  3. Clicks the "Post" button.
  4. Waits for the "Successful" toast message before archiving the file.

---

## 📈 Rate Limiting & Stealth Strategy

To protect your accounts from being flagged or banned, HamzAI implements human-replica behavior:

| Platform | Poll Freq | Stealth Multiplier | Logic |
|---|---|---|---|
| **LinkedIn** | 5 min | 1.2x | High-risk of anti-automation detections. |
| **X** | 60 sec | 1.0x | Fast-moving; requires frequent updates. |
| **WhatsApp** | 30 sec | 1.1x | Real-time messaging priority. |
| **Gmail** | 2 min | 1.0x | API-based; low risk of bans compared to browser. |

---

## 🛠️ Advanced: State & Cache Management

### 📥 1. ID Deduplication (`state_[name].json`)
Each watcher maintains a file in `Config/` containing an array of `processed_ids`.
- **Logic**: Before creating a `Needs_Action` file, the watcher checks this list.
- **Persistence**: This list survives reboots. To force a re-scan of the last 24 hours, clear this array manually.

### 🌐 2. Browser Session Storage (`storage_state.json`)
This file is a dump of:
- **Cookies**: Including authentication tokens.
- **Local Storage**: Including UI preferences.
- **Logic**: When the watcher starts, it injects this state into the Playwright `BrowserContext`, bypassing the login page entirely.

---

## 🚨 Expert Debugging: Common Log Signatures

| Log Message | Technical Meaning | Action |
|---|---|---|
| `[WARNING] - Element not visible` | Platform changed UI layout. | Update CSS selector in the watcher class. |
| `[CRITICAL] - Session Expired` | Auth token invalidated by server. | Run `python hamzai.py login [app]`. |
| `[INFO] - Approved file detected` | Execution phase triggered. | Verify `Done/` folder for archival. |
| `[ERROR] - Rate Limited (429)` | Too many requests in time window. | Increase `CHECK_INTERVAL` in `.env`. |

---

## 🧪 Technical Verification (Manual)
To verify a watcher's perception logic without running the full engine:
```powershell
# Example for Gmail
python hamzai.py run gmail --verbose
```
This will print the raw API response and the calculated hash for the first 5 messages found.
