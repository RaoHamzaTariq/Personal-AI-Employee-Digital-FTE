# MCP Server Implementation Patterns

## MCP Protocol Fundamentals

### Server Structure (Node.js)
```javascript
import { Server } from '@modelcontextprotocol/sdk';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/transport';
import { z } from 'zod';

class MCPBaseServer {
  constructor(name, version) {
    this.server = new Server({
      name,
      version,
      capabilities: {
        tools: { list: true, call: true },
        resources: { list: true, read: true },
        prompts: { list: true, get: true }
      }
    });
    this.tools = {};
  }

  registerTool(name, schema, handler) {
    this.tools[name] = {
      schema,
      handler
    };

    this.server.setRequestHandler('tools/call', async (request) => {
      if (request.params.name !== name) return null;

      // Validate inputs
      const parsed = schema.safeParse(request.params.arguments);
      if (!parsed.success) {
        return {
          isError: true,
          content: { type: 'error', message: parsed.error.message }
        };
      }

      try {
        const result = await handler(parsed.data);
        return { isError: false, content: { type: 'result', result } };
      } catch (error) {
        return {
          isError: true,
          content: { type: 'error', message: error.message }
        };
      }
    });
  }

  async start() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
  }
}
```

## Authentication Patterns

### OAuth2 with Token Refresh
```javascript
class OAuthManager {
  constructor(config) {
    this.clientId = config.clientId;
    this.clientSecret = config.clientSecret;
    this.tokenEndpoint = config.tokenEndpoint;
    this.scopes = config.scopes;
  }

  async getValidToken() {
    let token = await this.loadToken();

    if (!token || this.isTokenExpired(token)) {
      if (token && token.refresh_token) {
        token = await this.refreshToken(token.refresh_token);
      } else {
        throw new Error('No valid token available. Please re-authenticate.');
      }
    }

    return token;
  }

  async refreshToken(refreshToken) {
    const response = await fetch(this.tokenEndpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({
        grant_type: 'refresh_token',
        refresh_token: refreshToken,
        client_id: this.clientId,
        client_secret: this.clientSecret
      })
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(`Token refresh failed: ${data.error}`);
    }

    // Save new token
    await this.saveToken(data);
    return data;
  }

  isTokenExpired(token) {
    // Refresh 5 minutes before expiry to be safe
    const now = Math.floor(Date.now() / 1000);
    return token.expires_at - now < 300;
  }
}
```

### API Key Management
```javascript
class APIKeyManager {
  constructor() {
    this.keys = new Map();
  }

  async getAPIKey(serviceName) {
    // Get from environment variable
    const envKey = process.env[`${serviceName.toUpperCase()}_API_KEY`];
    if (envKey) {
      return envKey;
    }

    // Fallback to encrypted file storage
    const encryptedKey = await this.loadEncryptedKey(serviceName);
    if (encryptedKey) {
      return this.decrypt(encryptedKey);
    }

    throw new Error(`No API key found for ${serviceName}`);
  }

  validateAPIKey(key) {
    // Basic validation patterns
    const patterns = [
      /^[a-zA-Z0-9_-]+$/,  // Basic alphanum with underscores/dashes
      /^sk-[a-zA-Z0-9]+$/, // Stripe-like pattern
      /^[0-9a-f]{32,}$/    // Hex pattern
    ];

    return patterns.some(pattern => pattern.test(key));
  }
}
```

## Safety Control Implementation

### Rate Limiting with Token Bucket
```javascript
class RateLimiter {
  constructor(capacity, refillRate) {
    this.capacity = capacity;      // Max tokens
    this.refillRate = refillRate;  // Tokens per second
    this.tokens = capacity;        // Current tokens
    this.lastRefill = Date.now();  // Last refill time
  }

  async isAllowed(operation) {
    await this.refillTokens();
    if (this.tokens > 0) {
      this.tokens--;
      return true;
    }
    return false;
  }

  async refillTokens() {
    const now = Date.now();
    const timePassed = (now - this.lastRefill) / 1000; // seconds
    const tokensToAdd = timePassed * this.refillRate;

    this.tokens = Math.min(this.capacity, this.tokens + tokensToAdd);
    this.lastRefill = now;
  }

  async getWaitTime() {
    await this.refillTokens();
    if (this.tokens > 0) return 0;

    // Calculate time until next token
    return Math.ceil(1 / this.refillRate);
  }
}
```

