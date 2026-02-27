# 🤖 HamzAI - Gold Tier: Production Digital FTE

HamzAI Gold is a fully autonomous persistent execution system that unifies Business and Personal operations with production-grade safety.

## 🌟 Key Capabilities
- **Autonomous Reasoning (Ralph Wiggum)**: Iterative task execution with state preservation and cost-capped reasoning.
- **Cross-Domain Intelligence**: Automatically detects impact of personal tasks on business hours and finances.
- **WhatsApp Sentinel**: Intelligent replies with Odoo integration and contact classification.
- **CEO Strategic Briefing**: Weekly business intelligence reports with automated trend analysis.
- **Odoo Accounting**: Autonomous invoicing, expense processing, and financial reporting.

## 🛡️ Safety & Reliability
- **HITL Gatekeeper**: Mandatory human approval for transactions >$100.
- **Safety Manager**: Advanced circuit breakers (5 failures = 15-min pause) and exponential backoff.
- **Immutable Audit**: Append-only logs with SHA-256 integrity checksums.
- **Panic Button**: Emergency full-stop via `Config/EMERGENCY_STOP`.

## 🏗️ System Architecture
```text
┌─────────────────────────────────────────────────────────────────┐
│                    PERSONAL AI EMPLOYEE                         │
│                      SYSTEM ARCHITECTURE                        │
└─────────────────────────────────────────────────────────────────┘
 [Sentinels: Email, WhatsApp, Social, Odoo]
          │
          ▼
 [Obsidian Vault: Local Memory & Dashboard]
          │
          ▼
 [Claude Code: Ralph Wiggum Autonomous Loop]
          │
      ┌───┴───┐
      ▼       ▼
 [HITL Gate] [MCP Action Layer]
```
For the full detailed diagram, see [ARCHITECTURE.md](file:///d:/AI%20Native%20Projects/Personal%20AI%20Employee%20%28Digital%20FTE%29/ARCHITECTURE.md).

## 📂 Vault Structure
- `/Inbox`: Manual drops and incoming receipts.
- `/Needs_Action`: Triaged tasks for Ralph to process.
- `/In_Progress/Ralph`: Current task state and reasoning traces.
- `/Done`: Completed task summaries and archived actions.
- `/Logs/Audit`: Immutable action records.

---
*HamzAI: Your Digital FTE.*
