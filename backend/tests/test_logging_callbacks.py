"""Tests for ADK logging callbacks and audit logging infrastructure.

Tests the AuditLogger, stateless callback functions, attach_logging_callbacks
utility, JiraAdapter with audit logging, validation decision logging, and
concurrency safety via contextvars.
"""

import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent

from app.adapters.base import SubmissionResult
from app.adapters.jira_adapter import JiraAdapter
from app.agents.logging_callbacks import (
    _get_agent_name,
    _get_llm_times,
    _get_tool_times,
    _llm_start_times,
    _tool_start_times,
    after_model_callback,
    after_tool_callback,
    attach_logging_callbacks,
    before_model_callback,
    before_tool_callback,
)
from app.agents.validation_agent import _store_answer_tool
from app.audit_logger import AuditLogger, current_audit_logger


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mock_audit(trace_id: str = "test-trace-123") -> AuditLogger:
    """Creates an AuditLogger with mocked loggers for assertion testing.

    Args:
        trace_id: The trace ID for the audit logger.

    Returns:
        An AuditLogger with _agent_audit and _platform_audit replaced
        by MagicMocks.
    """
    audit = AuditLogger(trace_id=trace_id, session_id="test-session")
    audit._agent_audit = MagicMock()
    audit._platform_audit = MagicMock()
    return audit


def _mock_callback_context(agent_name: str = "test_agent") -> MagicMock:
    """Creates a mock CallbackContext with an agent name.

    Args:
        agent_name: The agent name to set on the mock context.

    Returns:
        A MagicMock mimicking an ADK CallbackContext.
    """
    ctx = MagicMock()
    ctx._invocation_context.agent.name = agent_name
    return ctx


def _mock_tool_context(
    agent_name: str = "test_agent",
    state: dict | None = None,
    function_call_id: str | None = None,
) -> MagicMock:
    """Creates a mock ToolContext with an agent name and state.

    Args:
        agent_name: The agent name to set on the mock context.
        state: Optional session state dict.
        function_call_id: Optional function call ID for tracking.

    Returns:
        A MagicMock mimicking an ADK ToolContext.
    """
    ctx = MagicMock()
    ctx._invocation_context.agent.name = agent_name
    ctx.state = state or {}
    ctx.function_call_id = function_call_id
    return ctx


def _mock_llm_request(
    model: str = "gemini-2.0-flash", content_count: int = 3
) -> MagicMock:
    """Creates a mock LlmRequest.

    Args:
        model: The model name.
        content_count: Number of content items to simulate.

    Returns:
        A MagicMock mimicking an ADK LlmRequest.
    """
    request = MagicMock()
    request.model = model
    request.contents = [MagicMock() for _ in range(content_count)]
    return request


def _mock_llm_response(
    model_version: str = "gemini-2.0-flash-001",
    finish_reason: str = "STOP",
) -> MagicMock:
    """Creates a mock LlmResponse.

    Args:
        model_version: The model version string.
        finish_reason: The finish reason.

    Returns:
        A MagicMock mimicking an ADK LlmResponse.
    """
    response = MagicMock()
    response.model_version = model_version
    response.finish_reason = finish_reason
    return response


def _mock_tool(name: str = "store_answer_tool") -> MagicMock:
    """Creates a mock BaseTool.

    Args:
        name: The tool name.

    Returns:
        A MagicMock mimicking an ADK BaseTool.
    """
    tool = MagicMock()
    tool.name = name
    return tool


def _base_state(**overrides) -> dict:
    """Returns a session state with answers for testing validation logging."""
    state = {
        "current_question_index": 0,
        "current_question_attempts": 1,
        "current_question_validated": False,
        "current_guidance": None,
        "total_questions": 2,
        "user_name": "Sarah",
        "user_email": "sarah@example.com",
        "answers": {},
        "config": {
            "questions": [
                {
                    "id": "q1",
                    "text": "Business problem?",
                    "type": "text",
                    "required": True,
                    "platform_field": "description",
                    "criteria": {
                        "guideline": "Describe the problem.",
                        "min_length": 50,
                    },
                },
                {
                    "id": "q2",
                    "text": "Technical requirements?",
                    "type": "text",
                    "required": True,
                    "platform_field": "tech_requirements",
                    "criteria": {"guideline": "Describe requirements."},
                },
            ],
            "platform": {"type": "test", "config": {}},
            "field_aggregation": {},
        },
    }
    state.update(overrides)
    return state


