# 📞 WhatsApp: Private Messaging & CEO Communication Guide

WhatsApp is your most personal business tool. This guide explains how HamzAI manages your chats, answers clients, and sends approved messages with the same privacy and security as if you were typing them yourself.

---

## 🎭 The "Personal Assistant" Metaphor

Imagine you have an assistant named **Walter**. Walter has their own computer but it's "mirrored" to your phone. Every time you get a WhatsApp message, Walter sees it, checks your Odoo database for their invoice status, and shows you a "Suggested Reply" on a Sticky Note.

**This is the `WhatsAppWatcher`'s role.** It acts as your 24/7 digital mirroring system that scans your chats and prepares your "Sticky Note" responses in the Vault.

---

## 🛠️ The "Ironclad" Privacy Workflow

WhatsApp is private. You have 100% control over every message being sent. No message ever leaves your WhatsApp without your movement.

### Step 1: Message Detection (Autonomous)
The AI scans your `chat-list`. If it sees an unread message from "Client ABC," it drafts a response (e.g., "Hi! I just checked Odoo and your invoice #123 is paid.") and places it at:
`AI_Employee_Vault/Pending_Approval/WhatsApp/`.

### Step 2: The CEO Review (Manual)
1.  **Open the file**: Check `WA_DRAFT_Hamza.md`.
2.  **Edit**: If you want to be more casual, change "Hello" to "Hey!".
3.  **Approve**: Drag the file into the `AI_Employee_Vault/Approved/WhatsApp/` folder.

### Step 3: Native Execution (The Sentinel)
Within 60 seconds of you moving the file:
1.  The WhatsApp Sentinel picks up the file.
2.  It opens a **Persistent Profile** browser.
3.  It clicks on "Client ABC" in your chat list.
4.  It types your approved message into the chat.
5.  It presses **Enter**.
6.  The file is moved to `Done/WhatsApp/` so you have a permanent record of all your sent messages.

---

## 🔐 The "Persistent Profile" (CEO-Simple)

WhatsApp is different from LinkedIn or X. It doesn't just use "Cookies"—it uses a literal **database** on your computer.

*   **Mirrored Memory**: To keep your session alive, HamzAI uses a "Persistent Context." This is a literal folder on your computer at `AI_Employee_Vault/Config/whatsapp_session/`. This folder contains everything your phone "tells" the browser. 
*   **The One-Time Link**: Because of this folder, you only have to scan the QR code **once**. Your AI then "remembers" your phone forever, unless you physically click "Log Out" on your phone.

---

## 📋 How to Message a Lead from the Vault

Want to send a quick WhatsApp without opening your phone? It's simple:

1.  **Go to** `AI_Employee_Vault/Approved/WhatsApp/`.
2.  **Create** a new file called `LeadFollowUp.md`.
3.  **Paste** this text:

```yaml
---
action_id: "WA_MANUAL_004"
source: "ceo_manual"
chat_name: "John Smith"
status: "approved"
---

Hi John! I'm reaching out from my Digital FTE system. 
Are you still interested in scaling your AI operations this quarter? 🤘📈 #HamzAI #DigitalFTE
```

**Wait 60 seconds.** Your message has been sent directly to John's phone.

---

## 🆘 CEO Common Questions

### "How do I do the one-time link?"
Run the command:
`python hamzai.py login whatsapp`
Scan the QR code with your phone. Wait 5-10 seconds until your chats appear. **CRITICAL**: Return to your terminal and **press ENTER** to safely save the session.

### "Why am I seeing 'WhatsApp login pending...' in my logs?"
This means the Sentinel is trying to open the page but it can't see your chats. 
1.  Check your phone's internet connection.
2.  Check if you accidentally logged out on your phone.
3.  Run `python hamzai.py pulse` to check the status.
4.  If it doesn't resolve, rerun the `login` command above.

### "Can I send messages to new numbers?"
No. For safety, the "Approved" workflow only works for **Existing Chats** in your list. To message a new number, search for them on your phone first, or use the **WhatsApp MCP Server** for advanced API-based messaging.

### "What if I edit the chat name?"
The `chat_name` in your Vault file MUST exactly match the name in your WhatsApp list. If you change "John Smith" to "John," make sure you update your Vault drafts too.

### "Is it safe from hackers?"
Yes. Your messages and database stay inside your `AI_Employee_Vault/`. No third party (including us) can see your messages or your session keys. It is your private digital employee.
