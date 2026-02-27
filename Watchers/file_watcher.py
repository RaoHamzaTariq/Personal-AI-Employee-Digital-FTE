"""
HamzAI File Sentinel
Standardized file system watcher for HamzAI.
Watches the Inbox folder for new files and emits detection events.
"""

import time
import os
from pathlib import Path
from typing import List, Dict, Any

from Core.config import Config
from .base_watcher import BaseWatcher

class FileWatcher(BaseWatcher):
    """
    File Sentinel for HamzAI.
    Monitors a directory for new files and emits detection events.
    """
    def __init__(self):
        super().__init__(name="file", interval=Config.CHECK_INTERVAL_FILE)
        self.watch_dir = Config.INBOX
        self.watch_dir.mkdir(parents=True, exist_ok=True)

    def check_for_updates(self) -> List[Dict[str, Any]]:
        """Scan the watch directory for new files."""
        new_items = []
        try:
            # List all files in the watch directory
            files = [f for f in self.watch_dir.iterdir() if f.is_file()]
            
            for file_path in files:
                # Use filename + size as a simple ID
                file_id = f"{file_path.name}_{file_path.stat().st_size}"
                
                if file_id not in self.state["processed_ids"]:
                    self.logger.info(f"New file detected: {file_path.name}")
                    new_items.append({
                        "id": file_id,
                        "subject": f"File: {file_path.name}",
                        "filename": file_path.name,
                        "full_path": str(file_path),
                        "metadata": {
                            "extension": file_path.suffix,
                            "size": file_path.stat().st_size,
                            "modified": file_path.stat().st_mtime
                        }
                    })
        except Exception as e:
            self.logger.error(f"Error scanning directory {self.watch_dir}: {e}")
            
        return new_items

    def create_action_file(self, item: Dict[str, Any]) -> Path:
        """Create an entry in Needs_Action for the new file."""
        filename = f"FILE_{int(time.time())}_{item['filename']}.md"
        
        if "receipt" in item['filename'].lower() or "expense" in item['filename'].lower():
            from Core.workflows import WorkflowManager
            wm = WorkflowManager(Config.VAULT_PATH)
            wm.trigger_expense_workflow(item['filename'], item['full_path'])
            domain = "Business"
            filename = f"WORKFLOW_Expense_{int(time.time())}.md"
        else:
            domain = "Business" if any(x in item['filename'].lower() for x in ['invoice', 'report', 'project', 'contract']) else "General"
            filename = f"FILE_{int(time.time())}_{item['filename']}.md"
            
        target_path = Config.NEEDS_ACTION / domain / filename

        content = f"""---
action_id: "{item['id']}"
source: "file"
filename: "{item['filename']}"
domain: "{domain.lower()}"
status: "pending"
---

# File Action: {item['filename']}

**Path:** {item['full_path']}
**Size:** {item['metadata']['size']} bytes
**Extension:** {item['metadata']['extension']}

## Recommended Next Steps
1. [ ] Analyze file content
2. [ ] Classify based on HamzAI Playbooks
3. [ ] Generate response or filing plan
"""
        target_path.write_text(content, encoding='utf-8')
        return target_path

if __name__ == "__main__":
    FileWatcher().run()
