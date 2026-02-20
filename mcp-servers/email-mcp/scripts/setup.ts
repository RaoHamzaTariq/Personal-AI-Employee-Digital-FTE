#!/usr/bin/env tsx

import * as fs from 'fs/promises';
import * as path from 'path';

async function setup() {
  console.log('Setting up Email MCP Server configuration...');

  // Create required directories in the vault
  const vaultPath = process.env.VAULT_PATH || './AI_Employee_Vault';
  const configPath = path.join(vaultPath, 'Config');
  const approvedEmailPath = path.join(vaultPath, 'Approved', 'Email');

  try {
    // Create Config directory
    await fs.mkdir(configPath, { recursive: true });
    console.log(`✓ Created Config directory at: ${configPath}`);

    // Create Approved/Email directory
    await fs.mkdir(approvedEmailPath, { recursive: true });
    console.log(`✓ Created Approved/Email directory at: ${approvedEmailPath}`);

    // Create a sample .env file if it doesn't exist
    const envPath = path.join(__dirname, '..', '.env');
    try {
      await fs.access(envPath);
      console.log('! .env file already exists, skipping creation');
    } catch {
      const envContent = `# Email MCP Server Configuration
VAULT_PATH=${vaultPath}
GMAIL_CREDENTIALS=\${VAULT_PATH}/Config/gmail_credentials.json
DEV_MODE=true
LOG_LEVEL=INFO
EMAILS_PER_HOUR=10
EMAILS_PER_DAY=50
`;
      await fs.writeFile(envPath, envContent);
      console.log(`✓ Created .env file at: ${envPath}`);
    }

    // Create a sample credentials placeholder if it doesn't exist
    const credsPath = path.join(configPath, 'gmail_credentials.json');
    try {
      await fs.access(credsPath);
      console.log('! Gmail credentials file already exists, skipping creation');
    } catch {
      const credsContent = `{
  "installed": {
    "client_id": "YOUR_CLIENT_ID",
    "project_id": "YOUR_PROJECT_ID",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_secret": "YOUR_CLIENT_SECRET",
    "redirect_uris": ["urn:ietf:wg:oauth:2.0:oob", "http://localhost"]
  }
}`;
      await fs.writeFile(credsPath, credsContent);
      console.log(`✓ Created gmail_credentials.json template at: ${credsPath}`);
      console.log('! Remember to replace the placeholder values with your actual credentials');
    }

    console.log('\nSetup completed successfully!');
    console.log('\nNext steps:');
    console.log('1. Add your Gmail OAuth credentials to the generated template');
    console.log('2. Run `npm run auth` to authenticate with Gmail');
    console.log('3. Run `npm run build` to compile the server');
    console.log('4. Run `npm start` to start the Email MCP Server');
  } catch (error) {
    console.error('Setup failed:', error);
    process.exit(1);
  }
}

if (require.main === module) {
  setup();
}

export { setup };