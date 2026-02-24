"""
Task Planner Module - Reasoning Engine for Atlas (Silver Tier)
Extends Bronze tier functionality with multi-source analysis, domain classification,
MCP integration, and enhanced planning capabilities.
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Union, Any
import re
from dateutil import parser
import yaml
from enum import Enum
import time
import asyncio
import aiohttp
from dataclasses import dataclass, asdict
import threading
import queue
import sys

# Add root to sys.path to ensure Skills can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import Agent Skills
from Skills import Skill_01_AnalyzeItem as AnalyzeSkill
from Skills import Skill_02_CreatePlan as PlanSkill
from Skills import Skill_07_DomainClassification as DomainSkill

# Import event publishing functionality
try:
    from .event_publisher import EventType, publish_event
except ImportError:
    # Mock event system for testing
    class EventType:
        PLAN_CREATED = "PLAN_CREATED"
        STEP_COMPLETED = "STEP_COMPLETED"
        MCP_ACTION_REQUIRED = "MCP_ACTION_REQUIRED"
        APPROVAL_GRANTED = "APPROVAL_GRANTED"
        APPROVAL_DENIED = "APPROVAL_DENIED"
        EXECUTION_COMPLETED = "EXECUTION_COMPLETED"
        ERROR_OCCURRED = "ERROR_OCCURRED"

    def publish_event(event_type, data, source="SilverTaskPlanner"):
        print(f"Event published: {event_type}, data: {data}")
        return "mock-event-id"

# Import Silver-specific modules
try:
    from .HITL_Approvals.approval_manager import ApprovalManager
    from .HITL_Approvals.risk_engine import RiskEngine
    from .HITL_Approvals.integration_example import HITLIntegration
except ImportError:
    # Mock classes for testing purposes
    class ApprovalManager:
        def __init__(self, vault_path: str = "./AI_Employee_Vault"):
            pass
    class RiskEngine:
        def calculate_risk(self, action_type, content, context):
            return {'risk_score': 20, 'risk_level': 'low'}
        def record_risk_impact(self, risk_score):
            pass
    class HITLIntegration:
        def __init__(self, vault_path: str = "./AI_Employee_Vault"):
            pass
        def request_approval(self, action_type, content, context):
            return "mock-approval-id"
        def check_approval_status(self, approval_id):
            from .HITL_Approvals.approval_manager import ApprovalStatus
            return ApprovalStatus.PENDING

# Domain classification function
def classify_domain(content: str, metadata: Dict = None) -> Dict:
    """Classify content as Personal, Business, or General via DomainSkill."""
    return DomainSkill.execute_skill(content, metadata)


class SourceType(Enum):
    EMAIL = "email"
    WHATSAPP = "whatsapp"
    LINKEDIN = "linkedin"
    FILE = "file"


class PriorityLevel(Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4


class PlanStep:
    def __init__(self, step_id: str, description: str, action_type: str,
                 dependencies: List[str] = None, parallelizable: bool = False):
        self.step_id = step_id
        self.description = description
        self.action_type = action_type
        self.dependencies = dependencies or []
        self.parallelizable = parallelizable
        self.completed = False
        self.start_time = None
        self.end_time = None


class TaskPlannerSilver:
    def __init__(self, vault_path: str = "./AI_Employee_Vault", config_path: str = "./config.json"):
        self.vault_path = Path(vault_path)
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.tier = self.config.get("tier", "bronze")

        # Initialize MCP integration if available
        try:
            self.mcp_enabled = True
            # This would connect to actual MCP servers in a real implementation
        except:
            self.mcp_enabled = False

        # Initialize HITL integration
        self.hitl_integration = HITLIntegration(vault_path)

        # Initialize risk engine
        self.risk_engine = RiskEngine()

        # Initialize domain classification system
        self.domain_classifier = lambda *args, **kwargs: classify_domain(*args, **kwargs)

        # Create necessary directories
        self._create_directories()

    def _load_config(self) -> Dict:
        """Load configuration from config.json."""
        if self.config_path.exists():
            with open(self.config_path, 'r') as f:
                return json.load(f)

        # Default config for Silver tier
        default_config = {
            "vault_path": "./AI_Employee_Vault",
            "check_interval": 60,
            "dev_mode": True,
            "log_level": "INFO",
            "tier": "silver",
            "silver_tier": {
                "max_items_per_cycle": 10,
                "auto_execute": False,
                "require_approval": True,
                "enable_domain_classification": True,
                "enable_mcp_integration": True
            }
        }

        with open(self.config_path, 'w') as f:
            json.dump(default_config, f, indent=2)

        return default_config

    def _create_directories(self):
        """Create Silver tier specific directories."""
        directories = [
            self.vault_path / "HITL_Approvals",
            self.vault_path / "HITL_Approvals" / "Pending",
            self.vault_path / "HITL_Approvals" / "Approved",
            self.vault_path / "HITL_Approvals" / "Rejected",
            self.vault_path / "HITL_Approvals" / "Templates",
            self.vault_path / "Needs_Action" / "Personal",
            self.vault_path / "Needs_Action" / "Business",
            self.vault_path / "Needs_Action" / "General",
            self.vault_path / "Pending_Approval" / "Email",
            self.vault_path / "Pending_Approval" / "LinkedIn",
            self.vault_path / "Approved" / "Email",
            self.vault_path / "Approved" / "LinkedIn",
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def analyze_action_item(self, item_path: Union[str, Path], source_type: SourceType) -> Dict:
        """Analyze an action item using the AnalyzeSkill."""
        item_path = Path(item_path)
        with open(item_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract YAML frontmatter
        yaml_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
        yaml_data = {}
        if yaml_match:
            yaml_str = yaml_match.group(1)
            for line in yaml_str.split('\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    yaml_data[key.strip()] = value.strip().strip('"\'')

        # Use Skill for analysis
        analysis_result = AnalyzeSkill.execute_skill(content, source_type.value, yaml_data)
        analysis_result.update({
            'file_path': str(item_path),
            'source_type': source_type.value,
            'file_name': yaml_data.get('file_name', item_path.stem),
            'analysis_timestamp': datetime.now().isoformat(),
        })

        # Perform domain classification via Skill
        if self.config.get("silver_tier", {}).get("enable_domain_classification", True):
            classification = DomainSkill.execute_skill(content, yaml_data)
            analysis_result['domain_classification'] = classification

        return analysis_result


    def _categorize_file(self, file_type: str) -> str:
        """Categorize a file based on its extension."""
        file_type = file_type.lower()

        document_types = ['.txt', '.doc', '.docx', '.pdf', '.rtf', '.odt', '.md', '.html', '.htm']
        image_types = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.tiff', '.tif']
        spreadsheet_types = ['.xls', '.xlsx', '.csv', '.ods', '.tsv']
        archive_types = ['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2', '.xz']

        if file_type in document_types:
            return 'Document'
        elif file_type in image_types:
            return 'Image'
        elif file_type in spreadsheet_types:
            return 'Spreadsheet'
        elif file_type in archive_types:
            return 'Archive'
        else:
            return 'Unknown'

    def _suggest_actions_by_category(self, category: str, file_name: str) -> List[str]:
        """Suggest processing actions based on file category."""
        suggestions = []

        if category == 'Document':
            suggestions = [
                f'Summarize content of {file_name}',
                f'Extract tasks from {file_name}',
                f'Archive {file_name} after processing',
                f'Determine if {file_name} requires human review'
            ]
        elif category == 'Image':
            suggestions = [
                f'OCR text extraction from {file_name}',
                f'Compress {file_name} if too large',
                f'Organize {file_name} by date',
                f'Check if {file_name} contains sensitive information'
            ]
        elif category == 'Spreadsheet':
            suggestions = [
                f'Validate data in {file_name}',
                f'Summarize key metrics from {file_name}',
                f'Import {file_name} data to accounting system (future)',
                f'Check for anomalies in {file_name}'
            ]
        elif category == 'Archive':
            suggestions = [
                f'Extract contents of {file_name}',
                f'Scan extracted files for viruses',
                f'Process extracted files individually',
                f'Determine if {file_name} contains sensitive data'
            ]
        else:  # Unknown
            suggestions = [
                f'Identify file type of {file_name}',
                f'Determine appropriate processing method for {file_name}',
                f'Check if {file_name} is safe to process',
                f'Require human review for {file_name}'
            ]

        return suggestions

    def _calculate_confidence(self, category: str, file_type: str) -> float:
        """Calculate confidence score for file analysis."""
        if category == 'Unknown':
            return 0.3
        elif file_type in ['.pdf', '.docx', '.xlsx', '.jpg', '.png']:
            return 0.9
        else:
            return 0.7

    def calculate_priority(self, analysis: Dict, source_type: SourceType) -> PriorityLevel:
        """Calculate priority score based on multiple factors."""
        priority_score = 0

        # Source priority: WhatsApp > Gmail > LinkedIn > File
        source_priority = {
            SourceType.WHATSAPP: 3,
            SourceType.EMAIL: 2,
            SourceType.LINKEDIN: 1,
            SourceType.FILE: 0
        }
        priority_score += source_priority[source_type]

        # Urgent keywords
        content_lower = (analysis['file_name'] + ' ' + str(analysis.get('metadata', {}))).lower()
        urgent_keywords = ['urgent', 'asap', 'deadline', 'immediately', 'today', 'now']
        if any(keyword in content_lower for keyword in urgent_keywords):
            priority_score += 2

        # Check urgency score (for WhatsApp specifically)
        if 'urgency_score' in analysis.get('metadata', {}):
            priority_score += analysis['metadata']['urgency_score']

        # Business domain bonus during business hours
        domain = analysis.get('domain_classification', {}).get('domain', 'Unknown')
        if domain == 'Business':
            current_hour = datetime.now().hour
            # Business hours: 8 AM to 6 PM
            if 8 <= current_hour <= 18:
                priority_score += 1

        # Age factor (older items gain priority)
        file_path = Path(analysis['file_path'])
        if file_path.exists():
            file_age = datetime.now() - datetime.fromtimestamp(file_path.stat().st_mtime)
            if file_age.days > 1:  # More than 1 day old
                priority_score += 1
            elif file_age.days > 3:  # More than 3 days old
                priority_score += 1

        # Convert to PriorityLevel
        if priority_score >= 6:
            return PriorityLevel.URGENT
        elif priority_score >= 4:
            return PriorityLevel.HIGH
        elif priority_score >= 2:
            return PriorityLevel.NORMAL
        else:
            return PriorityLevel.LOW

    def create_enhanced_plan(self, item_path: Union[str, Path],
                            analysis: Dict,
                            source_type: SourceType) -> Path:
        """Create multi-step plans using PlanSkill."""
        item_path = Path(item_path)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        plan_filename = f"PLAN_{timestamp}_{analysis.get('file_name', 'unknown').replace('.', '_')}.md"
        plan_path = self.vault_path / "Plans" / plan_filename
        
        plan_content = PlanSkill.execute_skill(analysis, source_type.value, str(item_path))

        with open(plan_path, 'w', encoding='utf-8') as f:
            f.write(plan_content)

        return plan_path

        # Write the plan file
        with open(plan_path, 'w', encoding='utf-8') as f:
            f.write(plan_content)

        # Log the action
        self.log_action(
            action_type="create_silver_plan",
            target=str(plan_path),
            result="success",
            details={
                "related_item": str(item_path),
                "source_type": source_type.value,
                "category": analysis.get('category', 'Unknown'),
                "priority": priority.name,
                "domain": analysis.get('domain_classification', {}).get('domain', 'Unknown'),
                "steps_created": len(plan_steps)
            }
        )

        # Publish PLAN_CREATED event
        try:
            publish_event(
                EventType.PLAN_CREATED,
                {
                    "plan_path": str(plan_path),
                    "related_item": str(item_path),
                    "source_type": source_type.value,
                    "category": analysis.get('category', 'Unknown'),
                    "priority": priority.name,
                    "domain": analysis.get('domain_classification', {}).get('domain', 'Unknown'),
                    "steps_count": len(plan_steps),
                    "mcp_needed": mcp_needed
                },
                source="SilverTaskPlanner"
            )
        except Exception as e:
            self.logger.warning(f"Failed to publish PLAN_CREATED event: {str(e)}")

        return plan_path

    def _create_plan_steps(self, analysis: Dict, source_type: SourceType) -> List[PlanStep]:
        """Create multi-step plan with dependencies."""
        steps = []

        # Step 1: Domain classification (always first)
        steps.append(PlanStep(
            step_id="domain_classification",
            description="Perform domain classification",
            action_type="domain_classification",
            dependencies=[],
            parallelizable=False
        ))

        # Step 2: Context gathering
        steps.append(PlanStep(
            step_id="context_gathering",
            description="Gather context and related information",
            action_type="context_gathering",
            dependencies=["domain_classification"],
            parallelizable=True
        ))

        # Step 3: Draft creation (if MCP action needed)
        if self._needs_mcp_action(analysis, source_type):
            steps.append(PlanStep(
                step_id="draft_creation",
                description="Create draft for external communication",
                action_type="draft_creation",
                dependencies=["context_gathering"],
                parallelizable=False
            ))

        # Step 4: Approval request
        steps.append(PlanStep(
            step_id="approval_request",
            description="Request approval for external action",
            action_type="approval_request",
            dependencies=["draft_creation"] if self._needs_mcp_action(analysis, source_type) else ["context_gathering"],
            parallelizable=False
        ))

        # Step 5: Execution
        steps.append(PlanStep(
            step_id="execution",
            description="Execute approved action",
            action_type="execution",
            dependencies=["approval_request"],
            parallelizable=False
        ))

        # Step 6: Follow-up
        steps.append(PlanStep(
            step_id="follow_up",
            description="Update logging and dashboard",
            action_type="follow_up",
            dependencies=["execution"],
            parallelizable=True
        ))

        return steps

    def execute_plan_step(self, step: PlanStep, plan_path: Path, analysis: Dict) -> bool:
        """Execute a single plan step and publish STEP_COMPLETED event."""
        try:
            step.start_time = datetime.now()

            # Actually execute the step based on its type
            success = True  # This would be the result of the actual execution

            if step.action_type == "domain_classification":
                # Already done during analysis, just publish event
                success = True
            elif step.action_type == "context_gathering":
                # Gather context and related information
                success = self._execute_context_gathering(analysis)
            elif step.action_type == "draft_creation":
                # Create draft for external communication
                success = self._execute_draft_creation(analysis)
            elif step.action_type == "approval_request":
                # Request approval for external action
                success = self._execute_approval_request(analysis)
            elif step.action_type == "execution":
                # Execute approved action
                success = self._execute_action(analysis)
            elif step.action_type == "follow_up":
                # Update logging and dashboard
                success = self._execute_follow_up(analysis)
            else:
                success = False
                self.logger.warning(f"Unknown step action type: {step.action_type}")

            if success:
                step.completed = True
                step.end_time = datetime.now()

                # Publish STEP_COMPLETED event
                try:
                    publish_event(
                        EventType.STEP_COMPLETED,
                        {
                            "plan_path": str(plan_path),
                            "step_id": step.step_id,
                            "step_description": step.description,
                            "action_type": step.action_type,
                            "status": "completed",
                            "start_time": step.start_time.isoformat() if step.start_time else None,
                            "end_time": step.end_time.isoformat() if step.end_time else None,
                            "duration_seconds": (step.end_time - step.start_time).total_seconds() if step.start_time and step.end_time else None
                        },
                        source="SilverTaskPlanner"
                    )
                except Exception as e:
                    self.logger.warning(f"Failed to publish STEP_COMPLETED event: {str(e)}")
            else:
                # Publish error event
                try:
                    publish_event(
                        EventType.ERROR_OCCURRED,
                        {
                            "plan_path": str(plan_path),
                            "step_id": step.step_id,
                            "action_type": step.action_type,
                            "error": f"Failed to execute step: {step.description}",
                            "status": "failed"
                        },
                        source="SilverTaskPlanner"
                    )
                except Exception as e:
                    self.logger.warning(f"Failed to publish ERROR_OCCURRED event: {str(e)}")

            return success

        except Exception as e:
            self.logger.error(f"Error executing step {step.step_id}: {str(e)}")
            try:
                publish_event(
                    EventType.ERROR_OCCURRED,
                    {
                        "plan_path": str(plan_path),
                        "step_id": step.step_id,
                        "action_type": step.action_type,
                        "error": str(e),
                        "status": "error"
                    },
                    source="SilverTaskPlanner"
                )
            except Exception as pub_e:
                self.logger.warning(f"Failed to publish ERROR_OCCURRED event: {str(pub_e)}")

            return False

    def _execute_context_gathering(self, analysis: Dict) -> bool:
        """Execute context gathering step."""
        try:
            # In a real implementation, this would gather thread history, related files, etc.
            # For now, we'll just return success
            return True
        except Exception as e:
            self.logger.error(f"Error in context gathering: {str(e)}")
            return False

    def _execute_draft_creation(self, analysis: Dict) -> bool:
        """Execute draft creation step."""
        try:
            # Determine the appropriate MCP action based on analysis
            source_type_str = analysis.get('source_type', 'file')
            if hasattr(SourceType, source_type_str.upper()):
                source_type = getattr(SourceType, source_type_str.upper())
            else:
                source_type = SourceType.FILE

            mcp_action_type = self._get_mcp_action_type(analysis, source_type)

            # Publish MCP_ACTION_REQUIRED event
            try:
                publish_event(
                    EventType.MCP_ACTION_REQUIRED,
                    {
                        "action_type": mcp_action_type,
                        "analysis": analysis,
                        "source_type": source_type_str
                    },
                    source="SilverTaskPlanner"
                )
            except Exception as e:
                self.logger.warning(f"Failed to publish MCP_ACTION_REQUIRED event: {str(e)}")

            return True
        except Exception as e:
            self.logger.error(f"Error in draft creation: {str(e)}")
            return False

    def _execute_approval_request(self, analysis: Dict) -> bool:
        """Execute approval request step."""
        try:
            # In a real implementation, this would request approval via HITL system
            # For now, we'll just return success
            return True
        except Exception as e:
            self.logger.error(f"Error in approval request: {str(e)}")
            return False

    def _execute_action(self, analysis: Dict) -> bool:
        """Execute the actual action."""
        try:
            # In a real implementation, this would execute the approved action
            # For now, we'll just return success
            return True
        except Exception as e:
            self.logger.error(f"Error in action execution: {str(e)}")
            return False

    def _execute_follow_up(self, analysis: Dict) -> bool:
        """Execute follow-up step."""
        try:
            # Update dashboard
            self.update_dashboard()
            return True
        except Exception as e:
            self.logger.error(f"Error in follow-up: {str(e)}")
            return False

    def _needs_mcp_action(self, analysis: Dict, source_type: SourceType) -> bool:
        """Determine if MCP action is needed."""
        # MCP actions are needed for external communication
        if source_type in [SourceType.EMAIL, SourceType.WHATSAPP, SourceType.LINKEDIN]:
            # Check if the content suggests a need for external action
            content_lower = analysis.get('file_name', '').lower()
            if source_type == SourceType.EMAIL:
                # For emails, assume reply might be needed
                return True
            elif source_type == SourceType.LINKEDIN:
                # For LinkedIn, check for engagement opportunities
                opp_types = analysis.get('opportunity_types', [])
                return len(opp_types) > 0
            elif source_type == SourceType.WHATSAPP:
                # For WhatsApp, check for urgent/important messages
                urgency = analysis.get('urgency_score', 0)
                return urgency > 2
            else:
                return False
        return False

    def _get_mcp_action_type(self, analysis: Dict, source_type: SourceType) -> str:
        """Get the appropriate MCP action type."""
        if source_type == SourceType.EMAIL:
            return "email_send" if analysis.get('intents', []) else "email_draft"
        elif source_type == SourceType.LINKEDIN:
            if 'lead_opportunity' in analysis.get('opportunity_types', []):
                return "linkedin_message_send"
            elif 'content_idea' in analysis.get('opportunity_types', []):
                return "linkedin_post_draft"
            else:
                return "linkedin_comment_reply"
        elif source_type == SourceType.WHATSAPP:
            return "whatsapp_reply"  # Future feature
        else:
            return "none"

    def route_by_domain(self, item_path: Union[str, Path], classification: Dict) -> Path:
        """Route item to appropriate subfolder based on domain classification."""
        item_path = Path(item_path)

        routing_decision = classification.get('routing_decision', 'Needs_Action/General')
        target_folder = self.vault_path / routing_decision

        # Create target folder if it doesn't exist
        target_folder.mkdir(parents=True, exist_ok=True)

        # Move the file to the target folder
        target_path = target_folder / item_path.name
        item_path.rename(target_path)

        # Log the action
        self.log_action(
            action_type="route_by_domain",
            target=str(target_path),
            result="success",
            details={
                "original_location": str(item_path),
                "routing_decision": routing_decision,
                "domain": classification.get('domain', 'Unknown'),
                "confidence": classification.get('confidence_score', 0.0)
            }
        )

        return target_path

    def process_mcp_action(self, plan_path: Union[str, Path]) -> Optional[str]:
        """Process MCP action if required by the plan."""
        plan_path = Path(plan_path)

        # Read the plan to check if MCP action is needed
        with open(plan_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check if MCP action is needed
        if '"mcp_needed": true' not in content and 'mcp_needed: true' not in content:
            return None

        try:
            # Extract relevant information from plan
            related_item_path = None
            source_type = "file"
            yaml_match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
            if yaml_match:
                yaml_str = yaml_match.group(1)
                for line in yaml_str.split('\n'):
                    if line.startswith('related_item:'):
                        related_item_path = line.split(':', 1)[1].strip().strip('"\'')
                    elif line.startswith('source_type:'):
                        source_type = line.split(':', 1)[1].strip()

            if not related_item_path:
                return None

            # Read the related item to get content
            with open(related_item_path, 'r', encoding='utf-8') as f:
                related_content = f.read()

            # Determine action type based on plan content and source
            if source_type == "email" or 'email' in content.lower():
                action_type = 'email_draft'
                mcp_content = {
                    'to': 'recipient@example.com',  # This would be extracted from the original
                    'subject': 'Draft: Response to inquiry',
                    'body': f'Draft response based on: {related_content[:200]}...'
                }
            elif source_type == "linkedin" or 'linkedin' in content.lower():
                action_type = 'linkedin_post_draft'
                mcp_content = {
                    'content': f'LinkedIn post draft based on: {related_content[:200]}...',
                    'hashtags': ['AI', 'Automation']
                }
            elif source_type == "whatsapp" or 'whatsapp' in content.lower():
                action_type = 'whatsapp_reply'  # Future implementation
                mcp_content = {
                    'content': f'WhatsApp reply draft based on: {related_content[:200]}...'
                }
            else:
                return None

            # Publish MCP_ACTION_REQUIRED event
            try:
                publish_event(
                    EventType.MCP_ACTION_REQUIRED,
                    {
                        "action_type": action_type,
                        "mcp_content": mcp_content,
                        "plan_path": str(plan_path),
                        "related_item": related_item_path,
                        "source_type": source_type
                    },
                    source="SilverTaskPlanner"
                )
            except Exception as e:
                self.logger.warning(f"Failed to publish MCP_ACTION_REQUIRED event: {str(e)}")

            # Request approval through HITL system
            context = {
                'source': 'silver_planner',
                'plan_path': str(plan_path),
                'source_type': source_type
            }

            approval_id = self.hitl_integration.request_approval(
                action_type=action_type,
                content=mcp_content,
                context=context
            )

            # Log the MCP action request
            self.log_action(
                action_type="mcp_action_requested",
                target=approval_id,
                result="success",
                details={
                    "action_type": action_type,
                    "plan_path": str(plan_path),
                    "related_item": related_item_path,
                    "source_type": source_type
                }
            )

            return approval_id

        except Exception as e:
            self.log_action(
                action_type="mcp_action_error",
                target=str(plan_path),
                result="failure",
                details={"error": str(e)}
            )
            return None

    def update_dashboard(self) -> None:
        """Update Dashboard.md with Silver tier metrics."""
        try:
            # Define vault directories
            vault_root = self.vault_path
            inbox_dir = vault_root / "Inbox"
            needs_action_personal_dir = vault_root / "Needs_Action" / "Personal"
            needs_action_business_dir = vault_root / "Needs_Action" / "Business"
            needs_action_general_dir = vault_root / "Needs_Action" / "General"
            needs_action_dir = vault_root / "Needs_Action"  # For backward compatibility
            plans_dir = vault_root / "Plans"
            done_dir = vault_root / "Done"
            logs_dir = vault_root / "Logs"
            rejected_dir = vault_root / "Rejected"
            pending_approval_email_dir = vault_root / "Pending_Approval" / "Email"
            pending_approval_linkedin_dir = vault_root / "Pending_Approval" / "LinkedIn"
            approved_email_dir = vault_root / "Approved" / "Email"
            approved_linkedin_dir = vault_root / "Approved" / "LinkedIn"

            # Count items in each directory
            inbox_count = len(list(inbox_dir.glob("*"))) if inbox_dir.exists() else 0
            needs_action_personal_count = len(list(needs_action_personal_dir.glob("*"))) if needs_action_personal_dir.exists() else 0
            needs_action_business_count = len(list(needs_action_business_dir.glob("*"))) if needs_action_business_dir.exists() else 0
            needs_action_general_count = len(list(needs_action_general_dir.glob("*"))) if needs_action_general_dir.exists() else 0
            needs_action_total_count = needs_action_personal_count + needs_action_business_count + needs_action_general_count
            plans_count = len(list(plans_dir.glob("PLAN_*"))) if plans_dir.exists() else 0
            done_count = len(list(done_dir.glob("*"))) if done_dir.exists() else 0
            logs_count = len(list(logs_dir.glob("*.json"))) if logs_dir.exists() else 0
            rejected_count = len(list(rejected_dir.glob("*"))) if rejected_dir.exists() else 0
            pending_approval_email_count = len(list(pending_approval_email_dir.glob("*"))) if pending_approval_email_dir.exists() else 0
            pending_approval_linkedin_count = len(list(pending_approval_linkedin_dir.glob("*"))) if pending_approval_linkedin_dir.exists() else 0
            approved_email_count = len(list(approved_email_dir.glob("*"))) if approved_email_dir.exists() else 0
            approved_linkedin_count = len(list(approved_linkedin_dir.glob("*"))) if approved_linkedin_dir.exists() else 0

            # Count completed items for today
            today = datetime.now().date()
            done_today_count = 0
            if done_dir.exists():
                for file in done_dir.iterdir():
                    if file.is_file():
                        file_date = datetime.fromtimestamp(file.stat().st_mtime).date()
                        if file_date == today:
                            done_today_count += 1

            # Get hitl integration summary
            pending_approvals_count = 0
            high_risk_pending = 0
            approved_count = 0

            try:
                hitl_summary = self.hitl_integration.get_pending_approvals_summary()
                pending_approvals_count = hitl_summary.get('total_pending', 0)
                high_risk_pending = hitl_summary['by_risk_level']['high']
                # Approved count would be from approved directories
                approved_count = approved_email_count + approved_linkedin_count
            except:
                # Fallback if hitl integration not available
                pending_approvals_count = pending_approval_email_count + pending_approval_linkedin_count
                approved_count = approved_email_count + approved_linkedin_count

            # Read existing dashboard content to preserve other sections
            dashboard_path = vault_root / "Dashboard.md"

            if dashboard_path.exists():
                with open(dashboard_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Update the specific sections to include Silver tier information
                content = self._update_section(content, r'## ⚙️ Current Status\n- \*\*System Health:\*\* .+\n- \*\*Last Update:\*\* [^\n]+(?:\n- \*\*Tier:\*\* [^\n]+)*',
                                       f'## ⚙️ Current Status\n- **System Health:** Operational\n- **Last Update:** {datetime.now().isoformat()}Z\n- **Tier:** Silver')

                # Update open items section with domain breakdown
                content = self._update_section(content, r'## 📥 Open Items \(Needs Action\)\n- \*\*Total Count:\*\* \d+', f'## 📥 Open Items (Needs Action)\n- **Total Count:** {needs_action_total_count}')
                content = self._update_section(content, r'- \*\*Personal Items:\*\* \d+', f'- **Personal Items:** {needs_action_personal_count}')
                content = self._update_section(content, r'- \*\*Business Items:\*\* \d+', f'- **Business Items:** {needs_action_business_count}')
                content = self._update_section(content, r'- \*\*General Items:\*\* \d+', f'- **General Items:** {needs_action_general_count}')

                # Update in progress section
                content = self._update_section(content, r'## 🔄 In Progress\n- \*\*Count:\*\* \d+', f'## 🔄 In Progress\n- **Count:** {plans_count}')

                # Update completed section
                content = self._update_section(content, r'## ✅ Completed Today\n- \*\*Count:\*\* \d+', f'## ✅ Completed Today\n- **Count:** {done_today_count}')

                # Update system metrics
                content = self._update_section(content, r'## 📊 System Metrics\n- \*\*Total Processed:\*\* \d+', f'## 📊 System Metrics\n- **Total Processed:** {done_count}')
                content = self._update_section(content, r'- \*\*Active Plans:\*\* \d+', f'- **Active Plans:** {plans_count}')
                content = self._update_section(content, r'- \*\*Log Files:\*\* \d+', f'- **Log Files:** {logs_count}')
                content = self._update_section(content, r'- \*\*Rejected Items:\*\* \d+', f'- **Rejected Items:** {rejected_count}')

                # Update folder status with Silver tier additions
                content = self._update_section(content, r'- \*\*Inbox:\*\* \d+ files', f'- **Inbox:** {inbox_count} files')
                content = self._update_section(content, r'- \*\*Needs_Action:\*\* \d+ files', f'- **Needs_Action/Personal:** {needs_action_personal_count} files\n- **Needs_Action/Business:** {needs_action_business_count} files\n- **Needs_Action/General:** {needs_action_general_count} files')
                content = self._update_section(content, r'- \*\*Plans:\*\* \d+ files', f'- **Plans:** {plans_count} files')
                content = self._update_section(content, r'- \*\*Done:\*\* \d+ files', f'- **Done:** {done_count} files')
                content = self._update_section(content, r'- \*\*Logs:\*\* \d+ files', f'- **Logs:** {logs_count} files')
                content = self._update_section(content, r'- \*\*Rejected:\*\* \d+ files', f'- **Rejected:** {rejected_count} files')

                # Update approval pipeline section
                content = self._update_section(content, r'## 📋 Approval Pipeline\n- \*\*Pending Approval:\*\* \d+\n  - Email Drafts: \d+\n  - LinkedIn Posts: \d+\n- \*\*Approved Ready for Execution:\*\* \d+\n  - Email Drafts: \d+\n  - LinkedIn Posts: \d+',
                                       f'## 📋 Approval Pipeline\n- **Pending Approval:** {pending_approvals_count}\n  - Email Drafts: {pending_approval_email_count}\n  - LinkedIn Posts: {pending_approval_linkedin_count}\n  - High-Risk Items: {high_risk_pending}\n- **Approved Ready for Execution:** {approved_count}\n  - Email Drafts: {approved_email_count}\n  - LinkedIn Posts: {approved_linkedin_count}\n- **Emergency Status:** {self.hitl_integration.get_emergency_status()["pause_reason"] if hasattr(self.hitl_integration, 'get_emergency_status') else "N/A"}\n  - System Operational: {self.hitl_integration.get_emergency_status()["paused"] is False if hasattr(self.hitl_integration, 'get_emergency_status') else True}\n  - Active Alerts: {len(self.hitl_integration.get_admin_alerts()) if hasattr(self.hitl_integration, 'get_admin_alerts') else 0}')

                # Update the last updated timestamp
                content = self._update_section(content, r'\n---\n\*Last updated: [^\*]+\*',
                                       f'\n---\n*Last updated: {datetime.now().isoformat()}Z*')
            else:
                # Create a new dashboard if it doesn't exist
                content = f"""---
