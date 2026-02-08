"""Tests for the AuditLogger class in services/audit_logger.py.

Verifies URL sanitization, payload redaction, the timed() context manager,
and that each category of event method logs to the correct named logger with
the correct event type and base fields.
"""

import logging
import time

import pytest

from app.services.audit_logger import AuditLogger


def _make_audit_logger() -> AuditLogger:
    """Creates an AuditLogger instance with test values.

    Returns:
        An AuditLogger scoped to test session/user/product/trace.
    """
    return AuditLogger(
        session_id="sess-001",
        user_id="user-test",
        product="test_product",
        trace_id="tr-abc123def456",
    )


# =============================================================================
# Base fields tests
# =============================================================================


class TestBaseFields:
    """Tests for the _base_fields() method."""

    def test_base_fields_includes_all_context(self) -> None:
        """_base_fields() returns session_id, user_id, product, trace_id."""
        audit = _make_audit_logger()
        fields = audit._base_fields()

        assert fields["session_id"] == "sess-001"
        assert fields["user_id"] == "user-test"
        assert fields["product"] == "test_product"
        assert fields["trace_id"] == "tr-abc123def456"


# =============================================================================
# Sanitization tests
# =============================================================================


class TestSanitizeUrl:
    """Tests for the _sanitize_url() static method."""

    def test_strips_credentials_from_url(self) -> None:
        """Removes user:pass@ from a URL with embedded credentials."""
        url = "https://admin:secret123@jira.example.com/rest/api/2"
        result = AuditLogger._sanitize_url(url)
        assert result == "https://jira.example.com/rest/api/2"

    def test_preserves_url_without_credentials(self) -> None:
        """Returns the URL unchanged when no @ is present."""
        url = "https://jira.example.com/rest/api/2"
        result = AuditLogger._sanitize_url(url)
        assert result == url

    def test_handles_url_with_at_in_path(self) -> None:
        """Handles URLs where @ appears after the authority portion."""
        url = "https://user:pass@host.com/path@work"
        result = AuditLogger._sanitize_url(url)
        # Should strip user:pass@ and keep the rest including path@work
        assert "user:pass" not in result
        assert "host.com" in result

    def test_strips_credentials_no_scheme(self) -> None:
        """Handles URLs without a scheme prefix."""
        url = "user:pass@host.com/path"
        result = AuditLogger._sanitize_url(url)
        assert result == "host.com/path"


class TestSanitizePayload:
    """Tests for the _sanitize_payload() static method."""

    def test_redacts_password_key(self) -> None:
        """Keys containing 'password' are redacted."""
        payload = {"username": "admin", "password": "secret123"}
        result = AuditLogger._sanitize_payload(payload)
        assert result["username"] == "admin"
        assert result["password"] == "***REDACTED***"

    def test_redacts_token_key(self) -> None:
        """Keys containing 'token' are redacted."""
        payload = {"api_token": "tok-abc123", "data": "safe"}
        result = AuditLogger._sanitize_payload(payload)
        assert result["api_token"] == "***REDACTED***"
        assert result["data"] == "safe"

    def test_redacts_api_key(self) -> None:
        """Keys containing 'api_key' are redacted."""
        payload = {"api_key": "key-xyz", "name": "test"}
        result = AuditLogger._sanitize_payload(payload)
        assert result["api_key"] == "***REDACTED***"

    def test_redacts_secret_key(self) -> None:
        """Keys containing 'secret' are redacted."""
        payload = {"client_secret": "s3cret!", "client_id": "app1"}
        result = AuditLogger._sanitize_payload(payload)
        assert result["client_secret"] == "***REDACTED***"
        assert result["client_id"] == "app1"

    def test_redacts_authorization_key(self) -> None:
        """Keys containing 'authorization' are redacted."""
        payload = {"authorization": "Bearer tok123", "body": "data"}
        result = AuditLogger._sanitize_payload(payload)
        assert result["authorization"] == "***REDACTED***"
        assert result["body"] == "data"

    def test_case_insensitive_matching(self) -> None:
        """Sensitive key detection is case-insensitive."""
        payload = {"Password": "secret", "API_TOKEN": "tok"}
        result = AuditLogger._sanitize_payload(payload)
        assert result["Password"] == "***REDACTED***"
        assert result["API_TOKEN"] == "***REDACTED***"

    def test_does_not_modify_original(self) -> None:
        """Sanitization returns a new dict; the original is unchanged."""
        payload = {"password": "secret", "data": "safe"}
        result = AuditLogger._sanitize_payload(payload)
        assert payload["password"] == "secret"
        assert result["password"] == "***REDACTED***"


