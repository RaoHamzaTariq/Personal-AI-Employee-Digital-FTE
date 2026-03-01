# 🚀 HamzAI: Simple Setup Guide

Setting up your Digital FTE is a 3-step process.

### Step 1: Prepare the Environment
1. Install the required tools:
   ```bash
   pip install -r requirements.txt
   ```
2. Copy the example settings file:
   ```bash
   cp .env.example .env
   ```
   *Open the `.env` file and set `DRY_RUN=true` to test without sending real messages.*

### Step 2: Connect the "Eyes" (Sentinels)
- **Gmail**: Place your `gmail_credentials.json` (from Google Cloud) into `AI_Employee_Vault/Config/`.
- **WhatsApp/LinkedIn/Facebook/X**: Use the `login` command to save your session once:
   ```bash
   python hamzai.py login whatsapp
   ```
   A browser window will open. Simply log in as you normally would, then press **Enter** in your terminal to save the session. HamzAI will remember you for all future runs.

### Step 3: Start your Employee
To start HamzAI in "Daemon Mode" (where it runs in the background):
```bash
python orchestrator.py --daemon
```

---

## 📂 Folder Cheat Sheet
- `AI_Employee_Vault/Needs_Action/`: New emails, messages, and alerts that need a response.
- `AI_Employee_Vault/Pending_Approval/`: Drafts created by the AI. **Review these first.**
- `AI_Employee_Vault/Approved/`: **Move drafts here** to actually send/post them.
- `AI_Employee_Vault/Done/`: History of every task your AI employee has completed.
- `AI_Employee_Vault/Briefings/`: Your Monday Morning CEO reports.
- `AI_Employee_Vault/Playbooks/`: Where you tell the AI "how to speak" (Tone & Style).
- `AI_Employee_Vault/Config/`: Where sessions and credentials live. Do not edit manually.

## 🆘 Troubleshooting
- If a sentinel shows "OFFLINE" in `hamzai pulse`, try running it individually:
  ```bash
  python hamzai.py run gmail
  ```
- Check the `AI_Employee_Vault/Logs/` folder for detailed error reports.
