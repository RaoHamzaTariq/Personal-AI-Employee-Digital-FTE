import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from Core.config import Config
from .base_watcher import BaseWatcher

class BankingSentinel(BaseWatcher):
    """
    Banking Sentinel for HamzAI (Gold Tier).
    Monitors CSV drops or simulated APIs for new transactions.
    """
    def __init__(self):
        super().__init__(name="banking", interval=3600) # Check hourly

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Simulated Banking monitoring (CSV Drop)."""
        detected_items = []
        
        # Simulate a bank CSV drop with a subscription charge
        # In real case, this would scan a /Drops folder for new CSV files
        transactions = [
            {"date": "2026-02-25", "desc": "Netflix.com Subscription", "amount": -15.99, "id": "tx_001"},
            {"date": "2026-02-25", "desc": "REVENUE: Client A Invoice #1234", "amount": 1500.00, "id": "tx_002"},
            {"date": "2026-02-25", "desc": "Notion.so Team Plan", "amount": -24.00, "id": "tx_003"}
        ]
        
        for tx in transactions:
            item_id = hashlib.md5(f"bank_{tx['id']}".encode()).hexdigest()[:10]
            if item_id not in self.state["processed_ids"]:
                detected_items.append({
                    "id": f"BNK_{item_id}",
                    "subject": f"New Transaction: {tx['desc']}",
                    "snippet": f"{tx['date']} | {tx['desc']} | ${tx['amount']}",
                    "metadata": {
                        "source": "banking",
                        "transaction": tx
                    }
                })
                
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"BANK_TX_{item['id']}_{timestamp}.md"
        
        domain = "Business" if item['metadata']['transaction']['amount'] > 0 else "Personal"
        # If it's a software sub, it's business
        if "notion" in item['metadata']['transaction']['desc'].lower():
            domain = "Business"
            
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "banking_sentinel"
amount: {item['metadata']['transaction']['amount']}
desc: "{item['metadata']['transaction']['desc']}"
status: "pending"
---

# 🏦 New Banking Transaction Detected

**Details:** {item['snippet']}

## Suggested Actions
1. [ ] If revenue, reconcile with Odoo Invoice #1234
2. [ ] If expense, check utilization (Subscription Audit)
3. [ ] Categorize for Q1 Tax Prep
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

if __name__ == "__main__":
    BankingSentinel().run()
