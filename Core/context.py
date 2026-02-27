"""
HamzAI Context Engine
Manages semantic memory and cross-source relationship linking.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import json
import logging
from datetime import datetime

class ContextEngine:
    """
    The intelligence hub of HamzAI. 
    Maintains awareness of recent interactions across all sources.
    """
    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.context_file = vault_path / "Config" / "hamz_context.json"
        self.logger = logging.getLogger("HamzAI.ContextEngine")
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
        """Add a trackable reference to the context with domain tagging."""
        timestamp = datetime.now()
        domain = self._detect_domain(descriptor, metadata)
        
        self.memory["recent_events"].insert(0, {
            "id": source_id,
            "descriptor": descriptor,
            "metadata": metadata,
            "timestamp": timestamp.isoformat(),
            "domain": domain,
            "confidence": metadata.get("confidence", 1.0)
        })
        # Keep only last 50 events for efficiency
        self.memory["recent_events"] = self.memory["recent_events"][:50]
        self.save_context()

    def _detect_domain(self, descriptor: str, metadata: Dict[str, Any]) -> str:
        """Heuristic-based domain detection."""
        personal_keywords = ["family", "health", "hobby", "personal", "home"]
        business_keywords = ["client", "invoice", "meeting", "revenue", "project"]
        
        text = (descriptor + " " + json.dumps(metadata)).lower()
        
        is_personal = any(k in text for k in personal_keywords)
        is_business = any(k in text for k in business_keywords)
        
        if is_personal and is_business:
            return "shared"
        if is_personal:
            return "personal"
        if is_business:
            return "business"
        return "general"

    def is_business_hours(self) -> bool:
        """Determines if the current time is within business hours (9 AM - 6 PM)."""
        now = datetime.now()
        # Monday (0) to Friday (4)
        if now.weekday() < 5:
            return 9 <= now.hour < 18
        return False

    def find_related_context(self, query: str, domain: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Keyword-based semantic linker with optional domain filtering.
        """
        related = []
        query_words = set(query.lower().split())
        
        for event in self.memory["recent_events"]:
            if domain and event.get("domain") != domain:
                continue
                
            desc_words = set(event["descriptor"].lower().split())
            if query_words & desc_words: 
                related.append(event)
        
        return related

    def detect_cross_domain_impacts(self) -> List[Dict[str, Any]]:
        """
        Placeholder for complex reasoning about cross-domain conflicts.
        Example: Urgent business task during personal time.
        """
        impacts = []
        # Logical implementation would go here...
        return impacts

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