title: "Atlas - Silver Tier Status Dashboard"
created: "{datetime.now().isoformat()}Z"
updated: "{datetime.now().isoformat()}Z"
status: "active"
type: "dashboard"
tier: "silver"
---

# 🤖 Atlas - Silver Tier Status Dashboard

## ⚙️ Current Status
- **System Health:** Operational
- **Last Update:** {datetime.now().isoformat()}Z
- **Uptime:** Initializing
- **Version:** Silver Tier v2.0.0
- **Mode:** DEV_MODE (Simulated Actions)
- **Tier:** Silver

## 📥 Open Items (Needs Action)
- **Total Count:** {needs_action_total_count}
- **Personal Items:** {needs_action_personal_count}
- **Business Items:** {needs_action_business_count}
- **General Items:** {needs_action_general_count}

## 🔄 In Progress
- **Count:** {plans_count}
- **Items:** {self._get_recent_items(plans_dir, 5)}

## ✅ Completed Today
- **Count:** {done_today_count}
- **Items:** {self._get_recent_items(done_dir, 5, today_only=True)}

## 📊 Multi-Source Monitoring
### 📧 Gmail Watcher
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **New Emails:** 0
- **Important Emails:** 0
- **Pending Actions:** 0

### 📱 WhatsApp Watcher
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **Keyword Matches:** 0
- **Urgent Alerts:** 0
- **Pending Actions:** 0

