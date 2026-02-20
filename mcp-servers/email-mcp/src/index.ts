#!/usr/bin/env node

import {StdioServerTransport, createHandler, createServer} from "@modelcontextprotocol/sdk";
import {z} from "zod";
import {google} from "googleapis";
import NodeCache from "node-cache";
import * as fs from "fs/promises";
import * as path from "path";
import * as os from "os";

// Initialize cache for rate limiting and token management
const cache = new NodeCache({ stdTTL: 600 }); // 10 minutes default TTL

// Environment configuration
const VAULT_PATH = process.env.VAULT_PATH || "./AI_Employee_Vault";
const DEV_MODE = process.env.DEV_MODE === "true";
const GMAIL_CREDENTIALS_PATH = process.env.GMAIL_CREDENTIALS || `${VAULT_PATH}/Config/gmail_credentials.json`;
const APPROVED_EMAILS_PATH = `${VAULT_PATH}/Approved/Email`;

// Gmail API setup
let oauth2Client: any = null;

async function initializeGmailAuth() {
  try {
    const credentials = JSON.parse(await fs.readFile(GMAIL_CREDENTIALS_PATH, "utf8"));

    const {client_secret, client_id, redirect_uris} = credentials.installed;
    oauth2Client = new google.auth.OAuth2(client_id, client_secret, redirect_uris[0]);

    // Check if token exists and is valid
    const tokenPath = path.join(path.dirname(GMAIL_CREDENTIALS_PATH), "gmail_token.json");
    try {
      const token = JSON.parse(await fs.readFile(tokenPath, "utf8"));
      oauth2Client.setCredentials(token);
    } catch (error) {
      console.error("Could not load existing token. Please authenticate first.");
      throw error;
    }
  } catch (error) {
    console.error(`Failed to initialize Gmail authentication: ${error}`);
    throw error;
  }
}

// Rate limiting functions
function checkRateLimit(recipient?: string): { allowed: boolean, resetTime?: number } {
  const now = Date.now();
  const hourAgo = now - 3600000; // 1 hour in milliseconds
  const dayAgo = now - 86400000; // 1 day in milliseconds

  // Get current counts from cache
  let hourlyCount = cache.get<number>("email_hourly_count") || 0;
  let dailyCount = cache.get<number>("email_daily_count") || 0;

  // Check if we need to reset counters (if last count was more than 1 hour ago)
  const lastCountTime = cache.get<number>("last_count_time");
  if (!lastCountTime || lastCountTime < hourAgo) {
    hourlyCount = 0;
  }
  if (!lastCountTime || lastCountTime < dayAgo) {
    dailyCount = 0;
  }

  // Update last count time
  cache.set("last_count_time", now);

  // Check limits
  if (hourlyCount >= 10 || dailyCount >= 50) {
    const nextReset = Math.min(
      (cache.get<number>("last_count_time") || now) + 3600000, // Next hour
      (cache.get<number>("last_count_time") || now) + 86400000  // Next day
    );
    return { allowed: false, resetTime: nextReset };
  }

  // Increment the counters
  cache.set("email_hourly_count", hourlyCount + 1);
  cache.set("email_daily_count", dailyCount + 1);

  return { allowed: true };
}

// Check if approval exists for sending an email
async function checkEmailApproval(subject: string, recipients: string | string[]): Promise<{ approved: boolean, approvalFile?: string }> {
  // Convert recipients to array if it's a string
  const recipientList = Array.isArray(recipients) ? recipients : [recipients];

  // Look for approval files in the Approved/Email directory
  try {
    const files = await fs.readdir(APPROVED_EMAILS_PATH);

    for (const file of files) {
      if (file.endsWith('.md')) {
        const content = await fs.readFile(path.join(APPROVED_EMAILS_PATH, file), 'utf8');

        // Check if this approval matches our email (by subject and recipients)
        if (content.includes(subject) && recipientList.some(recipient => content.includes(recipient))) {
          return { approved: true, approvalFile: file };
        }
      }
    }
  } catch (error) {
    console.error(`Error checking email approval: ${error}`);
    // If directory doesn't exist, assume no approvals exist
  }

  return { approved: false };
}

