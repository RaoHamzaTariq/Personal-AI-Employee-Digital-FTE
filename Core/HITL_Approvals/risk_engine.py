"""
Risk Assessment Engine for Human-in-the-Loop System
Implements calculate_risk() algorithm with various risk factors
"""
import re
from typing import Dict, Any, List
from datetime import datetime
import time

class RiskEngine:
    def __init__(self):
        # Risk thresholds
        self.LOW_RISK_THRESHOLD = 30
        self.MEDIUM_RISK_THRESHOLD = 70
        self.HIGH_RISK_THRESHOLD = 100

        # Action type base scores
        self.action_type_scores = {
            'file_move': 10,
            'file_copy': 10,
            'file_delete': 25,
            'file_create': 5,
            'email_draft': 15,
            'email_send': 35,
            'email_search': 5,
            'email_label': 10,
            'linkedin_post_draft': 20,
            'linkedin_post_schedule': 40,
            'linkedin_comment_reply': 25,
            'linkedin_message_send': 30,
            'payment_initiate': 90,
            'payment_approve': 85,
            'payment_execute': 95,
            'api_call': 20,
            'system_command': 40,
            'data_export': 30,
            'data_import': 25,
            'user_management': 35
        }

        # Financial terms that increase risk
        self.financial_terms = [
            'payment', 'invoice', 'billing', 'charge', 'fee', 'cost', 'amount', 'price',
            'purchase', 'buy', 'sell', 'invest', 'fund', 'transfer', 'payment', 'reimburse',
            '$', '€', '£', '¥', 'money', 'cash', 'bank', 'account', 'credit', 'debit',
            'paypal', 'stripe', 'ach', 'wire', 'bank', 'finance', 'financial', 'budget'
        ]

        # Sensitive data patterns
        self.sensitive_patterns = [
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN pattern
            r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',  # Credit card
            r'\b\d{3}[\s-]?\d{3}[\s-]?\d{4}\b',  # Phone number
            r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b',  # Email (in some contexts)
            r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',  # IP address
            r'password|secret|token|key|credential|auth|login|username'
        ]

        # Cumulative risk tracking (in memory - would use persistent storage in production)
        self.daily_risk_totals = {}
        self.hourly_risk_totals = {}

    def calculate_risk(self, action_type: str, content: Dict[str, Any], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Calculate risk score for an action with detailed breakdown
        """
        base_score = self.action_type_scores.get(action_type, 20)  # Default to 20 if not found
        risk_factors = {}
        risk_score = base_score

        # Recipient risk (for communication actions)
        recipient_risk = self._calculate_recipient_risk(content)
        risk_score += recipient_risk
        risk_factors['recipient_risk'] = recipient_risk

        # Content risk (financial terms, sensitive data)
        content_risk = self._calculate_content_risk(content)
        risk_score += content_risk
        risk_factors['content_risk'] = content_risk

        # Context risk (time of day, volume)
        context_risk = self._calculate_context_risk(context or {})
        risk_score += context_risk
        risk_factors['context_risk'] = context_risk

        # Domain-specific risk
        domain_risk = self._calculate_domain_risk(action_type, content)
        risk_score += domain_risk
        risk_factors['domain_risk'] = domain_risk

        # Cumulative risk (daily/hourly totals)
        cumulative_risk = self._calculate_cumulative_risk()
        risk_score += cumulative_risk
        risk_factors['cumulative_risk'] = cumulative_risk

        # Cap at maximum risk score
        risk_score = min(risk_score, self.HIGH_RISK_THRESHOLD)

        # Determine risk level
        if risk_score < self.LOW_RISK_THRESHOLD:
            risk_level = 'low'
        elif risk_score < self.MEDIUM_RISK_THRESHOLD:
            risk_level = 'medium'
        else:
            risk_level = 'high'

        return {
            'risk_score': risk_score,
            'risk_level': risk_level,
            'base_score': base_score,
            'factors': risk_factors,
            'breakdown': {
                'action_type': base_score,
                'recipient': recipient_risk,
                'content': content_risk,
                'context': context_risk,
                'domain': domain_risk,
                'cumulative': cumulative_risk
            }
        }

    def _calculate_recipient_risk(self, content: Dict[str, Any]) -> float:
        """
        Calculate risk based on recipients (for communication actions)
        """
        risk = 0.0

        # Check for email addresses
        if 'to' in content or 'cc' in content or 'bcc' in content:
            recipients = []
            if isinstance(content.get('to'), str):
                recipients.extend([content['to']])
            elif isinstance(content.get('to'), list):
                recipients.extend(content['to'])
            if isinstance(content.get('cc'), str):
                recipients.extend([content['cc']])
            elif isinstance(content.get('cc'), list):
                recipients.extend(content['cc'])
            if isinstance(content.get('bcc'), str):
                recipients.extend([content['bcc']])
            elif isinstance(content.get('bcc'), list):
                recipients.extend(content['bcc'])

            for recipient in recipients:
                if isinstance(recipient, str):
                    # Check for new contacts (not in known contacts)
                    if self._is_new_contact(recipient):
                        risk += 15.0

                    # Check for external domains
                    if self._is_external_domain(recipient):
                        risk += 10.0

        # Check for LinkedIn message recipients
        if 'recipient' in content or 'post_url' in content.get('linkedin_context', {}):
            # If it's a new connection or unknown profile, higher risk
            if content.get('recipient_type') == 'new_connection':
                risk += 12.0

        return risk

    def _calculate_content_risk(self, content: Dict[str, Any]) -> float:
        """
        Calculate risk based on content (financial terms, sensitive data)
        """
        risk = 0.0
        content_text = self._extract_content_text(content)

        # Check for financial terms
        for term in self.financial_terms:
            if term.lower() in content_text.lower():
                risk += 10.0

        # Check for sensitive data patterns
        for pattern in self.sensitive_patterns:
            if re.search(pattern, content_text, re.IGNORECASE):
                risk += 20.0

        # Check for specific sensitive phrases
        sensitive_phrases = [
            'confidential', 'private', 'secret', 'internal', 'proprietary',
            'nda', 'non-disclosure', 'classified', 'restricted'
        ]
        for phrase in sensitive_phrases:
            if phrase.lower() in content_text.lower():
                risk += 15.0

        return risk

    def _calculate_context_risk(self, context: Dict[str, Any]) -> float:
        """
        Calculate risk based on temporal and situational context
        """
        risk = 0.0

        # Check time of day
        current_hour = datetime.now().hour
        if current_hour < 6 or current_hour > 21:  # Outside normal business hours
            risk += 10.0

        # Check day of week (weekends might be higher risk)
        current_weekday = datetime.now().weekday()  # Monday is 0, Sunday is 6
        if current_weekday >= 5:  # Saturday or Sunday
            risk += 8.0

        # Check for high volume (multiple requests in short time)
        if context.get('request_frequency') == 'high':
            risk += 12.0

        # Check for unusual timing patterns
        if context.get('is_after_hours'):
            risk += 15.0

        # Check for batch operations
        if context.get('is_batch_operation'):
            risk += 10.0

        return risk

    def _calculate_domain_risk(self, action_type: str, content: Dict[str, Any]) -> float:
        """
        Calculate risk based on action domain and specific content
        """
        risk = 0.0

        if action_type.startswith('payment_'):
            # Payment actions get additional scrutiny
            amount = content.get('amount', 0)
            if amount > 1000:  # High-value payments
                risk += min(amount / 100, 30)  # Cap at 30 points for very high amounts
            elif amount > 500:
                risk += 20
            elif amount > 100:
                risk += 10

        if action_type.startswith('file_'):
            # File operations with sensitive paths
            if 'path' in content:
                path = content['path'].lower()
                sensitive_paths = ['/etc/', '/windows/', 'c:/windows/', '/system/', '/admin/']
                for sensitive_path in sensitive_paths:
                    if sensitive_path in path:
                        risk += 25

        if action_type.startswith('linkedin_'):
            # LinkedIn actions with sensitive content
            content_text = self._extract_content_text(content)
            if any(word in content_text.lower() for word in ['salary', 'compensation', 'pay', 'money']):
                risk += 8

        return risk

    def _calculate_cumulative_risk(self) -> float:
        """
        Calculate risk based on cumulative daily/hourly totals
        """
        today = datetime.now().strftime('%Y-%m-%d')
        current_hour = datetime.now().strftime('%Y-%m-%d-%H')

        daily_total = self.daily_risk_totals.get(today, 0)
        hourly_total = self.hourly_risk_totals.get(current_hour, 0)

        risk = 0.0
        if hourly_total > 100:  # Very high activity in the hour
            risk += 20.0
        elif hourly_total > 50:
            risk += 15.0
        elif hourly_total > 20:
            risk += 10.0

        if daily_total > 300:  # Very high activity in the day
            risk += 15.0
        elif daily_total > 150:
            risk += 10.0
        elif daily_total > 75:
            risk += 5.0

        return risk

    def record_risk_impact(self, risk_score: float):
        """
        Record the impact of this action for cumulative risk calculation
        """
        today = datetime.now().strftime('%Y-%m-%d')
        current_hour = datetime.now().strftime('%Y-%m-%d-%H')

        self.daily_risk_totals[today] = self.daily_risk_totals.get(today, 0) + risk_score
        self.hourly_risk_totals[current_hour] = self.hourly_risk_totals.get(current_hour, 0) + risk_score

    def _extract_content_text(self, content: Dict[str, Any]) -> str:
        """
        Extract all text content for analysis
        """
        text_parts = []
        for key, value in content.items():
            if isinstance(value, str):
                text_parts.append(value)
            elif isinstance(value, (list, tuple)):
                for item in value:
                    if isinstance(item, str):
                        text_parts.append(item)
            elif isinstance(value, dict):
                text_parts.append(self._extract_content_text(value))
        return ' '.join(text_parts)

    def _is_new_contact(self, contact: str) -> bool:
        """
        Check if this is a contact not in the known contacts list
        (This would be implemented with actual contact list checking)
        """
        # In a real implementation, this would check against known contacts
        # For now, we'll use a simple heuristic
        return '@' in contact and 'linkedin.com' not in contact.lower()

    def _is_external_domain(self, email: str) -> bool:
        """
        Check if an email is from an external domain
        """
        # In a real implementation, this would check against known internal domains
        # For now, we'll consider all non-localhost domains as external
        if '@' in email:
            domain = email.split('@')[1]
            return domain.lower() not in ['localhost', 'internal.company.com']
        return False

    def get_risk_level_thresholds(self) -> Dict[str, int]:
        """
        Get the current risk level thresholds
        """
        return {
            'low': self.LOW_RISK_THRESHOLD,
            'medium': self.MEDIUM_RISK_THRESHOLD,
            'high': self.HIGH_RISK_THRESHOLD
        }

# Example usage:
if __name__ == "__main__":
    risk_engine = RiskEngine()

    # Example 1: Low risk action
    result1 = risk_engine.calculate_risk(
        action_type='file_move',
        content={'path': '/home/user/documents/file.txt', 'destination': '/home/user/backup/'},
        context={'request_frequency': 'normal'}
    )
    print("File move risk:", result1)

    # Example 2: Medium risk action
    result2 = risk_engine.calculate_risk(
        action_type='email_send',
        content={
            'to': 'new_contact@external.com',
            'subject': 'Business proposal',
            'body': 'Hi, I would like to discuss a business opportunity with you.'
        },
        context={'is_after_hours': False}
    )
    print("Email send risk:", result2)

    # Example 3: High risk action
    result3 = risk_engine.calculate_risk(
        action_type='payment_initiate',
        content={
            'to': 'external_vendor@company.com',
            'amount': 5000,
            'description': 'Payment for services rendered'
        },
        context={'is_after_hours': True}
    )
    print("Payment risk:", result3)