### Circuit Breaker Pattern
```javascript
class CircuitBreaker {
  constructor(threshold = 5, timeout = 60000) {
    this.threshold = threshold;    // Failure threshold
    this.timeout = timeout;        // Reset timeout (ms)
    this.failureCount = 0;
    this.lastFailure = null;
    this.state = 'CLOSED';         // CLOSED, OPEN, HALF_OPEN
    this.nextAttempt = null;
  }

  async call(fn, ...args) {
    if (this.state === 'OPEN') {
      if (Date.now() >= this.nextAttempt) {
        this.state = 'HALF_OPEN';
      } else {
        throw new Error('Circuit breaker OPEN - service temporarily unavailable');
      }
    }

    try {
      const result = await fn(...args);
      this.onSuccess();
      return result;
    } catch (error) {
      this.onFailure();
      throw error;
    }
  }

  onSuccess() {
    this.failureCount = 0;
    this.state = 'CLOSED';
  }

  onFailure() {
    this.failureCount++;
    this.lastFailure = Date.now();

    if (this.failureCount >= this.threshold) {
      this.state = 'OPEN';
      this.nextAttempt = Date.now() + this.timeout;
    }
  }
}
```

## Email MCP Server Example

```javascript
import { Server } from '@modelcontextprotocol/sdk';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/transport';
import { z } from 'zod';
import { google } from 'googleapis';

// Tool schemas
const SendEmailSchema = z.object({
  to: z.string().email(),
  subject: z.string().max(998),
  body: z.string().max(10000),
  cc: z.array(z.string().email()).optional(),
  bcc: z.array(z.string().email()).optional(),
  html: z.boolean().optional().default(false)
});

const SearchEmailsSchema = z.object({
  query: z.string(),
  maxResults: z.number().min(1).max(100).optional().default(10),
  includeSpamTrash: z.boolean().optional().default(false)
});

class EmailMCP {
  constructor() {
    this.server = new Server({
      name: 'atlas-email-mcp',
      version: '1.0.0'
    });

    this.oauthManager = new OAuthManager({
      clientId: process.env.GOOGLE_CLIENT_ID,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET,
      tokenEndpoint: 'https://oauth2.googleapis.com/token',
      scopes: ['https://www.googleapis.com/auth/gmail.send', 'https://www.googleapis.com/auth/gmail.readonly']
    });

    this.rateLimiter = new RateLimiter(25, 1/30); // 25 emails per 30 seconds
    this.circuitBreaker = new CircuitBreaker(3, 300000); // 5 minute timeout

    this.registerTools();
  }

  registerTools() {
    // Send email tool
    this.server.setRequestHandler('tools/call', async (request) => {
      if (request.params.name !== 'send_email') return null;

      const parsed = SendEmailSchema.safeParse(request.params.arguments);
      if (!parsed.success) {
        return {
          isError: true,
          content: { type: 'error', message: parsed.error.message }
        };
      }

      try {
        // Safety checks
        if (await this.oauthManager.isTokenExpired()) {
          throw new Error('Authentication token expired. Please re-authenticate.');
        }

        if (!(await this.rateLimiter.isAllowed('send_email'))) {
          const waitTime = await this.rateLimiter.getWaitTime();
          throw new Error(`Rate limit exceeded. Please wait ${waitTime} seconds.`);
        }

        // Dry run mode
        if (process.env.DRY_RUN === 'true') {
          return {
            isError: false,
            content: {
              type: 'result',
              result: {
                status: 'simulated',
                message: `Would send email to ${parsed.data.to}`,
                estimated_id: `sim_${Date.now()}`
              }
            }
          };
        }

        // Execute via circuit breaker
        const result = await this.circuitBreaker.call(this.sendEmail.bind(this), parsed.data);

        // Audit log
        await this.logAction('send_email', parsed.data, result);

        return {
          isError: false,
          content: { type: 'result', result }
        };
      } catch (error) {
        return {
          isError: true,
          content: { type: 'error', message: error.message }
        };
      }
    });

    // Search emails tool
    this.server.setRequestHandler('tools/call', async (request) => {
      if (request.params.name !== 'search_emails') return null;

      const parsed = SearchEmailsSchema.safeParse(request.params.arguments);
      if (!parsed.success) {
        return {
          isError: true,
          content: { type: 'error', message: parsed.error.message }
        };
      }

      try {
        const result = await this.circuitBreaker.call(this.searchEmails.bind(this), parsed.data);
        return {
          isError: false,
          content: { type: 'result', result }
        };
      } catch (error) {
        return {
          isError: true,
          content: { type: 'error', message: error.message }
        };
      }
    });
  }

  async sendEmail(params) {
    // Get OAuth2 client
    const token = await this.oauthManager.getValidToken();
    const auth = new google.auth.OAuth2();
    auth.setCredentials({ access_token: token.access_token });

    const gmail = google.gmail({ version: 'v1', auth });

    // Create message
    const email = [
      `To: ${params.to}`,
      `Subject: ${params.subject}`,
      'Content-Type: text/plain; charset=utf-8',
      '',
      params.body
    ].join('\n');

    const encodedMessage = Buffer.from(email).toString('base64')
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=+$/, '');

    // Send email
    const result = await gmail.users.messages.send({
      userId: 'me',
      requestBody: {
        raw: encodedMessage
      }
    });

    return {
      status: 'sent',
      message_id: result.data.id,
      thread_id: result.data.threadId
    };
  }

  async searchEmails(params) {
    const token = await this.oauthManager.getValidToken();
    const auth = new google.auth.OAuth2();
    auth.setCredentials({ access_token: token.access_token });

    const gmail = google.gmail({ version: 'v1', auth });

    const result = await gmail.users.messages.list({
      userId: 'me',
      q: params.query,
      maxResults: params.maxResults,
      includeSpamTrash: params.includeSpamTrash
    });

    // Get full message details for each
    const messages = await Promise.all(
      (result.data.messages || []).map(async (msg) => {
        const fullMessage = await gmail.users.messages.get({
          userId: 'me',
          id: msg.id
        });
        return this.formatMessage(fullMessage.data);
      })
    );

    return {
      messages,
      total_found: result.data.resultSizeEstimate
    };
  }

  formatMessage(message) {
    // Extract headers and body
    const headers = message.payload.headers.reduce((acc, header) => {
      acc[header.name.toLowerCase()] = header.value;
      return acc;
    }, {});

    let body = '';
    if (message.payload.parts) {
      const textPart = message.payload.parts.find(part => part.mimeType === 'text/plain');
      if (textPart && textPart.body && textPart.body.data) {
        body = Buffer.from(textPart.body.data, 'base64').toString('utf-8');
      }
    }

    return {
      id: message.id,
      threadId: message.threadId,
      from: headers.from,
      to: headers.to,
      subject: headers.subject,
      date: headers.date,
      snippet: message.snippet,
      body: body
    };
  }

  async logAction(action, params, result) {
    const logEntry = {
      timestamp: new Date().toISOString(),
      action,
      params: this.sanitizeParams(params),
      result,
      server: 'email-mcp'
    };

    // Write to audit log
    const fs = require('fs').promises;
    const logDir = process.env.LOG_DIR || './logs';
    await fs.appendFile(
      `${logDir}/email_audit.log`,
      JSON.stringify(logEntry) + '\n',
      'utf8'
    );
  }

  sanitizeParams(params) {
    // Remove sensitive information from logs
    const sanitized = { ...params };
    if (sanitized.body) {
      sanitized.body = sanitized.body.substring(0, 100) + '...[truncated]';
    }
    return sanitized;
  }

  async start() {
    const transport = new StdioServerTransport();
    await this.server.connect(transport);
  }
}

// Start the server
if (require.main === module) {
  const emailMCP = new EmailMCP();
  emailMCP.start().catch(console.error);
}
```

