# 🧪 HamzAI: Advanced System Verification & Testing Guide

This guide provides a clinical protocol for verifying the **Gold Tier** functionality of HamzAI. We move beyond simple "happy path" testing into **Resilience, Concurrency, and Data Integrity** verification.

---

## 🛠️ Phase 1: The Integration Stress Test

**Goal**: Verify the AI can handle simultaneous incoming events across multiple domains.

### Scenario: The Monday Morning Rush
1. **Prepare Ingestion**:
   - Rename 3 old emails to "Unread" in Gmail.
   - Send yourself a WhatsApp message with the word "Invoice".
   - Create a manual file: `Needs_Action/General/TEST_FILE_DROP.md`.
2. **Trigger Orchestration**:
   - Run `python orchestrator.py --once`.
3. **Verify Expected Output**:
   - [ ] **Needs_Action**: 5 new files categorized correctly (Gmail, WhatsApp, Drop).
   - [ ] **Pending_Approval**: 5 matching drafts created within 3 minutes.
   - [ ] **Logs**: No "Thread Collision" warnings in `hamz_orchestrator.log`.

---

## 💰 Phase 2: Odoo Financial Accuracy

**Goal**: Verify that Odoo data matches reality in the Vault.

### Scenario: Financial Briefing Reconciliation
1. **Create Data**: 
   - Manually create a Draft Invoice in Odoo for $1,250.
2. **Trigger Sync**:
   - Run `python hamzai.py run odoo`.
3. **Verify Context**:
   - Check `AI_Employee_Vault/Briefings/LATEST_SUMMARY.md`.
   - **Verification Point**: The AI MUST mention the $1,250 invoice specifically as "Pending Collection."

---

## 🌐 Phase 3: Browser Session Persistence (Bypassing 2FA)

**Goal**: Verify that the "storage state" logic is functioning across restarts.

### Scenario: The Reboot Persistence Test
1. **Login**: Authenticate Facebook via `python hamzai.py login facebook`.
2. **Hard Restart**: 
   - Close the terminal.
   - Kill all `chrome.exe` processes in Task Manager.
3. **Resumption**:
   - Run `python orchestrator.py --once`.
4. **Verification Point**: Check `Logs/watcher_facebook.log`. 
   - **Green Flag**: `[INFO] - Session restored from cache. Navigating to Feed.`
   - **Red Flag**: `[CRITICAL] - Login page detected. Interaction required.`

---

## 🛡️ Phase 4: Safety & HITL (Human-in-the-Loop)

**Goal**: Ensure zero unauthorized execution.

### Scenario: The Unauthorized Execution Test
1. **Draft Creation**: Let the AI create a file in `Pending_Approval/X/`.
2. **System Run**: Run `python orchestrator.py --once`. 
   - **Verification**: The file MUST remain in `Pending_Approval`. Log MUST NOT show "Action Sent."
3. **Approval Trigger**: Move the file to `Approved/X/`.
4. **Final Run**: Run `python orchestrator.py --once` again.
   - **Verification**: The file MUST move to `Done/X/`. Log MUST show `[X_WATCHER] - Native Execution Success`.

---

## 🚨 Phase 5: Error Recovery Benchmarking

### 1. The "Network Snip" Test
- Start the daemon.
- Disable Wi-Fi/Ethernet for 30 seconds.
- **Verification**: Watcher threads should enter "Wait/Retry" mode and resume scanning within 30 seconds of network restoration.

### 2. The "Corrupt State" Recovery
- Manually delete a `state_*.json` file while the orchestrator is off.
- Restart.
- **Verification**: The system must re-scan and recover gracefully without creating duplicate `Needs_Action` files for items already in the `Done/` archive.

---

## 📋 Pre-Flight Checklist (The "Live" Switch)

Before changing `DRY_RUN=true` to `DRY_RUN=false` in your `.env`:
- [ ] **Pulse Check**: All watchdogs are "Green" in the dashboard.
- [ ] **HITL Verification**: Successfully passed Scenario 4 (Approval Move).
- [ ] **Context Check**: AI correctly identified a past client in the Odoo Sync test.
- [ ] **Logs Cleanliness**: No `Exception` or `Traceback` lines in the last 100 lines of `hamz_orchestrator.log`.
