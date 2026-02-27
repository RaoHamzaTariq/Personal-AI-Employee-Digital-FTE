# 🛠️ HamzAI Troubleshooting Guide (Gold)

## 1. Ralph Loop Issues
- **Problem**: Ralph stops mid-task.
- **Fix**: Check `AI_Employee_Vault/Config/RALPH_STOP`. If it exists, delete it. Check `In_Progress/Ralph/` for the task checkpoint to see if cost limit was hit.

## 2. Odoo Connection Failures
- **Problem**: "Circuit Breaker Open" message in logs.
- **Fix**: Verify Odoo Docker container is running. Check `.env` for correct `ODOO_URL` and `ODOO_API_KEY`. The breaker resets every 15 minutes.

## 3. WhatsApp Auth Timeouts
- **Problem**: WhatsApp sentinel shows "Login Pending".
- **Fix**: HamzAI uses Playwright. Open the browser once manually to scan the QR code if the session has expired (`Config/whatsapp_session`).

## 4. Audit Log Integrity Error
- **Problem**: Dashboard shows "Integrity: COMPROMISED".
- **Fix**: This means a log file in `Logs/Audit/` was manually edited or corrupted. Use the `AuditLogger` verify tool to pinpoint the file. Recover from backup if necessary.