## Approval Flow Implementation

### File-Based Approval System
```javascript
class ApprovalManager {
  constructor(vaultPath) {
    this.vaultPath = vaultPath;
    this.approvalDir = `${vaultPath}/Pending_Approval`;
    this.approvedDir = `${vaultPath}/Approved`;
  }

  async requestApproval(toolName, params, operationId) {
    // Create approval file
    const approvalFile = path.join(
      this.approvalDir,
      `APPROVAL_${Date.now()}_${operationId}.md`
    );

    const approvalContent = `---
id: ${operationId}
tool: ${toolName}
status: pending_approval
request_timestamp: "${new Date().toISOString()}"
---
## Action Required: ${toolName}

**Operation ID:** ${operationId}

**Parameters:**
\`\`\`json
${JSON.stringify(params, null, 2)}
\`\`\`

**Action:**
Please review the above parameters and move this file to the \`${this.approvedDir}\` folder to approve, or to the \`Rejected\` folder to deny.

**Note:** This operation requires approval due to its sensitive nature.
`;

    await fs.promises.writeFile(approvalFile, approvalContent);
    return { status: 'approval_required', approval_file: approvalFile };
  }

  async isApproved(operationId) {
    // Check if approval file exists in Approved directory
    const approvedFiles = await fs.promises.readdir(this.approvedDir);
    return approvedFiles.some(file => file.includes(operationId));
  }

  async verifyAndExecute(approvalId, actionFn) {
    if (await this.isApproved(approvalId)) {
      return await actionFn();
    }
    throw new Error(`Operation ${approvalId} is not approved`);
  }
}
```

## Python MCP Server Example

```python
from mcp import stdio, Server
from mcp.server import NotificationOptions
from mcp.types import Tool, ToolCall, Result
from pydantic import BaseModel, Field, ValidationError
import asyncio
import aiohttp
import os
import logging
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta
import json

