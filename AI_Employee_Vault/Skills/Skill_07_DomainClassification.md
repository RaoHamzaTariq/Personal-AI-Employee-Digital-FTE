---
skill_id: 7
name: DomainClassification
version: 1.0.0
tier: silver
status: active
dependencies:
  - claude-opus-4-6
---

# Skill 07: DomainClassification

## Purpose
Automatically tag items as Personal or Business domain with confidence scoring and appropriate routing.

## When to Use
- New action item creation from any source (Gmail, WhatsApp, LinkedIn, Files)
- Need to classify message content for appropriate handling
- Routing decision between Personal/Business/General folders
- Context determination for appropriate response tone
- Determining which business rules to apply

## Inputs
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| content | string | Yes | Content to be classified |
| sender | string | No | Sender information |
| subject | string | No | Subject line (for emails) |
| source | string | Yes | Source of content (gmail, whatsapp, linkedin, filesystem) |
| keywords | array | No | Important keywords to consider |
| metadata | object | No | Additional metadata for classification |

## Outputs
| Field | Type | Description |
|-------|------|-------------|
| domain | string | Classification (Personal, Business, General) |
| confidence_score | float | Confidence in classification (0.0-1.0) |
| routing_decision | string | Folder to route to |
| reason | string | Explanation for classification decision |
| secondary_tags | array | Additional contextual tags |
| audit_log | object | Audit trail entry |

## Classification Rules

### Personal Domain Indicators
- Family-related content
- Personal finance (non-business)
- Health/medical information
- Home maintenance
- Personal relationships
- Personal hobbies/interests
- Keywords: "family", "spouse", "kids", "home", "personal", "private", etc.

### Business Domain Indicators
- Client communications
- Work-related projects
- Business finances
- Professional networking
- Company operations
- Sales/revenue discussions
- Keywords: "client", "customer", "revenue", "sales", "project", "business", etc.

### General/Unknown Domain
- Unclear classification (confidence <80%)
- Mixed personal/business content
- Technical issues requiring human review
- Content that doesn't fit clear categories

## Workflow Steps
1. Analyze content for personal/business indicators
2. Evaluate sender, subject, and metadata context
3. Apply classification algorithm with Claude Opus 4.6
4. Calculate confidence score
5. If confidence >= 80%, route to appropriate folder
6. If confidence < 80%, route to General folder with flag
7. Log classification decision for audit trail
8. Update dashboard with classification metrics

## Confidence Thresholds
- High Confidence (0.8-1.0): Auto-route to Personal/Business
- Medium Confidence (0.6-0.79): Flag for possible review
- Low Confidence (0.0-0.59): Route to General folder for manual classification

## Example Usage
```yaml
# Example input
content: "Hi, can you review the quarterly budget proposal for the Johnson account? We need to discuss the projected revenue figures by Friday."
sender: "manager@company.com"
subject: "Budget Proposal Review - Johnson Account"
source: "gmail"
keywords: ["budget", "revenue", "proposal", "account"]
metadata:
  timestamp: "2026-02-18T10:30:00Z"
  importance: "high"

# Example output
domain: "Business"
confidence_score: 0.92
routing_decision: "Needs_Action/Business"
reason: "High concentration of business keywords (budget, revenue, account) and professional context (Johnson account, manager@company.com)"
secondary_tags: ["finance", "planning", "client", "revenue"]
audit_log:
  timestamp: "2026-02-18T10:30:15Z"
  action: "domain_classification"
  details: "Business domain assigned with 92% confidence"
```

## Error Handling
- Claude API failure: Use fallback keyword matching, route to General
- Unclear content: Route to General folder with "REQUIRES_MANUAL_CLASSIFICATION" flag
- Multiple conflicting indicators: Route to General folder with explanation
- Misclassification feedback: Learn from corrections for future improvements

## Performance Metrics
- Target accuracy: >90% for high-confidence classifications
- General folder routing: <15% of total items
- Manual review required: <10% of total items
- Average response time: <2 seconds per item

## Silver Tier Limitations
- Classification accuracy may vary with complex content
- Requires Claude Opus 4.6 for optimal performance
- Cannot handle content in non-Latin scripts without additional training
- May need periodic model retraining based on misclassification feedback