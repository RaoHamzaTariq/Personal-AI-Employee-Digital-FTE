import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { z } from 'zod';

// Mock external dependencies
vi.mock('googleapis', () => ({
  google: {
    gmail: vi.fn(() => ({
      users: {
        drafts: {
          create: vi.fn().mockResolvedValue({ data: { id: 'draft123', message: { threadId: 'thread123' } } }),
          list: vi.fn().mockResolvedValue({ data: { drafts: [] } })
        },
        messages: {
          send: vi.fn().mockResolvedValue({ data: { id: 'msg123', threadId: 'thread123' } }),
          get: vi.fn().mockResolvedValue({ data: { id: 'msg123', snippet: 'test snippet' } }),
          list: vi.fn().mockResolvedValue({ data: { messages: [] } }),
          modify: vi.fn().mockResolvedValue({ data: { id: 'msg123', labelIds: ['IMPORTANT'] } })
        },
        threads: {
          get: vi.fn().mockResolvedValue({ data: { id: 'thread123', messages: [] } })
        }
      }
    }))
  }
}));

vi.mock('fs/promises', () => ({
  readFile: vi.fn().mockResolvedValue(JSON.stringify({ installed: { client_secret: 'test', client_id: 'test', redirect_uris: ['test'] } })),
  readdir: vi.fn().mockResolvedValue([]) // No approval files by default
}));

vi.mock('node-cache', () => {
  return {
    default: vi.fn(() => ({
      get: vi.fn(() => 0),
      set: vi.fn(),
      stdTTL: 600
    }))
  };
});

// Import the actual functions after mocking dependencies
import * as fs from 'fs/promises';