class EmailMCPService:
    def __init__(self):
        self.server = Server("atlas-email-mcp")
        self.session = None
        self.oauth_client = None
        self.setup_logging()
        self.rate_limiter = {}

    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('email_mcp.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    async def initialize(self):
        """Initialize the service"""
        self.session = aiohttp.ClientSession()
        # Setup OAuth client here

    async def check_rate_limit(self, user_id: str, action: str) -> bool:
        """Check if user is within rate limits"""
        key = f"{user_id}:{action}"
        now = datetime.now()

        if key not in self.rate_limiter:
            self.rate_limiter[key] = []

        # Remove requests older than 1 hour
        one_hour_ago = now - timedelta(hours=1)
        self.rate_limiter[key] = [
            req_time for req_time in self.rate_limiter[key]
            if req_time > one_hour_ago
        ]

        # Check limit (e.g., 100 requests per hour)
        if len(self.rate_limiter[key]) >= 100:
            return False

        self.rate_limiter[key].append(now)
        return True

    async def send_email_impl(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Implementation for sending email"""
        # Check rate limit
        if not await self.check_rate_limit("default_user", "send_email"):
            raise Exception("Rate limit exceeded: Maximum 100 emails per hour")

        # Dry run check
        if os.getenv('DRY_RUN', '').lower() == 'true':
            self.logger.info(f"Dry run: Would send email to {params['to']}")
            return {
                "status": "simulated",
                "message": f"Would send email to {params['to']}",
                "simulated_id": f"sim_{int(asyncio.get_event_loop().time())}"
            }

        # Actual email sending would go here
        # This is where you'd integrate with your email service
        try:
            # Example integration with SendGrid or SMTP
            # response = await self.send_via_api(params)

            # For now, return success
            return {
                "status": "sent",
                "message_id": "msg_123",
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"Failed to send email: {str(e)}")
            raise

    def register_tools(self):
        """Register MCP tools"""

        # Send email tool
        class SendEmailParams(BaseModel):
            to: str
            subject: str = Field(..., max_length=998)
            body: str
            cc: Optional[List[str]] = []
            bcc: Optional[List[str]] = []
            html: Optional[bool] = False

        async def send_email_handler(params: SendEmailParams) -> Dict[str, Any]:
            try:
                result = await self.send_email_impl(params.dict())
                # Log the action
                await self.log_action("send_email", params.dict(), result)
                return result
            except ValidationError as ve:
                raise Exception(f"Invalid parameters: {ve}")
            except Exception as e:
                self.logger.error(f"send_email error: {str(e)}")
                raise

        self.server.register_tool(
            "send_email",
            SendEmailParams,
            send_email_handler,
            "Send an email to specified recipient"
        )

        # Draft email tool
        class DraftEmailParams(BaseModel):
            to: str
            subject: str = Field(..., max_length=998)
            body: str
            cc: Optional[List[str]] = []
            attachments: Optional[List[str]] = []

        async def draft_email_handler(params: DraftEmailParams) -> Dict[str, Any]:
            try:
                # For draft, we don't need to rate limit as strictly
                result = {
                    "status": "drafted",
                    "draft_id": f"draft_{int(asyncio.get_event_loop().time())}",
                    "preview_url": f"https://example.com/draft/{int(asyncio.get_event_loop().time())}"
                }
                await self.log_action("draft_email", params.dict(), result)
                return result
            except ValidationError as ve:
                raise Exception(f"Invalid parameters: {ve}")
            except Exception as e:
                self.logger.error(f"draft_email error: {str(e)}")
                raise

        self.server.register_tool(
            "draft_email",
            DraftEmailParams,
            draft_email_handler,
            "Create an email draft"
        )

    async def log_action(self, action: str, params: Dict[str, Any], result: Dict[str, Any]):
        """Log action for audit purposes"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action,
            "params": self.sanitize_params(params),
            "result": result,
            "server": "email-mcp"
        }

        # Write to log file
        log_dir = os.getenv('LOG_DIR', './logs')
        os.makedirs(log_dir, exist_ok=True)

        with open(f"{log_dir}/email_audit.log", 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry) + '\n')

    def sanitize_params(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Remove sensitive data from params for logging"""
        sanitized = params.copy()
        if 'body' in sanitized and isinstance(sanitized['body'], str):
            sanitized['body'] = sanitized['body'][:100] + '...[truncated]'
        return sanitized

async def main():
    service = EmailMCPService()
    await service.initialize()
    service.register_tools()

    # Set up stdio transport
    async with stdio.stdio_server() as (read_stream, write_stream):
        await service.server.run(
            read_stream,
            write_stream,
            NotificationOptions()
        )

if __name__ == "__main__":
    asyncio.run(main())
```

These implementation patterns show various approaches to building MCP servers with proper safety controls, authentication, error handling, and audit logging.