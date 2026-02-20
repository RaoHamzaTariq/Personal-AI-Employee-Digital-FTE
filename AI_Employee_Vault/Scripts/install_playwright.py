"""
Script to install Playwright browsers for WhatsApp and LinkedIn watchers
"""
import subprocess
import sys

def install_playwright_browsers():
    """Install required browsers for Playwright"""
    print("Installing Playwright browsers...")

    try:
        # Install Playwright browsers
        result = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"],
                                capture_output=True, text=True, check=True)
        print("Playwright Chromium browser installed successfully!")
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error installing Playwright browsers: {e}")
        print(f"Error output: {e.stderr}")
    except Exception as e:
        print(f"Error running Playwright install: {e}")
        # Try alternative installation
        try:
            import playwright
            print("Playwright is installed, running installation via API...")
            playwright.sync_api.sync_playwright().start()
        except Exception as e2:
            print(f"Could not install Playwright browsers: {e2}")
            print("Please install manually with: 'playwright install chromium'")

if __name__ == "__main__":
    install_playwright_browsers()