# =============================================================================
# Timed context manager tests
# =============================================================================


class TestTimed:
    """Tests for the timed() context manager."""

    def test_returns_positive_latency(self) -> None:
        """timed() yields a dict with a positive latency_ms after the block."""
        with AuditLogger.timed("test_operation") as timing:
            time.sleep(0.01)  # Sleep 10ms to ensure measurable latency

        assert timing["latency_ms"] > 0

    def test_latency_is_roughly_correct(self) -> None:
        """Measured latency is approximately the sleep duration."""
        with AuditLogger.timed("sleep_test") as timing:
            time.sleep(0.05)  # 50ms

        # Should be at least 40ms and less than 200ms (generous bounds)
        assert 40 < timing["latency_ms"] < 200

    def test_includes_label(self) -> None:
        """The yielded dict includes the label passed to timed()."""
        with AuditLogger.timed("my_label") as timing:
            pass

        assert timing["label"] == "my_label"

    def test_latency_set_even_on_exception(self) -> None:
        """Latency is set even if the timed block raises an exception."""
        timing_ref: dict = {}
        try:
            with AuditLogger.timed("error_op") as timing:
                timing_ref = timing
                raise RuntimeError("test error")
        except RuntimeError:
            pass

        assert timing_ref["latency_ms"] > 0


# =============================================================================
# Agent event method tests
# =============================================================================


class TestAgentEvents:
    """Tests that agent audit methods log to the agent_audit logger."""

    def test_llm_request_logs_to_agent_audit(self, caplog: pytest.LogCaptureFixture) -> None:
        """llm_request() emits to the agent_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.DEBUG, logger="agent_audit"):
            audit.llm_request("orchestrator", "gemini-2.0-flash", [{"role": "user"}])

        assert len(caplog.records) == 1
        event_data = caplog.records[0].event_data
        assert event_data["event"] == "agent.llm_request"
        assert event_data["agent_name"] == "orchestrator"
        assert event_data["session_id"] == "sess-001"

    def test_llm_response_logs_to_agent_audit(self, caplog: pytest.LogCaptureFixture) -> None:
        """llm_response() emits to the agent_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.DEBUG, logger="agent_audit"):
            audit.llm_response(
                "orchestrator", "gemini-2.0-flash", "Hello!", {"total": 100}, 250.0,
            )

        assert len(caplog.records) == 1
        event_data = caplog.records[0].event_data
        assert event_data["event"] == "agent.llm_response"
        assert event_data["latency_ms"] == 250.0

    def test_agent_transfer_logs_to_agent_audit(self, caplog: pytest.LogCaptureFixture) -> None:
        """agent_transfer() emits to the agent_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.DEBUG, logger="agent_audit"):
            audit.agent_transfer("orchestrator", "validator", "needs validation")

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "agent.transfer"
        assert event_data["source"] == "orchestrator"
        assert event_data["target"] == "validator"

    def test_tool_call_logs_to_agent_audit(self, caplog: pytest.LogCaptureFixture) -> None:
        """tool_call() emits to the agent_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.DEBUG, logger="agent_audit"):
            audit.tool_call("orchestrator", "store_answer", {"q_id": "q1"})

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "agent.tool_call"
        assert event_data["tool_name"] == "store_answer"

    def test_tool_result_logs_to_agent_audit(self, caplog: pytest.LogCaptureFixture) -> None:
        """tool_result() emits to the agent_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.DEBUG, logger="agent_audit"):
            audit.tool_result("orchestrator", "store_answer", "ok", 12.5, True)

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "agent.tool_result"
        assert event_data["success"] is True
        assert event_data["latency_ms"] == 12.5

    def test_validation_decision_logs_to_agent_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """validation_decision() emits to the agent_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.DEBUG, logger="agent_audit"):
            audit.validation_decision(
                "q1", "My answer", "pass", 1, {"guideline": "Be specific"}, None,
            )

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "agent.validation_decision"
        assert event_data["question_id"] == "q1"
        assert event_data["result"] == "pass"


