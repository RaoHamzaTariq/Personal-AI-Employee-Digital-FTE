import sys
import os
from pathlib import Path

# Add project root to sys.path
root = Path(__file__).parent.parent
sys.path.append(str(root))

from Watchers.whatsapp_watcher import WhatsAppWatcher

def test_whatsapp_logic():
    print("🧪 Testing WhatsApp Automation Logic...")
    watcher = WhatsAppWatcher()
    
    # Test 1: Sentiment Analysis
    print("\n[Test 1] Sentiment Analysis")
    low_risk = "Hello, I have a question about pricing."
    high_risk = "I am very angry about the delayed invoice!!!!"
    
    print(f"  - Low risk check: {watcher.analyze_sentiment(low_risk)}")
    assert watcher.analyze_sentiment(low_risk) == "low_risk"
    print(f"  - High risk check: {watcher.analyze_sentiment(high_risk)}")
    assert watcher.analyze_sentiment(high_risk) == "high_risk"

    # Test 2: Business Hours
    print("\n[Test 2] Business Hours")
    print(f"  - Is Business Hours (Local): {watcher.is_business_hours()}")

    # Test 3: Reply Generation
    print("\n[Test 3] Reply Generation")
    pricing_reply = watcher.generate_reply("Test Chat", "What is your pricing?")
    hours_reply = watcher.generate_reply("Test Chat", "What are your hours?")
    
    print(f"  - Pricing reply: {pricing_reply}")
    assert "standard rate" in pricing_reply
    print(f"  - Hours reply: {hours_reply}")
    assert "9 AM to 6 PM" in hours_reply

    print("\n✅ WhatsApp logic verification passed!")

if __name__ == "__main__":
    test_whatsapp_logic()