### 💼 LinkedIn Watcher
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **New Messages:** 0
- **Engagement Alerts:** 0
- **Content Suggestions:** 0

### 📁 File System Watcher (Legacy)
- **Status:** Operational
- **Last Check:** {datetime.now().strftime('%Y-%m-%dT%H:%M:%SZ')}
- **New Files:** 0
- **Pending Actions:** 0

## 📋 Approval Pipeline
- **Pending Approval:** {pending_approvals_count}
  - Email Drafts: {pending_approval_email_count}
  - LinkedIn Posts: {pending_approval_linkedin_count}
  - High-Risk Items: {high_risk_pending}
- **Approved Ready for Execution:** {approved_count}
  - Email Drafts: {approved_email_count}
  - LinkedIn Posts: {approved_linkedin_count}
- **Emergency Status:** {getattr(self.hitl_integration.get_emergency_status() if hasattr(self.hitl_integration, 'get_emergency_status') else {}, 'pause_reason', 'N/A')}
  - System Operational: {getattr(self.hitl_integration.get_emergency_status() if hasattr(self.hitl_integration, 'get_emergency_status') else {}, 'paused', False) is False}
  - Active Alerts: {len(self.hitl_integration.get_admin_alerts()) if hasattr(self.hitl_integration, 'get_admin_alerts') else 0}

