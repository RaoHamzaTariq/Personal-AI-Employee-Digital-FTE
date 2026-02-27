import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

class ContactManager:
    """
    Manages contact classification and automation permissions.
    """
    def __init__(self, vault_path: Path):
        self.config_path = vault_path / "Config" / "whatsapp_contacts.json"
        self.contacts = self._load_contacts()

    def _load_contacts(self) -> Dict[str, List[Dict[str, Any]]]:
        if self.config_path.exists():
            try:
                return json.loads(self.config_path.read_text())
            except Exception as e:
                logger.error(f"Failed to load contacts: {e}")
        return {"business": [], "personal": []}

    def classify_contact(self, name_or_phone: str) -> str:
        """Return 'business', 'personal', or 'unknown'."""
        for contact in self.contacts.get("business", []):
            if contact.get("name") == name_or_phone or contact.get("phone") == name_or_phone:
                return "business"
                
        for contact in self.contacts.get("personal", []):
            if contact.get("name") == name_or_phone or contact.get("phone") == name_or_phone:
                return "personal"
                
        return "unknown"

    def can_auto_reply(self, name_or_phone: str) -> bool:
        """Only verified business contacts with auto_reply=True are allowed."""
        for contact in self.contacts.get("business", []):
            if (contact.get("name") == name_or_phone or contact.get("phone") == name_or_phone):
                return contact.get("auto_reply", False)
        return False

    def get_contact_info(self, name_or_phone: str) -> Optional[Dict[str, Any]]:
        combined = self.contacts.get("business", []) + self.contacts.get("personal", [])
        for contact in combined:
            if contact.get("name") == name_or_phone or contact.get("phone") == name_or_phone:
                return contact
        return None
