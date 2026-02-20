"""
Setup script for Silver Tier watchers
Installs required dependencies and performs initial configuration
"""

import subprocess
import sys
import os
from pathlib import Path

def install_requirements():
    """Install the required Python packages"""
    print("Installing required packages...")

    # Change to the vault directory
    vault_path = Path(__file__).parent.parent
    os.chdir(vault_path)

    try:
        result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                             capture_output=True, text=True, check=True)
        print("Requirements installed successfully!")
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error installing requirements: {e}")
        print(f"Error output: {e.stderr}")

        # Try installing packages one by one
        print("Attempting to install packages individually...")
        requirements = [
            "watchdog",
            "python-dateutil",
            "pathlib",
            "google-api-python-client",
            "google-auth",
            "google-auth-oauthlib",
            "google-auth-httplib2",
            "playwright",
            "PyYAML",
            "requests",
            "beautifulsoup4",
            "selenium"
        ]

        for req in requirements:
            try:
                print(f"Installing {req}...")
                subprocess.run([sys.executable, "-m", "pip", "install", req],
                             capture_output=True, text=True, check=True)
                print(f"✓ {req} installed")
            except subprocess.CalledProcessError as e:
                print(f"✗ Failed to install {req}: {e}")

def install_playwright_browsers():
    """Install required browsers for Playwright"""
    print("\nInstalling Playwright browsers...")
    try:
        result = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"],
                                capture_output=True, text=True, check=True)
        print("Playwright Chromium browser installed successfully!")
    except subprocess.CalledProcessError as e:
        print(f"Error installing Playwright browsers: {e}")
        print("Please install manually with: 'playwright install chromium'")

def create_config_directories():
    """Create necessary configuration directories"""
    print("\nCreating configuration directories...")

    config_path = Path("Config")
    config_path.mkdir(exist_ok=True)

    # Create MCP_Servers directory
    mcp_path = config_path / "MCP_Servers"
    mcp_path.mkdir(exist_ok=True)

    # Create session directories for WhatsApp and LinkedIn
    session_path = config_path / "whatsapp_session"
    session_path.mkdir(parents=True, exist_ok=True)

    session_path = config_path / "linkedin_session"
    session_path.mkdir(parents=True, exist_ok=True)

    print("Configuration directories created.")

def validate_setup():
    """Validate the setup by importing key modules"""
    print("\nValidating setup...")

    try:
        import watchdog
        print("✓ watchdog imported successfully")
    except ImportError as e:
        print(f"✗ watchdog import failed: {e}")

    try:
        import googleapiclient
        print("✓ googleapiclient imported successfully")
    except ImportError as e:
        print(f"✗ googleapiclient import failed: {e}")

    try:
        import playwright
        print("✓ playwright imported successfully")
    except ImportError as e:
        print(f"✗ playwright import failed: {e}")

    try:
        import yaml
        print("✓ PyYAML imported successfully")
    except ImportError as e:
        print(f"✗ PyYAML import failed: {e}")

def main():
    """Main setup function"""
    print("=" * 60)
    print("🤖 Atlas Digital FTE - Silver Tier Watcher Setup")
    print("=" * 60)

    install_requirements()
    install_playwright_browsers()
    create_config_directories()
    validate_setup()

    print("\n" + "=" * 60)
    print("Setup completed!")
    print("\nTo start the watchers, run:")
    print("  python watcher_orchestrator.py")
    print("\nThe orchestrator will coordinate all four watchers:")
    print("  - File System Watcher (for file drops)")
    print("  - Gmail Watcher (for email monitoring)")
    print("  - WhatsApp Watcher (for message monitoring)")
    print("  - LinkedIn Watcher (for social media monitoring)")
    print("=" * 60)

if __name__ == "__main__":
    main()