# ---------------------------------------------------------------------------
# AuditLogger tests
# ---------------------------------------------------------------------------


class TestAuditLogger:
    """Tests for the AuditLogger class."""

    def test_base_data_includes_trace_id(self) -> None:
        """Base data dict includes the trace_id."""
        audit = AuditLogger(trace_id="abc-123")

        data = audit._base_data()

        assert data["trace_id"] == "abc-123"

    def test_base_data_includes_session_id_when_set(self) -> None:
        """Base data dict includes session_id when provided."""
        audit = AuditLogger(trace_id="abc-123", session_id="sess-1")

        data = audit._base_data()

        assert data["session_id"] == "sess-1"

    def test_base_data_excludes_session_id_when_none(self) -> None:
        """Base data dict omits session_id when not provided."""
        audit = AuditLogger(trace_id="abc-123")

        data = audit._base_data()

        assert "session_id" not in data

    def test_llm_request_logs_to_agent_audit(self) -> None:
        """llm_request logs to the agent_audit logger."""
        audit = _mock_audit()

        audit.llm_request("greeter_agent", "gemini-2.0-flash", 5)

        audit._agent_audit.info.assert_called_once()
        log_data = audit._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert log_data["event"] == "llm_request"
        assert log_data["agent_name"] == "greeter_agent"
        assert log_data["model"] == "gemini-2.0-flash"
        assert log_data["message_count"] == 5
        assert log_data["trace_id"] == "test-trace-123"

    def test_llm_response_logs_latency(self) -> None:
        """llm_response logs latency and finish reason."""
        audit = _mock_audit()

        audit.llm_response("ask_agent", "gemini-2.0-flash-001", 245.3, "STOP")

        log_data = audit._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert log_data["event"] == "llm_response"
        assert log_data["latency_ms"] == 245.3
        assert log_data["finish_reason"] == "STOP"

    def test_tool_call_logs_args(self) -> None:
        """tool_call logs tool name and arguments."""
        audit = _mock_audit()

        audit.tool_call("validation_agent", "store_answer", {"q_id": "q1"})

        log_data = audit._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert log_data["event"] == "tool_call"
        assert log_data["tool_name"] == "store_answer"
        assert log_data["args"] == {"q_id": "q1"}

    def test_tool_result_logs_latency(self) -> None:
        """tool_result logs result and latency."""
        audit = _mock_audit()

        audit.tool_result(
            "validation_agent", "store_answer", {"status": "ok"}, 12.5
        )

        log_data = audit._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert log_data["event"] == "tool_result"
        assert log_data["result"] == {"status": "ok"}
        assert log_data["latency_ms"] == 12.5

    def test_agent_transfer_logs_source_and_target(self) -> None:
        """agent_transfer logs source and target agents."""
        audit = _mock_audit()

        audit.agent_transfer(
            "router_agent", "validation_agent", "substantive answer"
        )

        log_data = audit._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert log_data["event"] == "agent_transfer"
        assert log_data["source_agent"] == "router_agent"
        assert log_data["target_agent"] == "validation_agent"
        assert log_data["reason"] == "substantive answer"

    def test_validation_decision_logs_all_fields(self) -> None:
        """validation_decision logs question, result, attempt, and criteria."""
        audit = _mock_audit()

        audit.validation_decision(
            question_id="q1",
            user_response="Short response",
            result="fail",
            attempt=1,
            criteria_evaluated={"min_length": 50, "guideline": "Describe it."},
            guidance="Please provide more detail.",
        )

        log_data = audit._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert log_data["event"] == "validation_decision"
        assert log_data["question_id"] == "q1"
        assert log_data["result"] == "fail"
        assert log_data["attempt"] == 1
        assert log_data["guidance"] == "Please provide more detail."

    def test_validation_decision_truncates_long_response(self) -> None:
        """validation_decision truncates user_response to 200 chars."""
        audit = _mock_audit()

        long_response = "x" * 500
        audit.validation_decision("q1", long_response, "pass", 1, {})

        log_data = audit._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert len(log_data["user_response"]) == 200

    def test_platform_request_logs_to_platform_audit(self) -> None:
        """platform_request logs to the platform_audit logger."""
        audit = _mock_audit()

        audit.platform_request(
            "jira", "issue_create", {"project_key": "ALPHA"}
        )

        audit._platform_audit.info.assert_called_once()
        log_data = audit._platform_audit.info.call_args[1]["extra"][
            "event_data"
        ]
        assert log_data["event"] == "platform_request"
        assert log_data["platform"] == "jira"

    def test_platform_response_logs_latency(self) -> None:
        """platform_response logs status and latency."""
        audit = _mock_audit()

        audit.platform_response("jira", "issue_create", "success", 320.5)

        log_data = audit._platform_audit.info.call_args[1]["extra"][
            "event_data"
        ]
        assert log_data["event"] == "platform_response"
        assert log_data["status"] == "success"
        assert log_data["latency_ms"] == 320.5

    def test_platform_submission_logs_ticket(self) -> None:
        """platform_submission logs ticket ID and URL."""
        audit = _mock_audit()

        audit.platform_submission(
            "jira", "ALPHA-42", "https://jira.example.com/ALPHA-42"
        )

        log_data = audit._platform_audit.info.call_args[1]["extra"][
            "event_data"
        ]
        assert log_data["event"] == "platform_submission"
        assert log_data["ticket_id"] == "ALPHA-42"

    def test_platform_error_logs_at_error_level(self) -> None:
        """platform_error logs to the error level."""
        audit = _mock_audit()

        audit.platform_error("jira", "issue_create", "Connection refused")

        audit._platform_audit.error.assert_called_once()
        log_data = audit._platform_audit.error.call_args[1]["extra"][
            "event_data"
        ]
        assert log_data["event"] == "platform_error"
        assert log_data["error"] == "Connection refused"

    def test_timed_context_manager(self) -> None:
        """timed() context manager tracks elapsed time."""
        audit = AuditLogger(trace_id="test")

        with audit.timed() as timing:
            time.sleep(0.01)

        assert "elapsed_ms" in timing
        assert timing["elapsed_ms"] >= 10.0


