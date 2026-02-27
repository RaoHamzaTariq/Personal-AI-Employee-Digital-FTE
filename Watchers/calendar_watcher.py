import time
import hashlib
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timedelta

from Core.config import Config
from .base_watcher import BaseWatcher

class CalendarWatcher(BaseWatcher):
    """
    Calendar Sentinel for HamzAI (Gold Tier).
    Monitors Google/Outlook calendars for upcoming meetings and conflicts.
    """
    def __init__(self):
        super().__init__(name="calendar", interval=300) # Check every 5 mins

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Simulated Calendar monitoring."""
        detected_items = []
        
        # Simulate a meeting conflict
        # Personal Event: Doctor Appointment today at 2 PM
        # Business Event: Budget Review today at 2 PM
        now = datetime.now()
        
        events = [
            {
                "title": "Budget Review",
                "start": (now + timedelta(hours=2)).isoformat(),
                "type": "business",
                "location": "Zoom"
            },
            {
                "title": "Personal Doctor Appointment",
                "start": (now + timedelta(hours=2, minutes=15)).isoformat(),
                "type": "personal",
                "location": "City Clinic"
            }
        ]
        
        # Rule: Detect overlaps
        # For simplicity, we just trigger an "Audit" file if a conflict is seen
        conflict_id = hashlib.md5(f"calendar_conflict_{now.date()}".encode()).hexdigest()[:10]
        
        if conflict_id not in self.state["processed_ids"]:
            detected_items.append({
                "id": f"CAL_{conflict_id}",
                "subject": "Schedule Conflict Detected",
                "snippet": f"Overlap between '{events[0]['title']}' and '{events[1]['title']}'",
                "metadata": {
                    "source": "calendar",
                    "events": events
                }
            })
            
        return detected_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"CONFLICT_{timestamp}.md"
        
        # Conflicts are Shared domain (Intelligence)
        target_path = Config.NEEDS_ACTION / "Business" / filename

        content = f"""---
action_id: "{item['id']}"
source: "calendar_watcher"
type: "conflict"
status: "pending"
---

# ⚠️ schedule Conflict Detected

**Conflict:** {item['snippet']}

## Details
- **Business:** {item['metadata']['events'][0]['title']} at {item['metadata']['events'][0]['start']}
- **Personal:** {item['metadata']['events'][1]['title']} at {item['metadata']['events'][1]['start']}

## Suggested Actions
1. [ ] Check if 'Budget Review' can be moved to 4 PM
2. [ ] Notify Doc clinic about 15-min delay
3. [ ] Update Unified Dashboard with conflict status
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

if __name__ == "__main__":
    CalendarWatcher().run()
