# 📋 HamzAI Operations Runbook (Gold Tier)

## ☀️ Daily Routine
- **08:00 PKT**: Review the `PROMPT_daily_briefing.md` in `Needs_Action`.
- **Throughout Day**: Check `Pending_Approval/Accounting/` for invoice/payment requests.
- **Evening**: Review the `Unified_Dashboard.md` for health and project status.

## 📅 Weekly Routine
- **Sunday 23:00 PKT**: Autonomous Weekly CEO Briefing is generated.
- **Monday morning**: Review the generated report in `AI_Employee_Vault/Briefings/`.

## 🚨 Emergency Procedures
### Triggering Panic Stop
To stop all AI activity immediately:
1. Run `python Utils/panic.py --panic "Manual intervention requested"`
2. OR manually create `AI_Employee_Vault/Config/EMERGENCY_STOP`.

### Clearing Circuit Breakers
If a watcher (like WhatsApp) is paused due to errors:
1. Fix the underlying issue (e.g., reconnect WhatsApp Web).
2. Wait 15 minutes for the breaker to reset automatically.

### Verifying Log Integrity
Run `python Utils/audit_logger.py --verify` to ensure no one has tampered with the action logs.
