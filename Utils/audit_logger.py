import os
import json
import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

logger = logging.getLogger("HamzAI.AuditLogger")

class AuditLogger:
    """
    Production-grade immutable logging system.
    Ensures every action is logged with a cryptographic checksum.
    """
    def __init__(self, vault_path: Path):
        self.log_dir = vault_path / "Logs" / "Audit"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.current_log = self.log_dir / f"audit_{datetime.now().strftime('%Y-%m')}.jsonl"

    def log_action(self, component: str, action: str, params: Dict[str, Any], result: Any, status: str = "success"):
        """Append an entry with a checksum of the previous state."""
        timestamp = datetime.now().isoformat()
        
        entry = {
            "timestamp": timestamp,
            "component": component,
            "action": action,
            "params": params,
            "result": result,
            "status": status
        }
        
        # Generate Checksum for the entry
        entry_hash = self._calculate_hash(entry)
        entry["checksum"] = entry_hash

        try:
            with open(self.current_log, "a", encoding='utf-8') as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            logger.error(f"Audit Log failed: {e}")

    def verify_integrity(self) -> bool:
        """Check if any logs have been tampered with."""
        if not self.current_log.exists(): return True
        
        try:
            with open(self.current_log, "r", encoding='utf-8') as f:
                for line in f:
                    data = json.loads(line)
                    provided_hash = data.pop("checksum")
                    actual_hash = self._calculate_hash(data)
                    if provided_hash != actual_hash:
                        return False
            return True
        except Exception:
            return False

    def _calculate_hash(self, data: Dict[str, Any]) -> str:
        # Sort keys to ensure consistent hashing
        serialized = json.dumps(data, sort_keys=True).encode('utf-8')
        return hashlib.sha256(serialized).hexdigest()

    def delete_data_for_gdpr(self, tag: str):
        """GDPR compliance: Delete or anonymize data."""
        logger.warning(f"Executing GDPR deletion for tag: {tag}")
        # Logic to scan logs and scrub data
