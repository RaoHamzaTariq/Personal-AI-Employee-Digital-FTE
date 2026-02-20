#!/usr/bin/env node
/**
 * Template for creating Node.js-based Model Context Protocol servers.
 *
 * This template provides a foundation for building MCP servers that can
 * integrate with external services like email, social media, and business
 * applications for the Digital FTE system.
 */

import { Server } from '@modelcontextprotocol/sdk';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/transport';
import { z } from 'zod';
import { spawn } from 'child_process';
import fs from 'fs/promises';
import path from 'path';
import { fileURLToPath } from 'url';

// Get current directory
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Configure logging
const logLevel = process.env.LOG_LEVEL || 'info';
const logger = {
  info: (...args) => logLevel !== 'error' && console.log('[INFO]', ...args),
  warn: (...args) => logLevel !== 'error' && console.log('[WARN]', ...args),
  error: (...args) => console.log('[ERROR]', ...args)
};

class RateLimiter {
  constructor(requestsPerMinute = 60) {
    this.requestsPerMinute = requestsPerMinute;
    this.requests = new Map();
  }

  async isAllowed(key) {
    const now = Date.now();
    const minuteAgo = now - 60000; // 1 minute in milliseconds

    if (!this.requests.has(key)) {
      this.requests.set(key, []);
    }

    // Remove requests older than 1 minute
    const recentRequests = this.requests.get(key).filter(time => time > minuteAgo);
    this.requests.set(key, recentRequests);

    // Check if under limit
    if (recentRequests.length < this.requestsPerMinute) {
      recentRequests.push(now);
      this.requests.set(key, recentRequests);
      return true;
    }

    return false;
  }

  async getWaitTime(key) {
    if (!this.requests.has(key)) {
      return 0;
    }

    const recentRequests = this.requests.get(key);
    if (recentRequests.length === 0) {
      return 0;
    }

    // Find when the oldest request was made and when we can make a new one
    const oldestRequest = recentRequests[0];
    const earliestNewRequest = oldestRequest + 60000; // Add minute to oldest
    const now = Date.now();

    return Math.max(0, Math.ceil((earliestNewRequest - now) / 1000)); // Return seconds
  }
}

class SafetyManager {
  constructor() {
    this.dryRun = process.env.DRY_RUN === 'true';
    this.approvalDir = process.env.VAULT_PATH ?
      path.join(process.env.VAULT_PATH, 'Pending_Approval') :
      './Pending_Approval';
    this.approvedDir = process.env.VAULT_PATH ?
      path.join(process.env.VAULT_PATH, 'Approved') :
      './Approved';
  }

  isDryRun() {
    return this.dryRun;
  }