# ---------------------------------------------------------------------------
# _get_agent_name tests
# ---------------------------------------------------------------------------


class TestGetAgentName:
    """Tests for the _get_agent_name helper."""

    def test_extracts_name_from_context(self) -> None:
        """Extracts agent name from invocation context."""
        ctx = _mock_callback_context("greeter_agent")

        assert _get_agent_name(ctx) == "greeter_agent"

    def test_returns_unknown_on_missing_attribute(self) -> None:
        """Returns 'unknown' when invocation context is not accessible."""
        ctx = MagicMock(spec=[])

        assert _get_agent_name(ctx) == "unknown"


# ---------------------------------------------------------------------------
# Stateless callback function tests
# ---------------------------------------------------------------------------


class TestBeforeModelCallback:
    """Tests for the before_model_callback function."""

    def test_logs_llm_request(self) -> None:
        """before_model_callback logs LLM request via AuditLogger."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)
        try:
            ctx = _mock_callback_context("ask_agent")
            request = _mock_llm_request("gemini-2.0-flash", 3)

            result = before_model_callback(ctx, request)

            assert result is None
            audit._agent_audit.info.assert_called_once()
            log_data = audit._agent_audit.info.call_args[1]["extra"][
                "event_data"
            ]
            assert log_data["event"] == "llm_request"
            assert log_data["agent_name"] == "ask_agent"
            assert log_data["model"] == "gemini-2.0-flash"
            assert log_data["message_count"] == 3
        finally:
            current_audit_logger.reset(token)

    def test_records_start_time(self) -> None:
        """before_model_callback records start time for latency tracking."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)
        try:
            ctx = _mock_callback_context("ask_agent")
            request = _mock_llm_request()

            before_model_callback(ctx, request)

            assert "ask_agent" in _get_llm_times()
        finally:
            current_audit_logger.reset(token)

    def test_noop_without_audit_logger(self) -> None:
        """before_model_callback is a no-op when no audit logger is set."""
        ctx = _mock_callback_context("ask_agent")
        request = _mock_llm_request()

        result = before_model_callback(ctx, request)

        assert result is None


