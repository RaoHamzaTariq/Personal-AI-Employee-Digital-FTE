---
skill_id: 2
name: TaskPlanning
version: 1.0.0
tier: bronze
status: active
---

# Skill 2: TaskPlanning

## Purpose
Create structured markdown plans with checkboxes, complexity estimates, and approval requirements.

## When to Use
- Processing action items from /Needs_Action/
- Breaking down complex tasks into manageable steps
- Estimating effort and timeline for tasks
- Identifying required approvals before execution
- Creating accountability and progress tracking

## Inputs
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| task_description | string | Yes | Description of the task to be planned |
| file_content | object | No | Content of associated file if applicable |
| available_resources | object | No | Resources and constraints available |
| user_preferences | object | No | User preferences and priorities |

## Outputs
| Field | Type | Description |
|-------|------|-------------|
| plan_file_path | string | Path to the created Plan.md file |
| task_breakdown | array | List of individual steps with checkboxes |
| complexity_estimate | string | Complexity level (Simple/Medium/Complex) |
| required_approvals | array | List of required approvals |
| priority_level | string | Priority (Low/Normal/High/Urgent) |
| estimated_time | integer | Estimated time in minutes |

## Workflow Steps
1. Analyze the task description and associated file content
2. Break down the task into discrete, actionable steps
3. Estimate the complexity based on task requirements
4. Identify any required approvals before execution
5. Assess priority level based on urgency and importance
6. Estimate time requirements for completion
7. Create structured Plan.md file with YAML frontmatter

## Example Usage
```yaml
# Example input
task_description: "Process new vendor contract"
file_content:
  file_name: "contract_vendor_X.pdf"
  category: "Legal Document"
  summary: "New vendor agreement for consulting services"

# Example output
plan_file_path: "/Plans/PLAN_20260211120000_contract_vendor_X_pdf.md"
task_breakdown:
  - "[ ] Review contract terms and conditions"
  - "[ ] Check legal compliance requirements"
  - "[ ] Verify vendor credentials and references"
  - "[ ] Calculate cost implications and budget impact"
  - "[ ] Prepare approval request for stakeholders"
complexity_estimate: "Medium"
required_approvals:
  - "Legal Department"
  - "Finance Department"
priority_level: "High"
estimated_time: 45
```

## Error Handling
- Invalid task description: Log error and create minimal plan with request for clarification
- Missing required information: Flag as 'requires_human_input' and pause planning
- Resource conflicts: Identify conflicts and suggest alternatives
- Unrecognized file type: Create generic plan with manual processing steps

## Bronze Limitations
- No automatic execution of plan steps (all steps are manual)
- No integration with external calendar/task management systems
- Limited complexity assessment (basic three-tier system)
- No dynamic adjustment of plans based on progress
- No automated delegation to other systems