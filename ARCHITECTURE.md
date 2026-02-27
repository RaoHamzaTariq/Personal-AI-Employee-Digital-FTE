# 🏗️ HamzAI Architecture Guide

This document details the internal workings of the HamzAI Gold Tier Digital FTE.

## 📐 System Overview (ASCII Architecture)

```text
┌─────────────────────────────────────────────────────────────────┐
│                    PERSONAL AI EMPLOYEE                         │
│                      SYSTEM ARCHITECTURE                        │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   EXTERNAL DATA SOURCES                                     │
├──────────┬──────────┬──────────┬──────────┬──────────┬────────────┬───────────┬──────────────┤
│  Gmail   │ WhatsApp │ LinkedIn │  Files   │  FB/IG/X │   Slack    │ Calendar  │    Banking   │
└────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┴─────┬──────┴─────┬─────┴──────┬───────┘
     │          │          │          │          │           │            │            │
     ▼          ▼          ▼          ▼          ▼           ▼            ▼            ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                                PERCEPTION LAYER (8x Sentinels)                              │
└──────────────────────────────────────────────┬──────────────────────────────────────────────┘
          │                │                │                      
          ▼                ▼                ▼                      
┌─────────────────────────────────────────────────────────────────┐
│                    OBSIDIAN VAULT (Local Memory)                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ /Needs_Action/  │ /Plans/  │ /Done/  │ /Logs/            │  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │ Dashboard.md    │ Company_Handbook.md │ Business_Goals.md│  │
│  ├──────────────────────────────────────────────────────────┤  │
│  │ /Pending_Approval/  │  /Approved/  │  /Rejected/         │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬────────────────────────────────┘
                                 │                                 
                                 ▼                                 
┌─────────────────────────────────────────────────────────────────┐
│                    REASONING LAYER (Claude Code)                │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │           Ralph Wiggum Autonomous Loop                    │ │
│  │   Read → Think → Plan → Write → Request Approval          │ │
│  └───────────────────────────────────────────────────────────┘ │
└────────────────────────────────┬────────────────────────────────┘
                                 │                                 
              ┌──────────────────┴───────────────────┐             
              ▼                                      ▼             
┌────────────────────────────┐    ┌────────────────────────────────┐
│    HUMAN-IN-THE-LOOP       │    │         ACTION LAYER           │
│  ┌──────────────────────┐  │    │  ┌─────────────────────────┐   │
│  │ Review Approval Files│──┼───▶│  │    MCP SERVERS          │   │
│  │ Move to /Approved    │  │    │  │  ┌──────┐ ┌──────────┐  │   │
│  └──────────────────────┘  │    │  │  │Odoo  │ │ Social   │  │   │
│                            │    │  │  │ MCP  │ │   MCP    │  │   │
│                            │    │  │  └──┬───┘ └────┬─────┘  │   │
└────────────────────────────┘    │  └─────┼──────────┼────────┘   │
                                  └────────┼──────────┼────────────┘
                                           │          │             
                                           ▼          ▼             
                                  ┌────────────────────────────────┐
                                  │     EXTERNAL ACTIONS           │
                                  │  Send Invoice │ Post Social      │
                                  │  Record Pay   │ Summary Report   │
                                  └────────────────────────────────┘
```

## 🌐 Domain Breakdown
- **Personal Domain**: Handled by Gmail and General Inbox. Focused on scheduling and casual communications.
- **Business Domain**: Handled by Odoo, WhatsApp (Business), and Social Watchers. Focused on revenue, invoices, and brand engagement.
- **Shared Domain**: Managed by the `IntelligenceEngine` to detect cross-domain impacts (e.g., personal spending affecting business reinvestment).

## 🛡️ Stability & Safety
- **Watchdog.py**: Supervises the `orchestrator.py` process, ensuring 99.9% uptime.
- **Circuit Breakers**: Individual component isolation on recurring failures.
- **Audit Checksums**: SHA-256 validation of all action logs.
