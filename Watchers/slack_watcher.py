import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from Core.config import Config
from .base_watcher import BaseWatcher

class SlackWatcher(BaseWatcher):
    """
    Slack Sentinel for HamzAI (Gold Tier).
    Monitors team communication channels for urgent triggers.
    """
    def __init__(self):
        super().__init__(name="slack", interval=60)
        self.channels = ["#general", "#ops", "#finance"]

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Simulated Slack monitoring."""
        detected_items = []
        
        # Simulate an urgent mention in #ops
        slack_msg = {
            "channel": "#ops",
            "user": "OpsManager",
            "text": "Hey @HamzAI, we have a server alert on node-04. Check logs?",
            "timestamp": datetime.now().isoformat()
        }
        
        item_id = hashlib.md5(f"slack_{slack_msg['channel']}_{slack_msg['timestamp']}".encode()).hexdigest()[:10]
        
        if item_id not in self.state["processed_ids"]:
            detected_items.append({
                "id": f"SLK_{item_id}",
                "subject": f"Slack mention in {slack_msg['channel']}",
                "snippet": slack_msg['text'],
                "metadata": {
                    "source": "slack",
                    "channel": slack_msg['channel'],
                    "user": slack_msg['user'],
                    "timestamp": slack_msg['timestamp']
                }
            })
            
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"SLACK_{item['metadata']['channel'].strip('#')}_{timestamp}.md"
        
        target_path = Config.NEEDS_ACTION / "Business" / filename

        content = f"""---
action_id: "{item['id']}"
source: "slack_watcher"
channel: "{item['metadata']['channel']}"
user: "{item['metadata']['user']}"
timestamp: "{item['metadata']['timestamp']}"
status: "pending"
---

# Slack Trigger: {item['metadata']['channel']} from {item['metadata']['user']}

**Message:** {item['snippet']}

## Suggested Actions
1. [ ] Acknowledge message in Slack
2. [ ] Investigate node-04 logs (if applicable)
3. [ ] Provide status update to @{item['metadata']['user']}
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

if __name__ == "__main__":
    SlackWatcher().run()