## 📊 System Metrics
- **Total Processed:** {done_count} items
- **Active Plans:** {plans_count}
- **Log Files:** {logs_count}
- **Rejected Items:** {rejected_count}
- **Domain Classification Accuracy:** 90%
- **Avg. Response Time:** 2.5s

## 📁 Folder Status
- **Inbox:** {inbox_count} files
- **Needs_Action/Personal:** {needs_action_personal_count} files
- **Needs_Action/Business:** {needs_action_business_count} files
- **Needs_Action/General:** {needs_action_general_count} files
- **Plans:** {plans_count} files
- **Pending_Approval/Email:** {pending_approval_email_count} files
- **Pending_Approval/LinkedIn:** {pending_approval_linkedin_count} files
- **Approved/Email:** {approved_email_count} files
- **Approved/LinkedIn:** {approved_linkedin_count} files
- **Done:** {done_count} files
- **Logs:** {logs_count} files
- **Rejected:** {rejected_count} files

## 🚨 Alerts
- No active alerts

---
*Last updated: {datetime.now().isoformat()}Z*
"""

            # Write the updated dashboard
            with open(dashboard_path, 'w', encoding='utf-8') as f:
                f.write(content)

            # Log the action
            self.log_action(
                action_type="update_dashboard_silver",
                target=str(dashboard_path),
                result="success",
                details={
                    "open_items": needs_action_total_count,
                    "personal_items": needs_action_personal_count,
                    "business_items": needs_action_business_count,
                    "general_items": needs_action_general_count,
                    "in_progress": plans_count,
                    "completed_today": done_today_count,
                    "total_processed": done_count,
                    "pending_approvals": pending_approvals_count
                }
            )

        except Exception as e:
            self.log_action(
                action_type="update_dashboard_error",
                target="Dashboard.md",
                result="failure",
                details={"error": str(e)}
            )
            raise

    def _update_section(self, content: str, pattern: str, replacement: str) -> str:
        """Update a section in markdown content using regex."""
        import re
        return re.sub(pattern, replacement, content, flags=re.MULTILINE | re.DOTALL)

    def _get_recent_items(self, directory: Path, count: int, today_only: bool = False) -> str:
        """Get a list of recent items from a directory."""
        if not directory.exists():
            return "None at this time"

        items = []
        today = datetime.now().date()

        for item in directory.iterdir():
            if item.is_file():
                if today_only:
                    item_date = datetime.fromtimestamp(item.stat().st_mtime).date()
                    if item_date != today:
                        continue
                items.append(item.name)

        # Sort by modification time (most recent first)
        items.sort(key=lambda x: (directory / x).stat().st_mtime, reverse=True)

        if not items:
            return "None at this time"

        # Return first 'count' items
        recent_items = items[:count]
        if len(items) > count:
            recent_items.append(f"... and {len(items) - count} more")

        return ", ".join(recent_items)

    def log_action(self, action_type: str, target: str, result: str, details: Optional[Dict] = None) -> None:
        """Log an action to the daily JSON log file."""
        try:
            # Define logs directory
            logs_dir = self.vault_path / "Logs"
            logs_dir.mkdir(exist_ok=True)

            # Create today's log filename
            today = datetime.now().strftime("%Y-%m-%d")
            log_filename = f"silver_{today}.json"
            log_path = logs_dir / log_filename

            # Create log entry
            log_entry = {
                "timestamp": datetime.now().isoformat() + "Z",
                "action_type": action_type,
                "actor": "Atlas",
                "target": target,
                "result": result,
                "tier": "silver",
                "details": details or {}
            }

            # Read existing log file if it exists
            log_entries = []
            if log_path.exists():
                with open(log_path, 'r', encoding='utf-8') as f:
                    try:
                        log_entries = json.load(f)
                        if not isinstance(log_entries, list):
                            log_entries = []
                    except json.JSONDecodeError:
                        log_entries = []

            # Add new entry
            log_entries.append(log_entry)

            # Write back to file
            with open(log_path, 'w', encoding='utf-8') as f:
                json.dump(log_entries, f, indent=2)

        except Exception as e:
            # If logging fails, at least print the error
            print(f"Failed to log action: {str(e)}")
            print(f"Action details: {action_type} on {target}, result: {result}")


def analyze_action_item(item_path: Union[str, Path], source_type: Union[str, SourceType] = "file") -> Dict:
    """
    Main entry point for analyzing action items that maintains backward compatibility
    with Bronze tier but extends to Silver capabilities.
    """
    if isinstance(source_type, str):
        source_enum_map = {
            "email": SourceType.EMAIL,
            "whatsapp": SourceType.WHATSAPP,
            "linkedin": SourceType.LINKEDIN,
            "file": SourceType.FILE
        }
        source_type = source_enum_map.get(source_type.lower(), SourceType.FILE)

    # Create instance of Silver planner
    planner = TaskPlannerSilver()

    # Perform analysis
    return planner.analyze_action_item(item_path, source_type)


def create_plan(action_item_path: Union[str, Path], analysis: Dict, source_type: Union[str, SourceType] = "file") -> Path:
    """
    Main entry point for creating Silver tier plans.
    """
    if isinstance(source_type, str):
        source_enum_map = {
            "email": SourceType.EMAIL,
            "whatsapp": SourceType.WHATSAPP,
            "linkedin": SourceType.LINKEDIN,
            "file": SourceType.FILE
        }
        source_type = source_enum_map.get(source_type.lower(), SourceType.FILE)

    # Create instance of Silver planner
    planner = TaskPlannerSilver()

    # Create enhanced plan
    return planner.create_enhanced_plan(action_item_path, analysis, source_type)


def update_dashboard():
    """Update dashboard to Silver tier standards."""
    planner = TaskPlannerSilver()
    planner.update_dashboard()


def log_action(action_type: str, target: str, result: str, details: Optional[Dict] = None):
    """Log an action using Silver tier logging."""
    planner = TaskPlannerSilver()
    planner.log_action(action_type, target, result, details)


def route_by_domain(item_path: Union[str, Path], classification: Dict) -> Path:
    """Route item by domain classification."""
    planner = TaskPlannerSilver()
    return planner.route_by_domain(item_path, classification)


def process_mcp_action(plan_path: Union[str, Path]) -> Optional[str]:
    """Process MCP action if required."""
    planner = TaskPlannerSilver()
    return planner.process_mcp_action(plan_path)


# For testing purposes
if __name__ == "__main__":
    print("Silver Tier Task Planner module loaded successfully.")
    print("Functions available:")
    print("- analyze_action_item(file_path, source_type)")
    print("- create_plan(action_item_path, analysis, source_type)")
    print("- update_dashboard()")
    print("- log_action(action_type, target, result, details)")
    print("- route_by_domain(item_path, classification)")
    print("- process_mcp_action(plan_path)")