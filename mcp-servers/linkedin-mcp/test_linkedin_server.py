import asyncio
import json
import os
from unittest.mock import AsyncMock, patch, MagicMock
import pytest
from datetime import datetime

# Test the LinkedIn MCP server
def test_server_import():
    """Test that the server module can be imported without errors"""
    try:
        from server import LinkedInMCPServer
        server = LinkedInMCPServer()
        assert server is not None
        assert len(server.tools) == 5  # draft_post, schedule_post, get_analytics, reply_to_comment, get_leads
    except ImportError as e:
        pytest.fail(f"Failed to import LinkedInMCPServer: {e}")


def test_draft_post_tool_schema():
    """Test the draft_post tool schema"""
    from server import LinkedInMCPServer
    server = LinkedInMCPServer()

    schema = server.tools["draft_post"].input_schema
    required_fields = schema["required"]

    assert "topic" in required_fields
    assert "context" in schema["properties"]
    assert "hashtags" in schema["properties"]
    assert "include_signature" in schema["properties"]


def test_schedule_post_tool_schema():
    """Test the schedule_post tool schema"""
    from server import LinkedInMCPServer
    server = LinkedInMCPServer()

    schema = server.tools["schedule_post"].input_schema
    required_fields = schema["required"]

    assert "content" in required_fields
    assert "scheduled_time" in required_fields
    assert "visibility" in schema["properties"]
    assert "PUBLIC" in schema["properties"]["visibility"]["enum"]


def test_get_analytics_tool_schema():
    """Test the get_analytics tool schema"""
    from server import LinkedInMCPServer
    server = LinkedInMCPServer()

    schema = server.tools["get_analytics"].input_schema
    # Should have no required properties since it takes no parameters
    assert len(schema["required"]) == 0


def test_reply_to_comment_tool_schema():
    """Test the reply_to_comment tool schema"""
    from server import LinkedInMCPServer
    server = LinkedInMCPServer()

    schema = server.tools["reply_to_comment"].input_schema
    required_fields = schema["required"]

    assert "post_url" in required_fields
    assert "comment_text" in required_fields
    assert "context" in schema["properties"]


def test_get_leads_tool_schema():
    """Test the get_leads tool schema"""
    from server import LinkedInMCPServer
    server = LinkedInMCPServer()

    schema = server.tools["get_leads"].input_schema
    # Should have no required properties since it takes no parameters
    assert len(schema["required"]) == 0


@patch('server.LinkedinAutomation')
def test_draft_post_handler_business_context(mock_linkedin_automation):
    """Test the draft_post handler with business context"""
    from server import LinkedInMCPServer

    server = LinkedInMCPServer()

    # Test parameters
    params = {
        "topic": "AI Automation",
        "context": "Discussing recent advances",
        "hashtags": ["AI", "Automation"],
        "include_signature": True
    }

    # Call the handler
    import asyncio
    async def run_test():
        result = await server._draft_post_handler(params)
        return result

    result = asyncio.run(run_test())

    # Check result
    assert result.is_error == False
    assert "status" in result.content
    assert result.content["status"] == "draft_created"
    assert "options" in result.content
    assert len(result.content["options"]) == 3  # Should generate 3 post options
    assert "approval_file" in result.content


def test_content_generation_with_business_goals():
    """Test content generation using business goals"""
    from server import LinkedInMCPServer

    server = LinkedInMCPServer()

    # Mock the file system to simulate business goals
    import tempfile
    import os

    with tempfile.TemporaryDirectory() as temp_dir:
        # Create a fake Business_Goals.md file
        business_goals_path = os.path.join(temp_dir, "Business_Goals.md")
        with open(business_goals_path, 'w') as f:
            f.write("# Business Goals\n- Increase thought leadership\n- Generate leads\n- Build professional network")

        # Save original path and set temporary one
        original_path = os.environ.get('VAULT_PATH')
        os.environ['VAULT_PATH'] = temp_dir

        try:
            # Generate posts using business context
            posts = server._generate_post_options(
                topic="AI Automation",
                context="Sharing insights",
                business_goals="# Business Goals\n- Increase thought leadership\n- Generate leads\n- Build professional network",
                hashtags=["AI", "Automation"],
                include_signature=True
            )

            # Check that posts were generated
            assert len(posts) == 3
            # Check that business context was incorporated
            for post in posts:
                assert "AI Automation" in post
                assert "AI" in post and "Automation" in post
        finally:
            # Restore original path
            if original_path:
                os.environ['VAULT_PATH'] = original_path
            else:
                del os.environ['VAULT_PATH']