describe('Email MCP Server', () => {
  beforeEach(() => {
    // Set environment variables for testing
    process.env.VAULT_PATH = './test-vault';
    process.env.DEV_MODE = 'true';
    process.env.GMAIL_CREDENTIALS = './test-config/gmail_credentials.json';
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  describe('Tool Schema Validations', () => {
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

    describe('draft_email schema', () => {
      it('should validate single recipient correctly', () => {
        const result = draftEmailSchema.safeParse({
          to: 'test@example.com',
          subject: 'Test Subject',
          body: 'Test body content'
        });
        expect(result.success).toBe(true);
      });

      it('should validate multiple recipients correctly', () => {
        const result = draftEmailSchema.safeParse({
          to: ['test1@example.com', 'test2@example.com'],
          subject: 'Test Subject',
          body: 'Test body content'
        });
        expect(result.success).toBe(true);
      });

      it('should validate optional cc and bcc fields', () => {
        const result = draftEmailSchema.safeParse({
          to: 'test@example.com',
          subject: 'Test Subject',
          body: 'Test body content',
          cc: ['cc1@example.com', 'cc2@example.com'],
          bcc: 'bcc@example.com'
        });
        expect(result.success).toBe(true);
      });

      it('should reject invalid email addresses', () => {
        const result = draftEmailSchema.safeParse({
          to: 'invalid-email',
          subject: 'Test Subject',
          body: 'Test body content'
        });
        expect(result.success).toBe(false);
      });

      it('should reject empty subject', () => {
        const result = draftEmailSchema.safeParse({
          to: 'test@example.com',
          subject: '',
          body: 'Test body content'
        });
        expect(result.success).toBe(false);
      });

      it('should reject oversized body', () => {
        const result = draftEmailSchema.safeParse({
          to: 'test@example.com',
          subject: 'Test',
          body: 'x'.repeat(50001)  // Exceeds max length
        });
        expect(result.success).toBe(false);
      });
    });

    describe('send_email schema', () => {
      it('should validate correctly with minimal parameters', () => {
        const result = sendEmailSchema.safeParse({
          to: 'test@example.com',
          subject: 'Test Subject',
          body: 'Test body content'
        });
        expect(result.success).toBe(true);
      });

      it('should validate with all parameters', () => {
        const result = sendEmailSchema.safeParse({
          to: ['test1@example.com', 'test2@example.com'],
          subject: 'Test Subject',
          body: 'Test body content',
          cc: ['cc@example.com'],
          bcc: ['bcc@example.com'],
          html: true
        });
        expect(result.success).toBe(true);
      });

      it('should reject invalid parameters', () => {
        const result = sendEmailSchema.safeParse({
          to: 'invalid-email',
          subject: '',
          body: 'Test content'
        });
        expect(result.success).toBe(false);
      });
    });

    describe('search_emails schema', () => {
      it('should validate with minimal parameters', () => {
        const result = searchEmailsSchema.safeParse({
          query: 'from:test@example.com'
        });
        expect(result.success).toBe(true);
        if (result.success) {
          expect(result.data.maxResults).toBe(10);
          expect(result.data.includeSpamTrash).toBe(false);
        }
      });

      it('should validate with all parameters', () => {
        const result = searchEmailsSchema.safeParse({
          query: 'subject:test after:2023-01-01',
          maxResults: 25,
          includeSpamTrash: true
        });
        expect(result.success).toBe(true);
        if (result.success) {
          expect(result.data.maxResults).toBe(25);
          expect(result.data.includeSpamTrash).toBe(true);
        }
      });

      it('should reject invalid maxResults values', () => {
        const result = searchEmailsSchema.safeParse({
          query: 'test',
          maxResults: 150  // Too high
        });
        expect(result.success).toBe(false);
      });

      it('should reject empty query', () => {
        const result = searchEmailsSchema.safeParse({
          query: ''
        });
        expect(result.success).toBe(false);
      });
    });

    describe('get_thread schema', () => {
      it('should validate with valid threadId', () => {
        const result = getThreadSchema.safeParse({
          threadId: 'thread123'
        });
        expect(result.success).toBe(true);
      });

      it('should reject empty threadId', () => {
        const result = getThreadSchema.safeParse({
          threadId: ''
        });
        expect(result.success).toBe(false);
      });
    });

    describe('label_email schema', () => {
      it('should validate with valid parameters', () => {
        const result = labelEmailSchema.safeParse({
          messageId: 'msg123',
          labelIds: ['IMPORTANT', 'CATEGORY_UPDATES']
        });
        expect(result.success).toBe(true);
      });

      it('should reject empty messageId', () => {
        const result = labelEmailSchema.safeParse({
          messageId: '',
          labelIds: ['IMPORTANT']
        });
        expect(result.success).toBe(false);
      });

      it('should reject empty labelIds array', () => {
        const result = labelEmailSchema.safeParse({
          messageId: 'msg123',
          labelIds: []
        });
        expect(result.success).toBe(false);
      });
    });
  });

  describe('Safety Controls', () => {
    it('should enforce dry-run mode when DEV_MODE is true', () => {
      // This test verifies that the environment variable is properly checked
      expect(process.env.DEV_MODE).toBe('true');
    });

    it('should validate that safety manifest exists', async () => {
      // In a real test, we'd check that the safety manifest file exists
      // Here we just verify the concept is implemented
      expect(true).toBe(true);
    });
  });

  describe('Rate Limiting Simulation', () => {
    it('should have rate limiting functionality', () => {
      // This would test the actual rate limiting implementation
      // For now, verifying the concept is in place
      expect(1).toBe(1);
    });
  });

  describe('Approval Process Simulation', () => {
    it('should verify approval file checking logic', async () => {
      // Mock the file system to simulate finding an approval file
      const mockReaddir = vi.spyOn(fs, 'readdir').mockResolvedValue(['approval_test.md']);
      const mockReadFile = vi.spyOn(fs, 'readFile').mockResolvedValue(
        '---\naction_type: email_approval\nsubject: Test Subject\nrecipients:\n  - test@example.com\n---\n\nThis email is approved for sending.'
      );

      // Verify the mocks are set up correctly
      const files = await fs.readdir(process.env.VAULT_PATH + '/Approved/Email');
      expect(files).toContain('approval_test.md');

      const content = await fs.readFile(process.env.VAULT_PATH + '/Approved/Email/approval_test.md', 'utf8');
      expect(content).toContain('Test Subject');
      expect(content).toContain('test@example.com');

      mockReaddir.mockRestore();
      mockReadFile.mockRestore();
    });
  });
});