// Define tool schemas with Zod validation
const draftEmailSchema = z.object({
  to: z.string().email().or(z.array(z.string().email())),
  subject: z.string().min(1).max(500),
  body: z.string().min(1).max(50000),
  cc: z.string().email().optional().or(z.array(z.string().email()).optional()),
  bcc: z.string().email().optional().or(z.array(z.string().email()).optional()),
  html: z.boolean().optional().default(false)
});

const sendEmailSchema = z.object({
  to: z.string().email().or(z.array(z.string().email())),
  subject: z.string().min(1).max(500),
  body: z.string().min(1).max(50000),
  cc: z.string().email().optional().or(z.array(z.string().email()).optional()),
  bcc: z.string().email().optional().or(z.array(z.string().email()).optional()),
  html: z.boolean().optional().default(false)
});

const searchEmailsSchema = z.object({
  query: z.string().min(1),
  maxResults: z.number().min(1).max(100).optional().default(10),
  includeSpamTrash: z.boolean().optional().default(false)
});

const getThreadSchema = z.object({
  threadId: z.string().min(1)
});

const labelEmailSchema = z.object({
  messageId: z.string().min(1),
  labelIds: z.array(z.string()).min(1)
});

// MCP Server Tools
const tools = {
  // Draft email tool
  async draft_email(params: z.infer<typeof draftEmailSchema>) {
    if (!oauth2Client) {
      throw new Error("Gmail not authenticated. Run authentication first.");
    }

    try {
      // Prepare the email message
      const to = Array.isArray(params.to) ? params.to.join(', ') : params.to;
      const cc = params.cc ? (Array.isArray(params.cc) ? params.cc.join(', ') : params.cc) : undefined;
      const bcc = params.bcc ? (Array.isArray(params.bcc) ? params.bcc.join(', ') : params.bcc) : undefined;

      const emailContent = [
        `To: ${to}`,
        cc ? `Cc: ${cc}` : null,
        bcc ? `Bcc: ${bcc}` : null,
        `Subject: ${params.subject}`,
        'MIME-Version: 1.0',
        'Content-Type: text/plain; charset=utf-8',
        '',
        params.body
      ].filter(Boolean).join('\n');

      const base64EncodedEmail = Buffer.from(emailContent).toString('base64');
      const requestBody = { message: { raw: base64EncodedEmail } };

      // Create draft using Gmail API
      const gmail = google.gmail({version: 'v1', auth: oauth2Client});
      const draft = await gmail.users.drafts.create({
        userId: 'me',
        requestBody
      });

      return {
        success: true,
        draftId: draft.data.id,
        threadId: draft.data.message?.threadId,
        message: "Draft created successfully"
      };
    } catch (error) {
      console.error("Error creating draft:", error);
      throw new Error(`Failed to create draft: ${error}`);
    }
  },

  // Send email tool with approval check
  async send_email(params: z.infer<typeof sendEmailSchema>) {
    if (!oauth2Client) {
      throw new Error("Gmail not authenticated. Run authentication first.");
    }

    // Check rate limits
    const rateLimit = checkRateLimit();
    if (!rateLimit.allowed) {
      throw new Error(`Rate limit exceeded. Try again later. Next reset: ${new Date(rateLimit.resetTime!).toISOString()}`);
    }

    // In DEV_MODE, just log the email instead of sending
    if (DEV_MODE) {
      console.log(`DEV MODE: Email not sent, would have sent to: ${Array.isArray(params.to) ? params.to.join(', ') : params.to}`);
      console.log(`Subject: ${params.subject}`);
      console.log(`Body: ${params.body.substring(0, 100)}...`); // First 100 chars
      return {
        success: true,
        messageId: "dev-mode-dummy-id",
        message: "Email logged in dev mode (not sent)"
      };
    }

    // Check for approval before sending
    const approval = await checkEmailApproval(params.subject, params.to);
    if (!approval.approved) {
      throw new Error(`Sending email requires approval. Move an approval file to ${APPROVED_EMAILS_PATH} containing this subject and recipient.`);
    }

    try {
      // Prepare the email message
      const to = Array.isArray(params.to) ? params.to.join(', ') : params.to;
      const cc = params.cc ? (Array.isArray(params.cc) ? params.cc.join(', ') : params.cc) : undefined;
      const bcc = params.bcc ? (Array.isArray(params.bcc) ? params.bcc.join(', ') : params.bcc) : undefined;

      const contentType = params.html ? 'text/html' : 'text/plain';
      const emailContent = [
        `To: ${to}`,
        cc ? `Cc: ${cc}` : null,
        bcc ? `Bcc: ${bcc}` : null,
        `Subject: ${params.subject}`,
        'MIME-Version: 1.0',
        `Content-Type: ${contentType}; charset=utf-8`,
        '',
        params.body
      ].filter(Boolean).join('\n');

      const base64EncodedEmail = Buffer.from(emailContent).toString('base64');
      const requestBody = { raw: base64EncodedEmail };

      // Send email using Gmail API
      const gmail = google.gmail({version: 'v1', auth: oauth2Client});
      const result = await gmail.users.messages.send({
        userId: 'me',
        requestBody
      });

      // Remove the approval file after sending
      if (approval.approvalFile) {
        try {
          await fs.unlink(path.join(APPROVED_EMAILS_PATH, approval.approvalFile));
        } catch (error) {
          console.error(`Failed to remove approval file ${approval.approvalFile}:`, error);
        }
      }

      return {
        success: true,
        messageId: result.data.id,
        threadId: result.data.threadId,
        message: "Email sent successfully"
      };
    } catch (error) {
      console.error("Error sending email:", error);
      throw new Error(`Failed to send email: ${error}`);
    }
  },

  // Search emails tool
  async search_emails(params: z.infer<typeof searchEmailsSchema>) {
    if (!oauth2Client) {
      throw new Error("Gmail not authenticated. Run authentication first.");
    }

    try {
      const gmail = google.gmail({version: 'v1', auth: oauth2Client});
      const response = await gmail.users.messages.list({
        userId: 'me',
        q: params.query,
        maxResults: params.maxResults,
        includeSpamTrash: params.includeSpamTrash
      });

      if (!response.data.messages) {
        return { success: true, emails: [], count: 0 };
      }

      // Get details for each message
      const emails = [];
      for (const message of response.data.messages.slice(0, params.maxResults)) {
        try {
          const msgResponse = await gmail.users.messages.get({
            userId: 'me',
            id: message.id,
            format: 'metadata',
            metadataHeaders: ['Subject', 'From', 'To', 'Date', 'Cc']
          });

          const headers = msgResponse.data.payload?.headers || [];
          const emailData = {
            id: msgResponse.data.id,
            threadId: msgResponse.data.threadId,
            subject: headers.find(h => h.name === 'Subject')?.value || '(no subject)',
            from: headers.find(h => h.name === 'From')?.value || '(no sender)',
            to: headers.find(h => h.name === 'To')?.value || '(no recipient)',
            cc: headers.find(h => h.name === 'Cc')?.value,
            date: headers.find(h => h.name === 'Date')?.value,
            snippet: msgResponse.data.snippet
          };

          emails.push(emailData);
        } catch (error) {
          console.error(`Error getting message ${message.id}:`, error);
          continue;
        }
      }

      return {
        success: true,
        emails,
        count: emails.length
      };
    } catch (error) {
      console.error("Error searching emails:", error);
      throw new Error(`Failed to search emails: ${error}`);
    }
  },

  // Get email thread tool
  async get_thread(params: z.infer<typeof getThreadSchema>) {
    if (!oauth2Client) {
      throw new Error("Gmail not authenticated. Run authentication first.");
    }

    try {
      const gmail = google.gmail({version: 'v1', auth: oauth2Client});
      const response = await gmail.users.threads.get({
        userId: 'me',
        id: params.threadId,
        format: 'full'
      });

      const messages = response.data.messages?.map(msg => {
        const headers = msg.payload?.headers || [];
        return {
          id: msg.id,
          subject: headers.find(h => h.name === 'Subject')?.value || '(no subject)',
          from: headers.find(h => h.name === 'From')?.value || '(no sender)',
          date: headers.find(h => h.name === 'Date')?.value,
          body: msg.snippet || '',
          threadId: msg.threadId
        };
      }) || [];

      return {
        success: true,
        threadId: response.data.id,
        messages,
        count: messages.length
      };
    } catch (error) {
      console.error("Error getting thread:", error);
      throw new Error(`Failed to get thread: ${error}`);
    }
  },

  // Label email tool
  async label_email(params: z.infer<typeof labelEmailSchema>) {
    if (!oauth2Client) {
      throw new Error("Gmail not authenticated. Run authentication first.");
    }

    try {
      const gmail = google.gmail({version: 'v1', auth: oauth2Client});
      const response = await gmail.users.messages.modify({
        userId: 'me',
        id: params.messageId,
        requestBody: {
          addLabelIds: params.labelIds,
          removeLabelIds: []
        }
      });

      return {
        success: true,
        messageId: response.data.id,
        labelIds: response.data.labelIds,
        message: "Labels applied successfully"
      };
    } catch (error) {
      console.error("Error applying labels:", error);
      throw new Error(`Failed to apply labels: ${error}`);
    }
  }
};

