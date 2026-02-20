#!/usr/bin/env tsx

import * as child_process from 'child_process';
import * as path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

console.log('Building Email MCP Server...');

// Run TypeScript compilation
const buildProcess = child_process.spawn('npx', ['tsc'], {
  cwd: path.join(__dirname, '..'),
  stdio: 'inherit'
});

buildProcess.on('close', (code) => {
  if (code === 0) {
    console.log('Build completed successfully!');
  } else {
    console.error(`Build failed with code ${code}`);
    process.exit(code);
  }
});