# =============================================================================
# Conversation event method tests
# =============================================================================


class TestConversationEvents:
    """Tests that conversation audit methods log to the conversation_audit logger."""

    def test_user_message_logs_to_conversation_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """user_message() emits to the conversation_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="conversation_audit"):
            audit.user_message("Hello, I need help", {"id": "q1", "text": "Describe your issue"})

        assert len(caplog.records) == 1
        event_data = caplog.records[0].event_data
        assert event_data["event"] == "conversation.user_message"
        assert event_data["message_text"] == "Hello, I need help"

    def test_assistant_message_logs_to_conversation_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """assistant_message() emits to the conversation_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="conversation_audit"):
            audit.assistant_message("Thank you", "orchestrator", False)

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "conversation.assistant_message"
        assert event_data["responding_agent"] == "orchestrator"
        assert event_data["is_retry"] is False

    def test_session_start_logs_to_conversation_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """session_start() emits to the conversation_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="conversation_audit"):
            audit.session_start(total_questions=10)

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "conversation.session_start"
        assert event_data["total_questions"] == 10

    def test_session_complete_logs_to_conversation_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """session_complete() emits to the conversation_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="conversation_audit"):
            audit.session_complete("submitted", ticket_id="PROJ-123")

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "conversation.session_complete"
        assert event_data["outcome"] == "submitted"
        assert event_data["ticket_id"] == "PROJ-123"


# =============================================================================
# Platform event method tests
# =============================================================================


class TestPlatformEvents:
    """Tests that platform audit methods log to the platform_audit logger."""

    def test_platform_request_logs_to_platform_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """platform_request() emits to the platform_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="platform_audit"):
            audit.platform_request(
                "jira", "POST", "https://jira.example.com/rest/api/2/issue",
                {"summary": "New ticket", "password": "secret"},
            )

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "platform.request"
        assert event_data["platform_type"] == "jira"
        assert event_data["method"] == "POST"
        # Verify payload was sanitized
        assert event_data["payload"]["password"] == "***REDACTED***"
        assert event_data["payload"]["summary"] == "New ticket"

    def test_platform_request_sanitizes_url(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """platform_request() strips credentials from the URL."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="platform_audit"):
            audit.platform_request(
                "jira", "POST", "https://user:pass@jira.example.com/api",
                {"data": "test"},
            )

        event_data = caplog.records[0].event_data
        assert "user:pass" not in event_data["url"]
        assert "jira.example.com" in event_data["url"]

    def test_platform_response_logs_to_platform_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """platform_response() emits to the platform_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="platform_audit"):
            audit.platform_response("jira", 201, {"key": "PROJ-123"}, 450.0)

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "platform.response"
        assert event_data["status_code"] == 201
        assert event_data["latency_ms"] == 450.0

    def test_platform_submission_logs_to_platform_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """platform_submission() emits to the platform_audit logger."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.INFO, logger="platform_audit"):
            audit.platform_submission("jira", "PROJ-123", "https://jira.example.com/PROJ-123")

        event_data = caplog.records[0].event_data
        assert event_data["event"] == "platform.submission"
        assert event_data["ticket_id"] == "PROJ-123"

    def test_platform_error_logs_to_platform_audit(
        self, caplog: pytest.LogCaptureFixture,
    ) -> None:
        """platform_error() emits to the platform_audit logger at ERROR level."""
        audit = _make_audit_logger()
        with caplog.at_level(logging.ERROR, logger="platform_audit"):
            audit.platform_error("jira", "Connection refused", 503)

        assert len(caplog.records) == 1
        event_data = caplog.records[0].event_data
        assert event_data["event"] == "platform.error"
        assert event_data["status_code"] == 503
        assert caplog.records[0].levelno == logging.ERROR