class TestAfterModelCallback:
    """Tests for the after_model_callback function."""

    def test_logs_llm_response_with_latency(self) -> None:
        """after_model_callback logs response with calculated latency."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)
        try:
            ctx = _mock_callback_context("ask_agent")

            # Simulate a start time recorded by before_model_callback
            _get_llm_times()["ask_agent"] = time.monotonic() - 0.1
            response = _mock_llm_response("gemini-2.0-flash-001", "STOP")

            result = after_model_callback(ctx, response)

            assert result is None
            log_data = audit._agent_audit.info.call_args[1]["extra"][
                "event_data"
            ]
            assert log_data["event"] == "llm_response"
            assert log_data["agent_name"] == "ask_agent"
            assert log_data["model"] == "gemini-2.0-flash-001"
            assert log_data["latency_ms"] >= 90.0
            assert log_data["finish_reason"] == "STOP"
        finally:
            current_audit_logger.reset(token)

    def test_handles_missing_start_time(self) -> None:
        """after_model_callback works even without a recorded start time."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)
        try:
            ctx = _mock_callback_context("ask_agent")
            response = _mock_llm_response()

            result = after_model_callback(ctx, response)

            assert result is None
            log_data = audit._agent_audit.info.call_args[1]["extra"][
                "event_data"
            ]
            assert log_data["latency_ms"] == 0.0
        finally:
            current_audit_logger.reset(token)


class TestBeforeToolCallback:
    """Tests for the before_tool_callback function."""

    def test_logs_tool_call(self) -> None:
        """before_tool_callback logs tool invocation."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)
        try:
            tool = _mock_tool("store_answer_tool")
            tool_ctx = _mock_tool_context(
                "validation_agent", function_call_id="call-1"
            )

            result = before_tool_callback(tool, {"q_id": "q1"}, tool_ctx)

            assert result is None
            log_data = audit._agent_audit.info.call_args[1]["extra"][
                "event_data"
            ]
            assert log_data["event"] == "tool_call"
            assert log_data["tool_name"] == "store_answer_tool"
            assert log_data["args"] == {"q_id": "q1"}
        finally:
            current_audit_logger.reset(token)

    def test_detects_agent_transfer(self) -> None:
        """before_tool_callback logs agent transfer for transfer_to_agent."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)
        try:
            tool = _mock_tool("transfer_to_agent")
            tool_ctx = _mock_tool_context("router_agent")

            before_tool_callback(
                tool, {"agent_name": "validation_agent"}, tool_ctx
            )

            # Should have 2 log calls: tool_call + agent_transfer
            assert audit._agent_audit.info.call_count == 2
            calls = audit._agent_audit.info.call_args_list
            transfer_data = calls[1][1]["extra"]["event_data"]
            assert transfer_data["event"] == "agent_transfer"
            assert transfer_data["source_agent"] == "router_agent"
            assert transfer_data["target_agent"] == "validation_agent"
        finally:
            current_audit_logger.reset(token)


