"""
StructAI Context Engine
Manages semantic memory and cross-source relationship linking.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import json
import logging
from datetime import datetime

class ContextEngine:
    """
    The intelligence hub of StructAI. 
    Maintains awareness of recent interactions across all sources.
    """
    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.context_file = vault_path / "Config" / "struct_context.json"
        self.logger = logging.getLogger("StructAI.ContextEngine")
        self.memory: Dict[str, Any] = self._load_context()

    def _load_context(self) -> Dict[str, Any]:
        """Load persistent context from vault."""
        if self.context_file.exists():
            try:
                return json.loads(self.context_file.read_text())
            except Exception as e:
                self.logger.error(f"Failed to load context: {e}")
        return {"entities": {}, "recent_events": [], "active_threads": {}}

    def save_context(self):
        """Persist memory to the vault."""
        try:
            self.context_file.write_text(json.dumps(self.memory, indent=2))
        except Exception as e:
            self.logger.error(f"Failed to save context: {e}")

    def add_reference(self, source_id: str, descriptor: str, metadata: Dict[str, Any]):
        """Add a trackable reference to the context."""
        timestamp = datetime.now().isoformat()
        self.memory["recent_events"].insert(0, {
            "id": source_id,
            "descriptor": descriptor,
            "metadata": metadata,
            "timestamp": timestamp
        })
        # Keep only last 50 events for efficiency
        self.memory["recent_events"] = self.memory["recent_events"][:50]
        self.save_context()

    def find_related_context(self, query: str) -> List[Dict[str, Any]]:
        """
        Simple keyword-based semantic linker.
        Future versions can integrate embedding-based search.
        """
        related = []
        query_words = set(query.lower().split())
        
        for event in self.memory["recent_events"]:
            desc_words = set(event["descriptor"].lower().split())
            if query_words & desc_words: # Basic intersection
                related.append(event)
        
        return related

    def update_entity(self, entity_name: str, info: Dict[str, Any]):
        """Update knowledge about a person, project, or company."""
        if entity_name not in self.memory["entities"]:
            self.memory["entities"][entity_name] = {"history": [], "metadata": {}}
        
        self.memory["entities"][entity_name]["metadata"].update(info)
        self.memory["entities"][entity_name]["history"].append({
            "timestamp": datetime.now().isoformat(),
            "update": info
        })
        self.save_context()
