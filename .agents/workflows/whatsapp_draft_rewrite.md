---
description: How Claude (the AI) should rewrite WhatsApp personal message drafts.
---

# 🤖 Workflow: WhatsApp Draft Rewrite

When the user asks to "rewrite this message" or "generate a reply for this WhatsApp draft," follow these steps:

1.  **Identify the Draft**: Locate the markdown file in `AI_Employee_Vault/Pending_Approval/WhatsApp/`.
2.  **Read Context**: 
    *   Read the `Message:` section in the file to understand the incoming message.
    *   Note the `chat_name:` and `contact_type:` from the frontmatter.
3.  **Generate AI Content**:
    *   Using the context, generate a friendly, professional, and personalized response.
    *   Heed any specific instructions from the user (e.g., "tell them I'll call them at 5 PM").
4.  **Update the File**:
    *   Replace the `{{greeting}}` and `{{body}}` placeholders in the file with the generated content.
    *   Maintain the frontmatter and structure of the file.
5.  **Notify the User**: Briefly inform the user that the draft has been updated and is ready for their final review or for moving to `Approved/WhatsApp/`.

## Example Rewrite Logic:
- **Greeting**: "Hi [Name]," or "Hey [Name],"
- **Body**: "Thanks for reaching out! [Personalized response based on message content]. I'll get back to you formally soon."
