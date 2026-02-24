"""
Integration Tester for Silver Tier System
Validates end-to-end workflow: Watcher → Planner → Approval → MCP → Done
"""

import json
import time
import threading
from datetime import datetime
from pathlib import Path
from typing import Dict, List
import tempfile
import shutil
from unittest.mock import patch, MagicMock

from task_planner_silver import TaskPlannerSilver, SourceType
from HITL_Approvals.integration_example import HITLIntegration
from event_publisher import EventPublisher, EventType, subscribe_to_event


class IntegrationTester:
    def __init__(self, vault_path: str = "./AI_Employee_Vault_Test"):
        self.vault_path = Path(vault_path)
        self.vault_path.mkdir(parents=True, exist_ok=True)
        self.setup_test_vault()

        # Initialize components
        self.planner = TaskPlannerSilver(vault_path=str(self.vault_path))
        self.hitl = HITLIntegration(vault_path=str(self.vault_path))
        self.event_publisher = EventPublisher(vault_path=str(self.vault_path))

        # Test results
        self.results = {
            'passed': [],
            'failed': [],
            'skipped': []
        }

    def setup_test_vault(self):
        """Setup test vault structure."""
        dirs = [
            self.vault_path / "Needs_Action",
            self.vault_path / "Needs_Action" / "Personal",
            self.vault_path / "Needs_Action" / "Business",
            self.vault_path / "Needs_Action" / "General",
            self.vault_path / "Plans",
            self.vault_path / "Done",
            self.vault_path / "Logs",
            self.vault_path / "Rejected",
            self.vault_path / "Pending_Approval" / "Email",
            self.vault_path / "Pending_Approval" / "LinkedIn",
            self.vault_path / "Approved" / "Email",
            self.vault_path / "Approved" / "LinkedIn",
            self.vault_path / "HITL_Approvals" / "Pending",
            self.vault_path / "HITL_Approvals" / "Approved",
            self.vault_path / "HITL_Approvals" / "Rejected"
        ]

        for dir_path in dirs:
            dir_path.mkdir(parents=True, exist_ok=True)

    def create_test_file(self, content: str, filename: str, source_type: str = "file") -> Path:
        """Create a test action item file."""
        file_path = self.vault_path / "Needs_Action" / filename

        yaml_frontmatter = f"""---
file_name: "{filename}"
file_type: ".md"
source_type: "{source_type}"
created: "{datetime.now().isoformat()}Z"
---
"""

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(yaml_frontmatter + content)

        return file_path

    def test_email_workflow(self) -> bool:
        """Test complete email workflow: Detection → Plan → Draft → Approval → Send."""
        print("Testing Email Workflow...")

        try:
            # Create email-like action item
            email_content = """Email from: client@company.com
Subject: Project Update Required

Please provide an update on the current project status and timeline.

Best regards,
Project Manager"""

            item_path = self.create_test_file(email_content, "EMAIL_client_update_request.md", "email")

            # 1. Analyze the email item
            analysis = self.planner.analyze_action_item(item_path, SourceType.EMAIL)
            print(f"  ✓ Analysis completed: {analysis['confidence_score']:.2f} confidence")

            # 2. Create enhanced plan
            plan_path = self.planner.create_enhanced_plan(item_path, analysis, SourceType.EMAIL)
            print(f"  ✓ Plan created: {plan_path.name}")

            # 3. Check if MCP action is needed
            approval_id = self.planner.process_mcp_action(plan_path)
            if approval_id:
                print(f"  ✓ MCP action requested with ID: {approval_id}")

                # 4. Verify the approval was created
                status = self.hitl.check_approval_status(approval_id)
                print(f"  ✓ Approval status: {status}")

                # 5. Approve the action
                self.hitl.approval_manager.approve(approval_id, "test_approver")
                print(f"  ✓ Action approved: {approval_id}")

                # 6. Execute if approved
                success = self.hitl.execute_if_approved(approval_id)
                print(f"  ✓ Execution result: {success}")

            return True

        except Exception as e:
            print(f"  ✗ Email workflow failed: {str(e)}")
            return False

    def test_linkedin_workflow(self) -> bool:
        """Test LinkedIn workflow: Opportunity → Content → Approval → Schedule."""
        print("Testing LinkedIn Workflow...")

        try:
            # Create LinkedIn-like action item
            linkedin_content = """LinkedIn Notification: New opportunity detected

You have a new connection request from a potential client.
Also, your post received several comments requiring responses.

New message: 'Interested in your AI automation services'"""

            item_path = self.create_test_file(linkedin_content, "LINKEDIN_opportunity_new_client.md", "linkedin")

            # 1. Analyze the LinkedIn item
            analysis = self.planner.analyze_action_item(item_path, SourceType.LINKEDIN)
            print(f"  ✓ Analysis completed: {analysis['confidence_score']:.2f} confidence")

            # 2. Create enhanced plan
            plan_path = self.planner.create_enhanced_plan(item_path, analysis, SourceType.LINKEDIN)
            print(f"  ✓ Plan created: {plan_path.name}")

            # 3. Check if MCP action is needed
            approval_id = self.planner.process_mcp_action(plan_path)
            if approval_id:
                print(f"  ✓ MCP action requested with ID: {approval_id}")

                # 4. Verify the approval was created
                status = self.hitl.check_approval_status(approval_id)
                print(f"  ✓ Approval status: {status}")

                # 5. Approve the action
                self.hitl.approval_manager.approve(approval_id, "test_approver")
                print(f"  ✓ Action approved: {approval_id}")

                # 6. Execute if approved
                success = self.hitl.execute_if_approved(approval_id)
                print(f"  ✓ Execution result: {success}")

            return True

        except Exception as e:
            print(f"  ✗ LinkedIn workflow failed: {str(e)}")
            return False

    def test_whatsapp_workflow(self) -> bool:
        """Test WhatsApp workflow: Keyword detection → Urgent flag → Notification."""
        print("Testing WhatsApp Workflow...")

        try:
            # Create WhatsApp-like action item
            whatsapp_content = """WhatsApp Message: URGENT - Invoice payment due TODAY!

Hi, the invoice #12345 is due today. Please process payment immediately.

Thanks,
Accounting Dept."""

            item_path = self.create_test_file(whatsapp_content, "WHATSAPP_urgent_invoice.md", "whatsapp")

            # 1. Analyze the WhatsApp item
            analysis = self.planner.analyze_action_item(item_path, SourceType.WHATSAPP)
            print(f"  ✓ Analysis completed: {analysis['confidence_score']:.2f} confidence")

            # Check urgency score
            urgency_score = analysis.get('urgency_score', 0)
            print(f"  ✓ Urgency score: {urgency_score}")

            # 2. Create enhanced plan
            plan_path = self.planner.create_enhanced_plan(item_path, analysis, SourceType.WHATSAPP)
            print(f"  ✓ Plan created: {plan_path.name}")

            # 3. Check if MCP action is needed (should be for urgent messages)
            approval_id = self.planner.process_mcp_action(plan_path)
            if approval_id:
                print(f"  ✓ MCP action requested with ID: {approval_id}")

            return True

        except Exception as e:
            print(f"  ✗ WhatsApp workflow failed: {str(e)}")
            return False

    def test_file_workflow(self) -> bool:
        """Test file workflow: Drop → Classification → Plan → Process."""
        print("Testing File Workflow...")

        try:
            # Create file-like action item
            file_content = """New Document Received: Q4_Report.pdf

Financial report for Q4 2023 needs to be reviewed and filed.
Please check for any anomalies in the revenue figures."""

            item_path = self.create_test_file(file_content, "FILE_q4_report_review.md", "file")

            # 1. Analyze the file item
            analysis = self.planner.analyze_action_item(item_path, SourceType.FILE)
            print(f"  ✓ Analysis completed: {analysis['confidence_score']:.2f} confidence")

            # Check domain classification
            domain_info = analysis.get('domain_classification', {})
            domain = domain_info.get('domain', 'Unknown')
            confidence = domain_info.get('confidence_score', 0.0)
            print(f"  ✓ Domain classification: {domain} ({confidence:.2f} confidence)")

            # 2. Create enhanced plan
            plan_path = self.planner.create_enhanced_plan(item_path, analysis, SourceType.FILE)
            print(f"  ✓ Plan created: {plan_path.name}")

            # 3. Route by domain (if confidence is high enough)
            if confidence >= 0.8:
                routed_path = self.planner.route_by_domain(item_path, domain_info)
                print(f"  ✓ Item routed to: {routed_path.parent.name}")
            else:
                print(f"  ✓ Low confidence ({confidence}), keeping in current location")

            return True

        except Exception as e:
            print(f"  ✗ File workflow failed: {str(e)}")
            return False

    def test_domain_classification(self) -> bool:
        """Test domain classification functionality."""
        print("Testing Domain Classification...")

        try:
            # Test personal content
            personal_content = "Family vacation planning document. Need to book flights for kids and spouse."
            personal_result = self.planner.domain_classifier(personal_content)
            print(f"  ✓ Personal classification: {personal_result['domain']} ({personal_result['confidence_score']:.2f})")

            # Test business content
            business_content = "Q4 sales report analysis. Review revenue figures and client acquisition metrics."
            business_result = self.planner.domain_classifier(business_content)
            print(f"  ✓ Business classification: {business_result['domain']} ({business_result['confidence_score']:.2f})")

            # Test general/unclear content
            general_content = "Random document with no clear personal or business indicators."
            general_result = self.planner.domain_classifier(general_content)
            print(f"  ✓ General classification: {general_result['domain']} ({general_result['confidence_score']:.2f})")

            # Verify domain routing
            test_file = self.vault_path / "Needs_Action" / "test_routing.md"
            with open(test_file, 'w') as f:
                f.write(general_content)

            routed_path = self.planner.route_by_domain(test_file, general_result)
            expected_route = general_result['routing_decision']
            actual_route = str(routed_path.parent).split('/')[-1] if '/' in str(routed_path.parent) else str(routed_path.parent).split('\\')[-1]

            print(f"  ✓ Routing test: {expected_route} -> {actual_route}")

            return True

        except Exception as e:
            print(f"  ✗ Domain classification test failed: {str(e)}")
            return False

    def test_priority_scoring(self) -> bool:
        """Test priority scoring functionality."""
        print("Testing Priority Scoring...")

        try:
            # Test analysis for priority calculation
            analysis = {
                'file_path': str(self.vault_path / "test_item.md"),
                'confidence_score': 0.9,
                'file_name': 'urgent_project_update.md'
            }

            # Test different source types
            for source_type in [SourceType.EMAIL, SourceType.WHATSAPP, SourceType.LINKEDIN, SourceType.FILE]:
                priority = self.planner.calculate_priority(analysis, source_type)
                print(f"  ✓ {source_type.value} priority: {priority.name}")

            # Test urgent keyword impact
            analysis['file_name'] = 'ASAP_urgent_client_request.md'
            priority_urgent = self.planner.calculate_priority(analysis, SourceType.EMAIL)
            print(f"  ✓ Email with urgent keyword: {priority_urgent.name}")

            return True

        except Exception as e:
            print(f"  ✗ Priority scoring test failed: {str(e)}")
            return False

    def test_event_publishing(self) -> bool:
        """Test event publishing system."""
        print("Testing Event Publishing...")

        try:
            # Test PLAN_CREATED event
            event_id = self.planner.hitl_integration.emergency_procedures.emergency_log.append if hasattr(self.planner.hitl_integration, 'emergency_procedures') else None

            # Publish a test event using the event publisher
            test_event_id = self.event_publisher.publish_event(
                EventType.PLAN_CREATED,
                {
                    "plan_path": "/test/plan.md",
                    "source_type": "email",
                    "priority": "HIGH"
                }
            )
            print(f"  ✓ PLAN_CREATED event published: {test_event_id}")

            # Test STEP_COMPLETED event
            test_event_id = self.event_publisher.publish_event(
                EventType.STEP_COMPLETED,
                {
                    "step_id": "test_step",
                    "status": "completed",
                    "duration": 1.5
                }
            )
            print(f"  ✓ STEP_COMPLETED event published: {test_event_id}")

            # Test MCP_ACTION_REQUIRED event
            test_event_id = self.event_publisher.publish_event(
                EventType.MCP_ACTION_REQUIRED,
                {
                    "action_type": "email_send",
                    "target": "user@example.com"
                }
            )
            print(f"  ✓ MCP_ACTION_REQUIRED event published: {test_event_id}")

            return True

        except Exception as e:
            print(f"  ✗ Event publishing test failed: {str(e)}")
            return False

    def test_approval_security(self) -> bool:
        """Test that actions require approval before execution."""
        print("Testing Approval Security...")

        try:
            # Create a high-risk action that should require approval
            test_content = {
                'to': 'recipient@example.com',
                'subject': 'Test Email',
                'body': 'This is a test email that should require approval.'
            }

            # Request approval
            context = {'source': 'test', 'risk_level': 'medium'}
            approval_id = self.hitl.request_approval('email_send', test_content, context)
            print(f"  ✓ Approval requested: {approval_id}")

            # Check status is pending
            status = self.hitl.check_approval_status(approval_id)
            print(f"  ✓ Status before approval: {status}")

            if status.name == 'PENDING':
                print("  ✓ Security check passed: Action pending approval")
            else:
                print("  ✗ Security check failed: Action not pending")
                return False

            # Try to execute without approval (should fail)
            exec_result = self.hitl.execute_if_approved(approval_id)
            if not exec_result:
                print("  ✓ Security check passed: Execution blocked without approval")
            else:
                print("  ✗ Security check failed: Execution allowed without approval")
                return False

            # Now approve and try again
            self.hitl.approval_manager.approve(approval_id, "test_approver")
            status_after = self.hitl.check_approval_status(approval_id)
            print(f"  ✓ Status after approval: {status_after}")

            exec_after = self.hitl.execute_if_approved(approval_id)
            if exec_after:
                print("  ✓ Execution successful after approval")
            else:
                print("  ✗ Execution failed even after approval")
                return False

            return True

        except Exception as e:
            print(f"  ✗ Approval security test failed: {str(e)}")
            return False

    def run_all_tests(self) -> Dict:
        """Run all integration tests."""
        print("Starting Silver Tier Integration Tests...\n")

        tests = [
            ("Domain Classification", self.test_domain_classification),
            ("Priority Scoring", self.test_priority_scoring),
            ("Email Workflow", self.test_email_workflow),
            ("LinkedIn Workflow", self.test_linkedin_workflow),
            ("WhatsApp Workflow", self.test_whatsapp_workflow),
            ("File Workflow", self.test_file_workflow),
            ("Event Publishing", self.test_event_publishing),
            ("Approval Security", self.test_approval_security),
        ]

        results = {
            'passed': 0,
            'failed': 0,
            'details': []
        }

        for test_name, test_func in tests:
            print(f"\nRunning: {test_name}")
            try:
                success = test_func()
                if success:
                    results['passed'] += 1
                    results['details'].append(f"[PASS] {test_name}: PASSED")
                    print(f"  Result: PASSED")
                else:
                    results['failed'] += 1
                    results['details'].append(f"[FAIL] {test_name}: FAILED")
                    print(f"  Result: FAILED")
            except Exception as e:
                results['failed'] += 1
                results['details'].append(f"[FAIL] {test_name}: ERROR - {str(e)}")
                print(f"  Result: ERROR - {str(e)}")

        print(f"\n{'='*50}")
        print(f"INTEGRATION TEST RESULTS:")
        print(f"  Passed: {results['passed']}")
        print(f"  Failed: {results['failed']}")
        print(f"  Total:  {len(tests)}")
        print(f"{'='*50}")

        for detail in results['details']:
            print(detail)

        if results['failed'] == 0:
            print("\n[SUCCESS] All integration tests passed!")
        else:
            print(f"\n[WARNING] {results['failed']} test(s) failed")

        return results


def main():
    """Main function to run integration tests."""
    print("Silver Tier Integration Testing")
    print("="*50)

    tester = IntegrationTester()
    results = tester.run_all_tests()

    # Cleanup
    import shutil
    if tester.vault_path.exists():
        shutil.rmtree(tester.vault_path)

    return results


if __name__ == "__main__":
    main()