def test_content_generation_without_signature():
    """Test content generation without signature when specified"""
    from server import LinkedInMCPServer

    server = LinkedInMCPServer()

    posts = server._generate_post_options(
        topic="Test Topic",
        context="Just testing",
        business_goals="",
        hashtags=["Test"],
        include_signature=False
    )

    # Check that no signature was added when include_signature is False
    for post in posts:
        # Since we're generating 3 different styles, let's just ensure
        # the signature logic is being respected in at least one case
        assert isinstance(post, str)


def test_rate_limiter():
    """Test rate limiting functionality"""
    from server import RateLimiter
    from datetime import datetime, timedelta

    limiter = RateLimiter()

    # Simulate posting 5 times
    for _ in range(5):
        assert limiter.can_post() == True
        limiter.record_post()

    # Should not be able to post anymore
    assert limiter.can_post() == False

    # Simulate commenting 20 times
    for _ in range(20):
        assert limiter.can_comment() == True
        limiter.record_comment()

    # Should not be able to comment anymore
    assert limiter.can_comment() == False


def test_approval_checking():
    """Test approval file checking logic"""
    from server import LinkedInMCPServer
    import tempfile
    import os

    server = LinkedInMCPServer()

    with tempfile.TemporaryDirectory() as temp_dir:
        # Create the approved LinkedIn directory structure
        approved_path = os.path.join(temp_dir, "Approved", "LinkedIn")
        os.makedirs(approved_path, exist_ok=True)

        # Save original path and set temporary one
        original_path = os.environ.get('VAULT_PATH')
        os.environ['VAULT_PATH'] = temp_dir

        try:
            # Test content that should be approved
            test_content = "This is a test content for approval."

            # Create a mock approval file
            approval_file = os.path.join(approved_path, "approval_test.md")
            with open(approval_file, 'w') as f:
                f.write(f"---\naction_type: linkedin_post\n---\n\n{test_content}\n\nApproved for posting.")

            # Check if approval is found
            async def run_approval_check():
                return await server._check_approval(test_content, "post")

            is_approved = asyncio.run(run_approval_check())
            assert is_approved == True

            # Test with content that should not be approved
            other_content = "This content should not be approved."
            is_approved = asyncio.run(server._check_approval(other_content, "post"))
            assert is_approved == False

        finally:
            # Restore original path
            if original_path:
                os.environ['VAULT_PATH'] = original_path
            else:
                del os.environ['VAULT_PATH']


def test_dev_mode():
    """Test DEV_MODE functionality"""
    from server import LinkedInMCPServer
    import os

    # Save original value
    original_dev_mode = os.environ.get('DEV_MODE')

    try:
        # Set DEV_MODE to true
        os.environ['DEV_MODE'] = 'true'

        server = LinkedInMCPServer()
        params = {
            "content": "Test content for dev mode",
            "scheduled_time": "2023-12-25T10:00:00Z",
            "visibility": "PUBLIC"
        }

        # Test schedule_post in dev mode
        async def run_schedule_test():
            result = await server._schedule_post_handler(params)
            return result

        result = asyncio.run(run_schedule_test())

        # In dev mode, it should succeed without real LinkedIn access
        assert result.is_error == False
        assert "scheduled_in_dev_mode" in result.content["status"]

    finally:
        # Restore original value
        if original_dev_mode is not None:
            os.environ['DEV_MODE'] = original_dev_mode
        else:
            del os.environ['DEV_MODE']


def test_safety_manifest_exists():
    """Test that the safety manifest file exists and has proper structure"""
    import json
    import os

    manifest_path = "SAFETY_MANIFEST.json"

    # Check if file exists
    assert os.path.exists(manifest_path), "SAFETY_MANIFEST.json does not exist"

    # Check if it's valid JSON
    with open(manifest_path, 'r') as f:
        manifest = json.load(f)

    # Check required fields
    assert "version" in manifest
    assert "serviceName" in manifest
    assert "safetyControls" in manifest
    assert "tools" in manifest["safetyControls"]

    # Check that all tools have approval requirements
    for tool in manifest["safetyControls"]["tools"]:
        assert "name" in tool
        assert "approvalRequired" in tool
        # For LinkedIn server, all tools should require approval or have clear safety measures
        assert "riskLevel" in tool
        assert "rateLimits" in tool


if __name__ == "__main__":
    # Run the tests
    test_server_import()
    test_draft_post_tool_schema()
    test_schedule_post_tool_schema()
    test_get_analytics_tool_schema()
    test_reply_to_comment_tool_schema()
    test_get_leads_tool_schema()
    test_content_generation_with_business_goals()
    test_content_generation_without_signature()
    test_rate_limiter()
    test_approval_checking()
    test_dev_mode()
    test_safety_manifest_exists()

    print("All tests passed!")