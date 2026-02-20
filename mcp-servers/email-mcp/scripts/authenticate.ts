#!/usr/bin/env tsx

import { google, Auth } from 'googleapis';
import * as fs from 'fs/promises';
import * as path from 'path';
import * as os from 'os';

// Configuration
const CREDENTIALS_PATH = process.env.GMAIL_CREDENTIALS || './AI_Employee_Vault/Config/gmail_credentials.json';
const TOKEN_PATH = path.join(path.dirname(CREDENTIALS_PATH), 'gmail_token.json');

async function authenticate() {
  console.log('Setting up Gmail authentication for Email MCP Server...');

  try {
    // Read credentials file
    const credentials = JSON.parse(await fs.readFile(CREDENTIALS_PATH, 'utf8'));
    const { client_secret, client_id, redirect_uris } = credentials.installed;

    // Create OAuth2 client
    const oAuth2Client = new google.auth.OAuth2(
      client_id,
      client_secret,
      redirect_uris[0]
    );

    // Generate authentication URL
    const authUrl = oAuth2Client.generateAuthUrl({
      access_type: 'offline',
      scope: [
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.modify'
      ],
    });

    console.log('Authorization URL:');
    console.log(authUrl);
    console.log('\nPlease visit this URL to authorize the application.');
    console.log('After authorizing, paste the authorization code below:\n');

    // Read the authorization code from stdin
    process.stdin.setEncoding('utf8');
    process.stdin.resume();

    for await (const code of process.stdin) {
      const tokens = await oAuth2Client.getToken(code.trim());
      oAuth2Client.setCredentials(tokens);

      // Save the token to disk
      await fs.writeFile(TOKEN_PATH, JSON.stringify(tokens, null, 2));
      console.log(`\nToken saved to ${TOKEN_PATH}`);
      console.log('Authentication completed successfully!');
      break;
    }
  } catch (error) {
    console.error('Authentication failed:', error);
    process.exit(1);
  }
}

if (require.main === module) {
  authenticate();
}

export { authenticate };