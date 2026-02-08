"""Tests for submission adapters, registry, and adapter dispatch.

Covers the adapter registry (get_adapter), JiraAdapter (with mocked
Jira client), and TestAdapter (no mocking needed).
"""

from unittest.mock import MagicMock, patch

import pytest

from app.adapters.base import SubmissionResult
from app.adapters.jira_adapter import JiraAdapter
from app.adapters.registry import get_adapter
from app.adapters.test_adapter import TestAdapter


# ---------------------------------------------------------------------------
# Fixtures — reusable test data
# ---------------------------------------------------------------------------


def _jira_platform_config() -> dict:
    """Returns a minimal Jira platform config dict for tests."""
    return {
        "project_key": "ALPHA",
        "issue_type": "Intake Request",
        "base_url": "https://test.atlassian.net",
    }


def _sample_payload() -> dict:
    """Returns a sample submission payload for tests."""
    return {
        "summary": "Test intake submission",
        "description": "## Business Problem\nTest problem description.",
        "priority": {"name": "Medium"},
        "labels": ["new-feature", "enhancement"],
    }


# ---------------------------------------------------------------------------
# Registry tests
# ---------------------------------------------------------------------------


class TestAdapterRegistry:
    """Tests for the adapter registry and get_adapter function."""

    def test_get_adapter_jira(self) -> None:
        """get_adapter('jira') returns a JiraAdapter instance."""
        adapter = get_adapter("jira")
        assert isinstance(adapter, JiraAdapter)

    def test_get_adapter_test(self) -> None:
        """get_adapter('test') returns a TestAdapter instance."""
        adapter = get_adapter("test")
        assert isinstance(adapter, TestAdapter)

    def test_get_adapter_unknown_raises_error(self) -> None:
        """get_adapter with unknown type raises ValueError with supported list."""
        with pytest.raises(ValueError, match="Unknown platform 'unknown'"):
            get_adapter("unknown")

    def test_get_adapter_error_lists_supported_platforms(self) -> None:
        """Error message from unknown platform includes supported platform names."""
        with pytest.raises(ValueError, match="Supported platforms:"):
            get_adapter("nonexistent")


# ---------------------------------------------------------------------------
# JiraAdapter tests
# ---------------------------------------------------------------------------


class TestJiraAdapter:
    """Tests for JiraAdapter with mocked Jira client."""

    @pytest.mark.asyncio
    async def test_submit_success(self) -> None:
        """submit() creates a Jira issue and returns success result."""
        adapter = JiraAdapter()
        platform_config = _jira_platform_config()
        payload = _sample_payload()

        mock_jira = MagicMock()
        mock_jira.issue_create.return_value = {"key": "ALPHA-42"}

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.submit(payload, platform_config)

        assert isinstance(result, SubmissionResult)
        assert result.success is True
        assert result.ticket_id == "ALPHA-42"
        assert result.ticket_url == "https://test.atlassian.net/browse/ALPHA-42"
        assert result.error is None

        # Verify issue_create was called with correct fields
        call_args = mock_jira.issue_create.call_args
        fields = call_args[1]["fields"] if "fields" in call_args[1] else call_args[0][0]
        assert fields["project"]["key"] == "ALPHA"
        assert fields["issuetype"]["name"] == "Intake Request"
        assert fields["summary"] == "Test intake submission"

    @pytest.mark.asyncio
    async def test_submit_failure(self) -> None:
        """submit() returns error result when Jira API fails."""
        adapter = JiraAdapter()
        platform_config = _jira_platform_config()

        mock_jira = MagicMock()
        mock_jira.issue_create.side_effect = Exception("Jira API error")

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.submit({}, platform_config)

        assert result.success is False
        assert result.ticket_id is None
        assert result.ticket_url is None
        assert "Jira API error" in result.error

    @pytest.mark.asyncio
    async def test_validate_connection_success(self) -> None:
        """validate_connection() returns True when Jira is reachable."""
        adapter = JiraAdapter()
        platform_config = _jira_platform_config()

        mock_jira = MagicMock()
        mock_jira.myself.return_value = {"name": "test-user"}

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.validate_connection(platform_config)

        assert result is True
        mock_jira.myself.assert_called_once()

    @pytest.mark.asyncio
    async def test_validate_connection_failure(self) -> None:
        """validate_connection() returns False when Jira is unreachable."""
        adapter = JiraAdapter()
        platform_config = _jira_platform_config()

        mock_jira = MagicMock()
        mock_jira.myself.side_effect = Exception("Connection refused")

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.validate_connection(platform_config)

        assert result is False


# ---------------------------------------------------------------------------
# TestAdapter tests
# ---------------------------------------------------------------------------


class TestTestAdapter:
    """Tests for TestAdapter used in demos and development."""

    @pytest.mark.asyncio
    async def test_submit_returns_success(self) -> None:
        """submit() always returns success with a fake ticket ID."""
        adapter = TestAdapter()
        payload = _sample_payload()

        result = await adapter.submit(payload, {})

        assert isinstance(result, SubmissionResult)
        assert result.success is True
        assert result.ticket_id is not None
        assert result.ticket_id.startswith("TEST-")
        assert result.error is None

    @pytest.mark.asyncio
    async def test_submit_uses_custom_prefix(self) -> None:
        """submit() uses project_key from config as ticket ID prefix."""
        adapter = TestAdapter()
        payload = _sample_payload()

        result = await adapter.submit(payload, {"project_key": "DEMO"})

        assert result.ticket_id.startswith("DEMO-")

    @pytest.mark.asyncio
    async def test_submit_url_is_none(self) -> None:
        """submit() returns None for ticket_url since no real ticket exists."""
        adapter = TestAdapter()
        result = await adapter.submit({}, {})

        assert result.ticket_url is None

    @pytest.mark.asyncio
    async def test_validate_connection_always_true(self) -> None:
        """validate_connection() always returns True for test adapter."""
        adapter = TestAdapter()
        result = await adapter.validate_connection({})

        assert result is True