// Create MCP handler with tools
const handler = createHandler({
  tools: {
    draft_email: {
      description: "Create a draft email in Gmail. Does not require approval.",
      inputSchema: draftEmailSchema,
      handler: tools.draft_email
    },
    send_email: {
      description: "Send an email via Gmail. Requires approval file in Approved/Email/ folder.",
      inputSchema: sendEmailSchema,
      handler: tools.send_email
    },
    search_emails: {
      description: "Search emails using Gmail query syntax.",
      inputSchema: searchEmailsSchema,
      handler: tools.search_emails
    },
    get_thread: {
      description: "Retrieve a conversation thread by its ID.",
      inputSchema: getThreadSchema,
      handler: tools.get_thread
    },
    label_email: {
      description: "Apply labels to an email message.",
      inputSchema: labelEmailSchema,
      handler: tools.label_email
    }
  }
});

// Resources endpoint
handler.resources.setLister(async () => {
  if (!oauth2Client) {
    return {
      resources: []
    };
  }

  try {
    // Get recent drafts
    const gmail = google.gmail({version: 'v1', auth: oauth2Client});
    const draftsResponse = await gmail.users.drafts.list({
      userId: 'me',
      maxResults: 10
    });

    const drafts = draftsResponse.data.drafts?.map(draft => ({
      uri: `gmail://draft/${draft.id}`,
      name: `Draft: ${draft.message?.snippet || 'Untitled'}`,
      mimeType: 'message/rfc822',
      size: draft.message?.sizeEstimate,
      createdAt: draft.message?.internalDate ? new Date(parseInt(draft.message.internalDate)).toISOString() : undefined
    })) || [];

    return {
      resources: drafts
    };
  } catch (error) {
    console.error("Error listing resources:", error);
    return {
      resources: []
    };
  }
});

// Initialize authentication and start server
async function main() {
  try {
    // Initialize Gmail authentication
    await initializeGmailAuth();
    console.log("Gmail authentication initialized successfully");

    // Create the MCP server
    const server = createServer({
      handler,
      capabilities: {
        tools: true,
        resources: true
      }
    });

    // Create stdio transport and start the server
    const transport = new StdioServerTransport();
    await server.listen(transport);

    console.log("Email MCP Server started successfully");
    console.log(`DEV_MODE: ${DEV_MODE ? "ON" : "OFF"}`);
    console.log(`VAULT_PATH: ${VAULT_PATH}`);
    console.log("Server is ready to handle requests...");
  } catch (error) {
    console.error("Failed to start Email MCP Server:", error);
    process.exit(1);
  }
}

// Handle shutdown gracefully
process.on('SIGINT', () => {
  console.log('\nShutting down Email MCP Server...');
  process.exit(0);
});

process.on('SIGTERM', () => {
  console.log('Received SIGTERM, shutting down Email MCP Server...');
  process.exit(0);
});

// Start the server
if (require.main === module) {
  main();
}