class TestAfterToolCallback:
    """Tests for the after_tool_callback function."""

    def test_logs_tool_result_with_latency(self) -> None:
        """after_tool_callback logs result with calculated latency."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)
        try:
            tool = _mock_tool("store_answer_tool")
            tool_ctx = _mock_tool_context(
                "validation_agent", function_call_id="call-1"
            )

            _get_tool_times()["call-1"] = time.monotonic() - 0.05

            result = after_tool_callback(
                tool, {"q_id": "q1"}, tool_ctx, {"status": "stored"}
            )

            assert result is None
            log_data = audit._agent_audit.info.call_args[1]["extra"][
                "event_data"
            ]
            assert log_data["event"] == "tool_result"
            assert log_data["tool_name"] == "store_answer_tool"
            assert log_data["result"] == {"status": "stored"}
            assert log_data["latency_ms"] >= 40.0
        finally:
            current_audit_logger.reset(token)


# ---------------------------------------------------------------------------
# attach_logging_callbacks tests
# ---------------------------------------------------------------------------


class TestAttachLoggingCallbacks:
    """Tests for the attach_logging_callbacks utility."""

    def test_attaches_callbacks_to_llm_agent(self) -> None:
        """Callbacks are attached to a single LlmAgent."""
        agent = LlmAgent(
            name="test_agent",
            model="gemini-2.0-flash",
        )

        attach_logging_callbacks(agent)

        assert agent.before_model_callback is before_model_callback
        assert agent.after_model_callback is after_model_callback
        assert agent.before_tool_callback is before_tool_callback
        assert agent.after_tool_callback is after_tool_callback

    def test_attaches_to_nested_llm_agents(self) -> None:
        """Callbacks are attached to LlmAgents inside SequentialAgent."""
        inner_agent = LlmAgent(
            name="inner_agent",
            model="gemini-2.0-flash",
        )
        seq_agent = SequentialAgent(
            name="seq_agent",
            sub_agents=[inner_agent],
        )

        attach_logging_callbacks(seq_agent)

        assert inner_agent.before_model_callback is before_model_callback
        assert inner_agent.after_model_callback is after_model_callback

    def test_attaches_through_loop_agents(self) -> None:
        """Callbacks are attached to LlmAgents inside LoopAgent hierarchy."""
        deep_agent = LlmAgent(
            name="deep_agent",
            model="gemini-2.0-flash",
        )
        seq = SequentialAgent(name="seq", sub_agents=[deep_agent])
        loop = LoopAgent(name="loop", sub_agents=[seq], max_iterations=5)

        attach_logging_callbacks(loop)

        assert deep_agent.before_model_callback is before_model_callback

    def test_all_agents_share_same_function_references(self) -> None:
        """All LlmAgents reference the same module-level callback functions."""
        agent_a = LlmAgent(name="a", model="gemini-2.0-flash")
        agent_b = LlmAgent(name="b", model="gemini-2.0-flash")
        root = LlmAgent(
            name="root",
            model="gemini-2.0-flash",
            sub_agents=[agent_a, agent_b],
        )

        attach_logging_callbacks(root)

        # All agents reference the same module-level functions
        assert root.before_model_callback is agent_a.before_model_callback
        assert agent_a.before_model_callback is agent_b.before_model_callback
        assert root.before_model_callback is before_model_callback


# ---------------------------------------------------------------------------
# Concurrency safety tests
# ---------------------------------------------------------------------------


class TestConcurrencySafety:
    """Tests that callbacks are safe for concurrent requests."""

    def test_timing_data_is_request_scoped(self) -> None:
        """Different requests get their own timing dicts via contextvars."""
        import contextvars

        # Simulate two "requests" with separate contexts
        audit_a = _mock_audit("trace-a")
        audit_b = _mock_audit("trace-b")

        ctx_a = contextvars.copy_context()
        ctx_b = contextvars.copy_context()

        def request_a():
            # In production, each asyncio task starts without _llm_start_times
            # set — _get_llm_times() creates a fresh dict via lazy init.
            # In tests, previous tests may have polluted the main context,
            # so we explicitly set a fresh dict to simulate a new request.
            _llm_start_times.set({})
            current_audit_logger.set(audit_a)
            before_model_callback(
                _mock_callback_context("agent_a"), _mock_llm_request()
            )
            return _get_llm_times().get("agent_a")

        def request_b():
            _llm_start_times.set({})
            current_audit_logger.set(audit_b)
            return _get_llm_times().get("agent_a")

        start_a = ctx_a.run(request_a)
        start_b = ctx_b.run(request_b)

        assert start_a is not None
        assert start_b is None  # Request B doesn't see Request A's timing

    def test_callbacks_noop_without_audit(self) -> None:
        """Callbacks do nothing when no audit logger is set."""
        ctx = _mock_callback_context("test_agent")
        request = _mock_llm_request()
        response = _mock_llm_response()
        tool = _mock_tool("test_tool")
        tool_ctx = _mock_tool_context("test_agent")

        # All should return None without any errors or side effects
        assert before_model_callback(ctx, request) is None
        assert after_model_callback(ctx, response) is None
        assert before_tool_callback(tool, {}, tool_ctx) is None
        assert after_tool_callback(tool, {}, tool_ctx, {}) is None

    def test_separate_contexts_log_to_separate_audits(self) -> None:
        """Two concurrent contexts log to their own AuditLoggers."""
        import contextvars

        audit_a = _mock_audit("trace-a")
        audit_b = _mock_audit("trace-b")

        def request_a():
            current_audit_logger.set(audit_a)
            before_model_callback(
                _mock_callback_context("agent"), _mock_llm_request()
            )

        def request_b():
            current_audit_logger.set(audit_b)
            before_model_callback(
                _mock_callback_context("agent"), _mock_llm_request()
            )

        ctx_a = contextvars.copy_context()
        ctx_b = contextvars.copy_context()

        ctx_a.run(request_a)
        ctx_b.run(request_b)

        # Each audit logger received exactly one call
        assert audit_a._agent_audit.info.call_count == 1
        assert audit_b._agent_audit.info.call_count == 1

        # Verify trace_ids are correct
        data_a = audit_a._agent_audit.info.call_args[1]["extra"]["event_data"]
        data_b = audit_b._agent_audit.info.call_args[1]["extra"]["event_data"]
        assert data_a["trace_id"] == "trace-a"
        assert data_b["trace_id"] == "trace-b"


# ---------------------------------------------------------------------------
# JiraAdapter with audit logging tests
# ---------------------------------------------------------------------------


class TestJiraAdapterAuditLogging:
    """Tests for JiraAdapter's audit logging integration."""

    @pytest.mark.asyncio
    async def test_submit_logs_platform_request_and_response(self) -> None:
        """JiraAdapter.submit logs platform_request and platform_response."""
        audit = _mock_audit()
        adapter = JiraAdapter()

        mock_jira = MagicMock()
        mock_jira.issue_create.return_value = {"key": "ALPHA-42"}

        platform_config = {
            "project_key": "ALPHA",
            "issue_type": "Task",
            "base_url": "https://jira.example.com",
        }

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.submit(
                {"description": "Test"}, platform_config, audit=audit
            )

        assert result.success is True

        # Verify platform_request was logged
        platform_calls = audit._platform_audit.info.call_args_list
        request_data = platform_calls[0][1]["extra"]["event_data"]
        assert request_data["event"] == "platform_request"
        assert request_data["platform"] == "jira"
        assert request_data["operation"] == "issue_create"

        # Verify platform_response was logged
        response_data = platform_calls[1][1]["extra"]["event_data"]
        assert response_data["event"] == "platform_response"
        assert response_data["status"] == "success"

        # Verify platform_submission was logged
        submission_data = platform_calls[2][1]["extra"]["event_data"]
        assert submission_data["event"] == "platform_submission"
        assert submission_data["ticket_id"] == "ALPHA-42"

    @pytest.mark.asyncio
    async def test_submit_logs_error_on_failure(self) -> None:
        """JiraAdapter.submit logs platform_error on failure."""
        audit = _mock_audit()
        adapter = JiraAdapter()

        mock_jira = MagicMock()
        mock_jira.issue_create.side_effect = Exception("Connection refused")

        platform_config = {
            "project_key": "ALPHA",
            "issue_type": "Task",
            "base_url": "https://jira.example.com",
        }

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.submit(
                {"description": "Test"}, platform_config, audit=audit
            )

        assert result.success is False
        audit._platform_audit.error.assert_called_once()
        error_data = audit._platform_audit.error.call_args[1]["extra"][
            "event_data"
        ]
        assert error_data["event"] == "platform_error"
        assert "Connection refused" in error_data["error"]

    @pytest.mark.asyncio
    async def test_submit_works_without_audit(self) -> None:
        """JiraAdapter.submit works normally when audit is None."""
        adapter = JiraAdapter()

        mock_jira = MagicMock()
        mock_jira.issue_create.return_value = {"key": "ALPHA-42"}

        platform_config = {
            "project_key": "ALPHA",
            "issue_type": "Task",
            "base_url": "https://jira.example.com",
        }

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.submit(
                {"description": "Test"}, platform_config
            )

        assert result.success is True
        assert result.ticket_id == "ALPHA-42"

    @pytest.mark.asyncio
    async def test_validate_connection_logs_request_and_response(
        self,
    ) -> None:
        """JiraAdapter.validate_connection logs platform audit events."""
        audit = _mock_audit()
        adapter = JiraAdapter()

        mock_jira = MagicMock()
        mock_jira.myself.return_value = {"name": "test"}

        platform_config = {"base_url": "https://jira.example.com"}

        with patch.object(adapter, "_get_client", return_value=mock_jira):
            result = await adapter.validate_connection(
                platform_config, audit=audit
            )

        assert result is True
        platform_calls = audit._platform_audit.info.call_args_list
        assert (
            platform_calls[0][1]["extra"]["event_data"]["event"]
            == "platform_request"
        )
        assert (
            platform_calls[1][1]["extra"]["event_data"]["event"]
            == "platform_response"
        )