  async requestApproval(operationId, toolName, params) {
    const approvalDirPath = this.approvalDir;
    await fs.mkdir(approvalDirPath, { recursive: true });

    const approvalFile = path.join(
      approvalDirPath,
      `APPROVAL_${Date.now()}_${operationId}.md`
    );

    const content = `---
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

    await fs.writeFile(approvalFile, content);
    return approvalFile;
  }

  async isApproved(operationId) {
    try {
      const approvedDirPath = this.approvedDir;
      if (!await this.dirExists(approvedDirPath)) {
        return false;
      }

      const files = await fs.readdir(approvedDirPath);
      return files.some(file => file.includes(operationId));
    } catch (error) {
      logger.warn('Could not check approval status:', error.message);
      return false;
    }
  }

  async dirExists(dirPath) {
    try {
      const stat = await fs.stat(dirPath);
      return stat.isDirectory();
    } catch (error) {
      return false;
    }
  }
}

class AuditLogger {
  constructor(logDir = './logs') {
    this.logDir = logDir;
    this.logFile = path.join(
      logDir,
      `mcp_audit_${new Date().toISOString().split('T')[0]}.log`
    );
    fs.mkdir(logDir, { recursive: true }).catch(() => {});
  }

  async logAction(action, params, result) {
    const logEntry = {
      timestamp: new Date().toISOString(),
      action,
      params: this._sanitizeParams(params),
      result,
      server: process.env.SERVER_NAME || 'node-mcp-template'
    };

    try {
      await fs.appendFile(this.logFile, JSON.stringify(logEntry) + '\n', 'utf8');
    } catch (error) {
      logger.error('Failed to write audit log:', error.message);
    }
  }

  _sanitizeParams(params) {
    const sanitized = { ...params };
    const sensitiveKeys = ['password', 'token', 'key', 'secret', 'authorization'];

    sensitiveKeys.forEach(key => {
      if (sanitized[key]) {
        sanitized[key] = '[REDACTED]';
      }
    });

    return sanitized;
  }
}

class MCPServerTemplate {
  constructor() {
    this.server = new Server({
      name: process.env.SERVER_NAME || 'atlas-generic-mcp',
      version: '1.0.0'
    });

    this.rateLimiter = new RateLimiter(
      parseInt(process.env.RATE_LIMIT_PER_MINUTE || '60')
    );
    this.safetyManager = new SafetyManager();
    this.auditLogger = new AuditLogger();
    this.tools = {};
  }

  async initialize() {
    this._registerTools();
    this._setupHandlers();
  }

  _registerTools() {
    // Example: Echo tool
    const EchoSchema = z.object({
      message: z.string().describe("Message to echo back")
    });

    this.tools.echo = {
      schema: EchoSchema,
      handler: async (params) => {
        return { echoed: params.message, timestamp: new Date().toISOString() };
      }
    };

    // Example: Email draft tool
    const DraftEmailSchema = z.object({
      to: z.string().email().describe("Recipient email address"),
      subject: z.string().max(998).describe("Email subject"),
      body: z.string().describe("Email body content"),
      cc: z.array(z.string().email()).optional().default([]).describe("CC recipients"),
      bcc: z.array(z.string().email()).optional().default([]).describe("BCC recipients")
    });

    this.tools.draft_email = {
      schema: DraftEmailSchema,
      handler: async (params) => {
        // Check rate limit
        const rateKey = `email:${params.to}`;
        if (!(await this.rateLimiter.isAllowed(rateKey))) {
          const waitTime = await this.rateLimiter.getWaitTime(rateKey);
          throw new Error(`Rate limit exceeded. Please wait ${waitTime} seconds.`);
        }

        let result;
        if (this.safetyManager.isDryRun()) {
          result = {
            status: 'simulated',
            message: `Would draft email to ${params.to}`,
            draft_id: `sim_${Date.now()}`
          };
        } else {
          // Actual implementation would go here
          result = {
            status: 'drafted',
            draft_id: `draft_${Date.now()}`,
            preview_url: 'https://example.com/preview'
          };
        }

        // Log the action
        await this.auditLogger.logAction('draft_email', params, result);

        return result;
      }
    };

    // Example: High-risk operation that requires approval
    const SendEmailSchema = z.object({
      to: z.string().email().describe("Recipient email address"),
      subject: z.string().max(998).describe("Email subject"),
      body: z.string().describe("Email body content")
    });

    this.tools.send_email = {
      schema: SendEmailSchema,
      handler: async (params) => {
        const operationId = `send_${Date.now()}`;

        if (this.safetyManager.isDryRun()) {
          const result = {
            status: 'simulated',
            message: `Would send email to ${params.to}`,
            operation_id: operationId
          };

          await this.auditLogger.logAction('send_email', params, result);
          return result;
        } else {
          // Create approval request
          const approvalFile = await this.safetyManager.requestApproval(
            operationId,
            'send_email',
            params
          );

          const result = {
            status: 'approval_required',
            operation_id: operationId,
            approval_file: approvalFile
          };

          await this.auditLogger.logAction('send_email', params, result);
          return result;
        }
      }
    };
  }

  _setupHandlers() {
    this.server.setRequestHandler('tools/list', async () => {
      const tools = Object.keys(this.tools).map(name => ({
        name: name,
        description: this.tools[name].description || `Tool for ${name}`,
        inputSchema: this.tools[name].schema._def,
      }));

      return {
        result: { tools }
      };
    });

    this.server.setRequestHandler('tools/call', async (request) => {
      const { name, arguments: args } = request.params;

      if (!this.tools[name]) {
        return {
          isError: true,
          content: { type: 'error', message: `Unknown tool: ${name}` }
        };
      }

      try {
        // Validate parameters
        const validatedArgs = this.tools[name].schema.parse(args);

        // Call the handler
        const result = await this.tools[name].handler(validatedArgs);

        return {
          isError: false,
          content: { type: 'result', result }
        };
      } catch (error) {
        if (error instanceof z.ZodError) {
          return {
            isError: true,
            content: {
              type: 'error',
              message: `Validation error: ${error.errors.map(e => e.message).join(', ')}`
            }
          };
        }

        return {
          isError: true,
          content: { type: 'error', message: error.message }
        };
      }
    });
  }

  async run() {
    await this.initialize();
    logger.info(`Starting MCP server: ${this.server.options.name}`);

    try {
      const transport = new StdioServerTransport();
      await this.server.connect(transport);
      logger.info('MCP server connected and ready');
    } catch (error) {
      logger.error('Server error:', error);
      process.exit(1);
    }
  }
}

// Main execution
async function main() {
  const server = new MCPServerTemplate();

  try {
    await server.run();
  } catch (error) {
    logger.error('Server failed to start:', error);
    process.exit(1);
  }
}

// Handle graceful shutdown
process.on('SIGINT', () => {
  logger.info('Received SIGINT, shutting down...');
  process.exit(0);
});

process.on('SIGTERM', () => {
  logger.info('Received SIGTERM, shutting down...');
  process.exit(0);
});

// Run the server
if (process.argv[1] === __filename) {
  main().catch(error => {
    logger.error('Unhandled error:', error);
    process.exit(1);
  });
}

export { MCPServerTemplate, RateLimiter, SafetyManager, AuditLogger };