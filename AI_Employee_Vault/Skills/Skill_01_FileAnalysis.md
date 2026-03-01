---
skill_id: 1
name: FileAnalysis
version: 1.0.0
tier: bronze
status: active
---

# Skill 1: FileAnalysis

## Purpose
Analyze dropped files to determine content, category, and appropriate processing actions.

## When to Use
- New file detected in /Inbox/ directory
- Need to categorize file type before processing
- Determine appropriate next actions for file
- Assess priority level of incoming file

## Inputs
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| file_path | string | Yes | Path to the file in /Inbox/ directory |
| file_metadata | object | Yes | Metadata (name, size, type, creation date) |
| file_content | string | No | Content of the file if text-based |

## Outputs
| Field | Type | Description |
|-------|------|-------------|
| file_category | string | Classification (Document, Image, Spreadsheet, Archive, Unknown) |
| content_summary | string | Brief summary of file content |
| recommended_actions | array | List of suggested next actions |
| priority_level | string | Priority assessment (Low, Normal, High, Urgent) |
| confidence_score | float | Confidence in analysis (0.0-1.0) |

## Workflow Steps
1. Read the file metadata and content if text-based
2. Determine file type category based on extension and content
3. Generate content summary for text-based files
4. Suggest appropriate processing actions based on category
5. Assess priority level based on urgency indicators
6. Calculate confidence score for the analysis

## Example Usage
```yaml
# Example input
file_path: "/Inbox/invoice_2026-02.pdf"
file_metadata:
  name: "invoice_2026-02.pdf"
  size: 1250000
  type: ".pdf"
  creation_date: "2026-02-11T10:30:00Z"

# Example output
file_category: "Financial Document"
content_summary: "Invoice from Vendor X for $1,250 due 2026-02-28"
recommended_actions:
  - "Route to Needs_Action for payment approval"
  - "Check vendor credentials"
  - "Verify invoice details"
priority_level: "High"
confidence_score: 0.9
```

## Error Handling
- File not accessible: Retry with backoff, log error if persists
- Unknown file type: Classify as 'Unknown', recommend human review
- Corrupted file: Log error, move to Rejected folder
- Large file timeout: Process metadata only, skip content analysis

## Bronze Limitations
- No OCR for image files (deferred to Silver tier)
- Limited content analysis for complex document types
- No external API calls for enhanced analysis
- No automated approval for financial documents