# ---------------------------------------------------------------------------
# Validation decision logging tests
# ---------------------------------------------------------------------------


class TestValidationDecisionLogging:
    """Tests for validation decision audit logging."""

    def test_store_answer_logs_validation_pass(self) -> None:
        """_store_answer_tool logs a 'pass' validation decision."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)

        try:
            state = _base_state()
            tool_ctx = _mock_tool_context("validation_agent", state=state)

            _store_answer_tool(
                "q1",
                "A detailed business problem description.",
                True,
                tool_ctx,
            )

            log_calls = audit._agent_audit.info.call_args_list
            decision_data = log_calls[0][1]["extra"]["event_data"]
            assert decision_data["event"] == "validation_decision"
            assert decision_data["question_id"] == "q1"
            assert decision_data["result"] == "pass"
            assert decision_data["attempt"] == 2  # attempts(1) + 1
            assert "min_length" in decision_data["criteria_evaluated"]
        finally:
            current_audit_logger.reset(token)

    def test_store_answer_logs_validation_fail(self) -> None:
        """_store_answer_tool logs a 'fail' validation decision."""
        audit = _mock_audit()
        token = current_audit_logger.set(audit)

        try:
            state = _base_state(
                current_guidance="Please provide more detail."
            )
            tool_ctx = _mock_tool_context("validation_agent", state=state)

            _store_answer_tool("q1", "Short", False, tool_ctx)

            log_calls = audit._agent_audit.info.call_args_list
            decision_data = log_calls[0][1]["extra"]["event_data"]
            assert decision_data["result"] == "fail"
            assert (
                decision_data["guidance"] == "Please provide more detail."
            )
        finally:
            current_audit_logger.reset(token)

    def test_store_answer_works_without_audit(self) -> None:
        """_store_answer_tool works normally when no audit logger is set."""
        state = _base_state()
        tool_ctx = _mock_tool_context("validation_agent", state=state)

        result = _store_answer_tool("q1", "Some response", True, tool_ctx)

        assert result["status"] == "answer_stored"


# ---------------------------------------------------------------------------
# Context variable tests
# ---------------------------------------------------------------------------


class TestCurrentAuditLogger:
    """Tests for the current_audit_logger context variable."""

    def test_default_is_none(self) -> None:
        """Default value of current_audit_logger is None."""
        assert current_audit_logger.get(None) is None

    def test_set_and_get(self) -> None:
        """Can set and get the audit logger."""
        audit = AuditLogger(trace_id="test")
        token = current_audit_logger.set(audit)

        try:
            assert current_audit_logger.get() is audit
        finally:
            current_audit_logger.reset(token)

    def test_reset_restores_default(self) -> None:
        """Resetting the context variable restores the default."""
        audit = AuditLogger(trace_id="test")
        token = current_audit_logger.set(audit)
        current_audit_logger.reset(token)

        assert current_audit_logger.get(None) is None
