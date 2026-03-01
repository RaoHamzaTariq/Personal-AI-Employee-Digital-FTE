# 👥 Facebook: Community Engagement & CEO Presence Guide

Facebook is where your brand builds trust and community. This guide explains how HamzAI keeps your profile or page active, responding to fans and sharing updates with zero manual effort from you.

---

## 🎭 The "Community Manager" Metaphor

Imagine you hired a local community manager named **Sam**. Sam's job is to sit at their desk, open your Facebook Page, and see if anyone has commented "How much?" or "When will this ship?". 

**This is exactly what the `FacebookWatcher` does.** It acts as a set of digital eyes that scan your notifications and a set of digital hands that type your responses.

---

## 🛠️ The "Approved" Social Workflow

You are the final judge of every Facebook post. The AI works FOR you, not INSTEAD of you.

### Step 1: Automated Drafting (The AI's Turn)
The AI looks at your Odoo products or latest `Business_Goals.md`. It writes a draft post at:
`AI_Employee_Vault/Pending_Approval/Facebook/`.

### Step 2: Your Review (The CEO's Turn)
1.  **Open the Draft**: Check the Markdown file.
2.  **Edit**: If the AI forgot to mention your "Fast Shipping" guarantee, add it to the text!
3.  **Approve**: Drag and drop the file into the `AI_Employee_Vault/Approved/Facebook/` folder.

### Step 3: Fast Execution (The Sentinel's Turn)
Every minute, the Facebook Sentinel looks at the `Approved` folder. 
1.  It sees your message.
2.  It opens a secure "Stealth Browser" (it already has your Facebook login).
3.  It clicks "What's on your mind?".
4.  It types exactly what you approved.
5.  It clicks **Post**.
6.  It archives the file to the `Done` folder so you can see your posting history.

---

## 🔐 The "Stealth Browser" (CEO-Simple Explanation)

Facebook is very smart—it can tell when a bot is trying to use it. To keep your account safe, HamzAI uses a **Persistent Profile**.

*   **Human Fingerprint**: The AI uses a "Digital Signature" that identifies it as a regular Chrome browser on a Windows desktop. It never looks like a "bot" to Facebook's security.
*   **Persistent Cookies**: Because it saves your local cache and cookies, Facebook thinks you just left the tab open from earlier in the day. You won't get "New Device" alerts every time the AI runs.

---

## 📋 How to Send a Manual Update via the Vault

Want to share a quick update without the AI drafting it? It's as easy as a text message:

1.  **Navigate** to `AI_Employee_Vault/Approved/Facebook/`.
2.  **Create** a new file named `NewsUpdate.md`.
3.  **Paste** this text:

```yaml
---
action_id: "CEO_NEWS_02"
source: "manual"
platform: "facebook"
status: "approved"
---

I'm thrilled to announce we've just hit our Q1 revenue goal! 
A huge thank you to our incredible community for your support. 🚀

#BusinessUpdate #Milestone #HamzAI
```

Wait 60 seconds. Your post is now live on your profile.

---

## 🆘 CEO Frequently Asked Questions

### "How do I log in to Facebook for the AI?"
Use the command:
`python hamzai.py login facebook`
This opens a real browser. Log in, click "Remember My Password" in the Facebook UI, and then press ENTER in the terminal. Your login is now saved forever.

### "What if the Facebook page layout changes?"
Facebook updates its UI frequently. If the AI stops posting, don't worry! 
1.  Run `python hamzai.py pulse`. If the Facebook light is RED, it means the "Post" button moved.
2.  Check the `AI_Employee_Vault/Logs/facebook_watcher.log`. It will tell you "Could not find Post button."
3.  Contact your developer or wait for the system to auto-update its selectors.

### "Can I post images?"
Currently, the native "Approved" workflow handles **Text-Only** posts. For images, we recommend drafting the post via the Vault and adding the image manually, or using the **Facebook MCP Server** which handles media more natively.

### "Is it safe from hackers?"
Yes. Your session files are unencrypted on your local machine, but they are NEVER uploaded to any cloud. Only you and your HamzAI system have access to your Facebook "Key."
