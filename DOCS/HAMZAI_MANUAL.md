# 📖 HamzAI: The Layman's Manual

Welcome to **HamzAI**! This guide explains how your new Digital Employee works without using technical jargon. Think of HamzAI not as a "script," but as a smart assistant that lives in your computer.

---

## 🏗️ How it Works (The Metaphor)

To understand HamzAI, think of it like a human office worker:

### 1. The Eyes (Sentinels)
HamzAI has "Sentinels" that constantly watch your digital front doors.
- **Gmail Sentinel**: Watches for important unread emails.
- **WhatsApp Sentinel**: Watches for urgent messages with keywords like "Invoice" or "Help".
- **LinkedIn Sentinel**: Watches for new messages and connection requests.

### 2. The Brain (The Core)
When a Sentinel sees something, it tells the Brain. The Brain:
- **Remembers**: It checks the "Context Engine" to see if you've talked to this person before on a different app.
- **Links**: It realizes that the WhatsApp message is actually about the project you discussed in Gmail yesterday.
- **Plans**: It drafts a "Plan" on how to help you respond.

### 3. The Memory (The Vault)
Everything HamzAI sees, remembers, and plans is stored in your **AI_Employee_Vault**. This is where your employee keeps its files.

*   **Needs_Action/**: Where your employee puts things that need your attention (like a new email).
*   **Pending_Approval/**: Where the employee puts **drafts** for you to read and approve.
*   **Approved/**: **This is the "Send" button.** Move a draft here to tell HamzAI to send it!
*   **Done/**: A history of everything your employee has finished.
*   **Briefings/**: Your Monday Morning reports on how the business is doing.
*   **Playbooks/**: Where **YOU** tell your employee how to behave (e.g., "Always be polite").

---

You don't need to write code to use HamzAI. The system is split into two parts:

### 1. The Engine (The "Brain")
The `orchestrator.py` file is the engine that stays running in the background. It does all the watching and thinking.

### 2. The Control Hub (The "Remote")
The `hamzai.py` file is your control hub. You use this to talk to your employee and check their health. 

---

## 🎮 Using the Control Hub

### Checking System Health
Open your "Terminal" (the black box where you type commands) and type:
```bash
python hamzai.py pulse
```
This is like a doctor's checkup. It tells you if all the "Eyes" are open and if the "Brain" is healthy.

### Forcing a Scan
If you're waiting for a specific message and want HamzAI to look right now:
```bash
python hamzai.py triage
```

### Changing the Personality
This is the best part. Go to the `AI_Employee_Vault/Playbooks/` folder. Open the files (like `LinkedIn_Tone.md`) and just type in plain English how you want to sound. HamzAI will read your changes and immediately start acting that way.

---

## 🛡️ Safety First
HamzAI will **never** send an email or post on LinkedIn without your permission. It follows a strict "Human-in-the-Loop" rule:

1.  HamzAI creates a draft in **Pending_Approval**.
2.  You read it and make sure it looks good.
3.  You move it to the **Approved** folder.
4.  HamzAI sends it automatically!

You are always the boss; HamzAI is just the assistant.

---

## 📋 Requirements
1. **Python**: The language HamzAI speaks.
2. **Internet**: So the Sentinels can see your messages.
3. **Claude Code**: The engine that powers the planning.

*HamzAI: Structure your digital presence.*
