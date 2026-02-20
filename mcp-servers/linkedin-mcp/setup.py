#!/usr/bin/env python3
"""
Setup script for LinkedIn MCP Server
"""

import os
import sys
from pathlib import Path

def setup():
    """Setup the LinkedIn MCP Server environment"""
    print("Setting up LinkedIn MCP Server...")

    # Get vault path from environment or use default
    vault_path = os.getenv("VAULT_PATH", "./AI_Employee_Vault")
    print(f"Using vault path: {vault_path}")

    # Create required directories
    paths_to_create = [
        f"{vault_path}/Config",
        f"{vault_path}/Approved/LinkedIn",
        f"{vault_path}/Pending_Approval/LinkedIn",
        f"{vault_path}/Done",
        f"{vault_path}/Logs"
    ]

    for path in paths_to_create:
        Path(path).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {path}")

    # Create a sample Business_Goals.md if it doesn't exist
    business_goals_path = f"{vault_path}/Business_Goals.md"
    if not os.path.exists(business_goals_path):
        with open(business_goals_path, 'w') as f:
            f.write("# Business Goals\n\n")
            f.write("- Increase thought leadership in AI/automation\n")
            f.write("- Generate qualified leads\n")
            f.write("- Build professional network\n")
            f.write("- Share industry insights\n\n")
            f.write("## Content Themes\n\n")
            f.write("- AI implementation strategies\n")
            f.write("- Automation best practices\n")
            f.write("- Business efficiency improvements\n")
    print(f"✓ Created sample Business_Goals.md: {business_goals_path}")

    # Create a sample .env file
    env_content = """# LinkedIn MCP Server Configuration
# Set your LinkedIn credentials
LINKEDIN_USERNAME=your_linkedin_email@example.com
LINKEDIN_PASSWORD=your_linkedin_password

# Path to the AI Employee Vault
VAULT_PATH=./AI_Employee_Vault

# Development mode (set to true to simulate actions instead of performing them)
DEV_MODE=false

# Logging level
LOG_LEVEL=INFO
"""

    if not os.path.exists(".env"):
        with open(".env", 'w') as f:
            f.write(env_content)
        print("✓ Created sample .env file")
    else:
        print("! .env file already exists, skipping creation")

    # Create session directory
    session_dir = f"{vault_path}/Config/linkedin_session"
    Path(session_dir).mkdir(parents=True, exist_ok=True)
    print(f"✓ Created LinkedIn session directory: {session_dir}")

    print("\nLinkedIn MCP Server setup completed!")
    print("\nNext steps:")
    print("1. Update .env file with your LinkedIn credentials")
    print("2. Install dependencies: pip install -r requirements.txt")
    print("3. Install Playwright browser: playwright install chromium")
    print("4. Run the server: python server.py")

if __name__ == "__main__":
    setup()