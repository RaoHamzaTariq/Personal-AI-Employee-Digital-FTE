# ⚙️ Configuration & State

This folder contains the technical "Memory" of the HamzAI system.

### Key Files:
- `state_*.json`: Remembers which emails/posts have already been processed to prevent duplicates.
- `*_session/`: Contains encrypted browser session data (Cookies) so you don't have to log in every time.
- `gmail_token.pickle`: Your active Gmail authorization.
- `EMERGENCY_STOP`: (Optional) Create this file to immediately halt all watchers.

**⚠️ Warning:** Do not delete these files unless you want to reset the AI's memory or re-login to platforms.