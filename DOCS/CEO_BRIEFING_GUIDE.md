# 📊 Strategic CEO Briefing: Technical & Logic Guide

The **CEO Briefing** is the flagship "Proactive Intelligence" feature of the Gold Tier HamzAI system. It transforms raw data from the Vault and Odoo into a synthesized strategic report. This guide details the exact data sourcing models, AI reasoning algorithms, and scheduling logic used to generate your reports.

---

## 🏗️ The Data Sourcing Architecture

To generate a briefing, the AI (Ralph Loop) performs a multi-phase, cross-domain data crawl. This ensures the report is grounded in real business numbers and active communications.

```mermaid
graph TD
    subgraph Data Sources
        BG[Business_Goals.md]
        OD[Odoo 17 Financials]
        VN[Vault: Needs_Action/]
        VD[Vault: Done/]
        VS[Vault: Config/state_*.json]
    end

    subgraph Aggregation Layer
        BM[Briefing Manager]
        MJ[Markdown Jinja2 Templates]
    end

    subgraph Intelligence Layer
        RL[Ralph Wiggum AI Loop]
        CE[Context Engine]
    end

    BG & OD & VN & VD & VS ==> BM
    BM --> MJ
    MJ --> RL
    CE <--> RL
    RL ==>|Writes Output| PDF[Daily/Weekly_Briefing.md]
```

---

## 🧠 The AI Reasoning Chain (Algorithmic Logic)

The briefing is not a simple summary; it is **Business Intelligence**. The AI follows a specific 5-step cognitive process:

### 1. Goal Alignment (The "North Star")
The AI loads `Business_Goals.md` into its temporary working memory. It extracts:
- **Financial Targets**: (e.g., "$10k Revenue")
- **Active Projects**: (e.g., "Metaverse Launch")
- **KPIs**: (e.g., "50% Lead Response Rate")

### 2. Financial Deep-Dive (Odoo Integration)
The AI calls the Odoo MCP tool `get_financial_report` specifically for the `profit_loss` model.
- **Micro-Analysis**: It identifies the top 3 revenue-generating partners (`res.partner`) and flags any expense categories that have spiked by more than 20% compared to the previous week.

### 3. Operational Audit (Vault Analytics)
The AI performs a recursive folder-count across the `AI_Employee_Vault/`:
- **Throughput**: Checks `Done/` to see how many tasks were completed this week.
- **Bottlenecks**: Identifies files in `Needs_Action/` that have been stationary for >48 hours.
- **Response Latency**: Calculates the delta between `generated_at` (in `Needs_Action`) and `completed_at` (in `Done`).

### 4. Semantic Linking (Context Engine)
This is the "Secret Sauce." The AI uses the **Context Engine** to find relationships. 
*Example: It might realize that a WhatsApp message from a client in `Needs_Action` is actually related to a "High Priority" project defined in your `Business_Goals.md`.*

### 5. Strategic Synthesis
Finally, the AI combines these datasets into a narrative report using the template at `Templates/weekly_briefing_template.md`.

---

## 📝 The Briefing Template Structure

Every briefing is structured for high-speed executive reading.

### I. The Pulse (Executive Summary)
- **Top-Line Health**: (e.g., "Overall Business Health: GREEN. Revenue is up 5%.")
- **CEO Action Required**: A bulleted list of the top 3 most urgent decisions you need to make today.

### II. Financial Intelligence (Odoo Data)
| Metric | Current Week | vs. Last Week |
| :--- | :--- | :--- |
| **Total Invoiced** | $X,XXX | 📈 +12% |
| **Total Collected**| $Y,YYY | 📉 -3% |
| **Pending Debt** | $Z,ZZZ | -- |

### III. Operational Efficiency
- **Comms Performance**: (e.g., "92% of emails were drafted within 4 hours.")
- **Top Contacts**: The most active clients/users across all platforms this week.

### IV. Proactive Suggestions
Strategic advice based on the AI's reasoning. 
*Example: "Since you are approaching your $10k target, I recommend approving the 2 pending LinkedIn posts to maintain the current engagement momentum."*

---

## 🛠️ Expert Configuration & Customization

### 1. Modifying the Briefing Prompt
The instructions used to generate the report are stored in `Core/briefing_manager.py`. You can modify the `generate_prompt()` method to add specific instructions (e.g., "Always emphasize social media reach over accounting").

### 2. Custom Data Connectors
You can extend the briefing to read from local `.csv` files or other Vault folders by adding them to the JSON-mapping in `Config/briefing_config.json`.

---

## 📅 Scheduling & Manual Triggers

### 1. The Sunday Night Cycle (Daemon Mode)
If running `python orchestrator.py --daemon`, the system checks its internal clock every 15 minutes. 
- **Trigger**: Sundays @ 23:00 (11:00 PM).
- **Execution**: A background thread spawns the Briefing Manager.

### 2. The Manual "CEO Command"
If you need an update **NOW**, use the CLI:
```powershell
python hamzai.py run briefing
```

---

## 🆘 Troubleshooting the Briefing

| Symptom | Probable Cause | Technical Fix |
| :--- | :--- | :--- |
| **"No Financial Data"** | Odoo MCP returned 401. | Verify `ODOO_PASSWORD` in `.env` and restart Docker. |
| **"Generic Advice"** | Empty `Business_Goals.md`. | Add specific names, dates, and targets to your goals file. |
| **Briefing too long** | Template recursion. | Edit `Templates/weekly_briefing_template.md` to remove redundant sections. |
| **Duplicate Reports** | Thread collision. | Check `Logs/hamz_orchestrator.log` for its "Briefing Checkpoint" markers. |
