"""
Domain Classification Skill Implementation
Skill 07: DomainClassification
Version: 1.0.0
Tier: Silver
"""

import re
from typing import Dict, Any, Tuple


class DomainClassifier:
    """
    Domain classifier that automatically tags items as Personal or Business domain
    with confidence scoring and appropriate routing.
    """

    def __init__(self):
        self.personal_indicators = [
            "family", "personal", "home", "health", "medical", "private",
            "spouse", "kids", "kid", "child", "children", "mother", "father",
            "parent", "sibling", "friend", "acquaintance", "house", "apartment",
            "insurance", "doctor", "appointment", "vacation", "holiday", "personal_finances"
        ]

        self.business_indicators = [
            "client", "business", "company", "work", "project", "revenue",
            "sales", "marketing", "invoice", "payment", "customer", "vendor",
            "meeting", "schedule", "revenue", "profit", "expense", "budget",
            "quarterly", "annual", "report", "presentation", "stakeholder",
            "team", "office", "corporate", "executive", "manager", "employee"
        ]

    def classify_content(self, content: str, metadata: Dict[str, Any] = None) -> Tuple[str, float]:
        """
        Classify content as Personal, Business, or General with confidence score.

        Args:
            content: Content to be classified
            metadata: Additional metadata for classification

        Returns:
            Tuple of (domain, confidence_score)
        """
        if not content:
            return "general", 0.5

        content_lower = content.lower()

        # Count personal and business indicators
        personal_score = sum(1 for indicator in self.personal_indicators if indicator in content_lower)
        business_score = sum(1 for indicator in self.business_indicators if indicator in content_lower)

        # Consider metadata if provided
        if metadata:
            # Check sender/domain information from metadata
            sender = metadata.get('sender', '').lower()
            if sender:
                # Add business weight if from a business domain
                if any(domain in sender for domain in ['@company', '@business', '@corp', '@inc']):
                    business_score += 0.5

            # Check subject information
            subject = metadata.get('subject', '').lower()
            if subject:
                personal_score += sum(1 for indicator in self.personal_indicators if indicator in subject)
                business_score += sum(1 for indicator in self.business_indicators if indicator in subject)

        # Determine classification based on scores
        if personal_score > business_score and personal_score > 0:
            # Calculate confidence based on strength of indicators
            confidence = min(0.6 + (personal_score * 0.1), 0.95)
            return "personal", confidence
        elif business_score > personal_score and business_score > 0:
            # Calculate confidence based on strength of indicators
            confidence = min(0.6 + (business_score * 0.1), 0.95)
            return "business", confidence
        else:
            # Unclear classification
            if personal_score > 0 or business_score > 0:
                # There are some indicators but not strong enough
                confidence = 0.5 * (personal_score + business_score) * 0.1
                # Cap at 0.75 since it's unclear
                confidence = min(confidence, 0.75)
                return "general", confidence
            else:
                # No clear indicators
                return "general", 0.3

    def get_routing_decision(self, domain: str) -> str:
        """
        Get the appropriate routing decision based on domain.

        Args:
            domain: Domain classification result

        Returns:
            Folder path for routing
        """
        if domain == "personal":
            return "Needs_Action/Personal"
        elif domain == "business":
            return "Needs_Action/Business"
        else:
            return "Needs_Action/General"

    def generate_reason(self, content: str, domain: str, confidence: float,
                      metadata: Dict[str, Any] = None) -> str:
        """
        Generate a reason for the classification decision.

        Args:
            content: Content that was classified
            domain: Assigned domain
            confidence: Confidence score
            metadata: Additional metadata

        Returns:
            Explanation for the classification
        """
        content_lower = content.lower()

        found_personal = [indicator for indicator in self.personal_indicators if indicator in content_lower]
        found_business = [indicator for indicator in self.business_indicators if indicator in content_lower]

        reason_parts = []

        if domain == "personal":
            reason_parts.append(f"Personal indicators found: {', '.join(found_personal[:3])}")  # Limit to first 3
        elif domain == "business":
            reason_parts.append(f"Business indicators found: {', '.join(found_business[:3])}")  # Limit to first 3
        else:
            if found_personal or found_business:
                reason_parts.append(f"Mixed indicators - personal: {len(found_personal)}, business: {len(found_business)}")
            else:
                reason_parts.append("No strong personal or business indicators detected")

        if metadata and metadata.get('sender'):
            reason_parts.append(f"From: {metadata['sender']}")

        return ". ".join(reason_parts)

    def generate_secondary_tags(self, content: str, domain: str) -> list:
        """
        Generate secondary tags based on content analysis.

        Args:
            content: Content to analyze
            domain: Domain classification

        Returns:
            List of secondary tags
        """
        content_lower = content.lower()
        tags = []

        # Financial tags
        if any(word in content_lower for word in ["invoice", "payment", "revenue", "expense", "budget", "cost", "price", "pricing"]):
            tags.append("financial")

        # Project or task related tags
        if any(word in content_lower for word in ["project", "task", "deadline", "schedule", "meeting", "agenda"]):
            tags.append("project")

        # Communication tags
        if any(word in content_lower for word in ["email", "message", "request", "reply", "response"]):
            tags.append("communication")

        # Health related tags
        if any(word in content_lower for word in ["health", "doctor", "medical", "appointment", "clinic", "hospital"]):
            tags.append("health")

        # Personal event tags
        if any(word in content_lower for word in ["vacation", "holiday", "birthday", "party", "event"]):
            tags.append("personal_event")

        return tags


def classify_content(content: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Standalone function to classify content (for compatibility with watchers).

    Args:
        content: Content to be classified
        metadata: Additional metadata for classification

    Returns:
        Dictionary with classification results
    """
    classifier = DomainClassifier()
    domain, confidence = classifier.classify_content(content, metadata)

    result = {
        "domain": domain,
        "confidence_score": confidence,
        "routing_decision": classifier.get_routing_decision(domain),
        "reason": classifier.generate_reason(content, domain, confidence, metadata),
        "secondary_tags": classifier.generate_secondary_tags(content, domain),
        "audit_log": {
            "action": "domain_classification",
            "timestamp": __import__('datetime').datetime.now().isoformat()
        }
    }

    return result


if __name__ == "__main__":
    # Example usage
    classifier = DomainClassifier()

    # Example 1: Business email
    business_content = "Hi, can you review the quarterly budget proposal for the Johnson account? We need to discuss the projected revenue figures by Friday."
    metadata = {
        "sender": "manager@company.com",
        "subject": "Budget Proposal Review - Johnson Account"
    }

    domain, confidence = classifier.classify_content(business_content, metadata)
    print(f"Business example: {domain}, confidence: {confidence:.2f}")

    # Example 2: Personal message
    personal_content = "Hey, don't forget to pick up the kids from soccer practice at 4pm and remember mom's doctor appointment is on Thursday."
    domain, confidence = classifier.classify_content(personal_content, {})
    print(f"Personal example: {domain}, confidence: {confidence:.2f}")

    # Example 3: Unclear content
    unclear_content = "Meeting to discuss the project timeline and deliverables for next quarter."
    domain, confidence = classifier.classify_content(unclear_content, {})
    print(f"Unclear example: {domain}, confidence: {confidence:.2f}")