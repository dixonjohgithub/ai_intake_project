"""Structured audit logging for the Agentic Intake System.

Wraps the four log streams (app, agent_audit, conversation_audit,
platform_audit) with convenience methods. Each AuditLogger instance
carries a trace_id that correlates all log entries from a single
request, making it easy to filter and trace a conversation turn
across multiple agents, tools, and platform calls.

The current_audit_logger context variable provides request-scoped
access to the AuditLogger from anywhere in the async call chain
without threading it through every function signature.
"""

import contextvars
import logging
import time
from contextlib import contextmanager
from typing import Any, Generator, Optional


# Request-scoped audit logger — set by the FastAPI endpoint before processing
# a request, read by tools and adapters that need audit access without
# changing their function signatures (e.g., validation tools, submit_intake).
current_audit_logger: contextvars.ContextVar[Optional["AuditLogger"]] = (
    contextvars.ContextVar("current_audit_logger", default=None)
)


class AuditLogger:
    """Provides structured audit logging methods for the intake system.

    Each instance carries a trace_id that appears in every log entry,
    enabling end-to-end tracing of a single request across agents,
    tools, and platform calls.

    Log streams used:
        - agent_audit: LLM calls, tool calls, agent transfers, validation decisions.
        - platform_audit: Platform API requests, responses, submissions, errors.

    Args:
        trace_id: Unique identifier for the current request (e.g., UUID).
        session_id: Optional session identifier for cross-request correlation.
    """

    def __init__(self, trace_id: str, session_id: str | None = None) -> None:
        self.trace_id = trace_id
        self.session_id = session_id
        self._agent_audit = logging.getLogger("agent_audit")
        self._platform_audit = logging.getLogger("platform_audit")

    def _base_data(self) -> dict[str, Any]:
        """Returns the base log data dict with trace and session IDs.

        Returns:
            A dict with trace_id and optionally session_id.
        """
        data: dict[str, Any] = {"trace_id": self.trace_id}
        if self.session_id:
            data["session_id"] = self.session_id
        return data

    # ------------------------------------------------------------------
    # Agent audit methods — LLM calls, tools, transfers, validation
    # ------------------------------------------------------------------

    def llm_request(
        self, agent_name: str, model: str, message_count: int
    ) -> None:
        """Logs an outbound LLM request to the agent_audit stream.

        Args:
            agent_name: Name of the agent making the LLM call.
            model: Model identifier (e.g., "gemini-2.0-flash").
            message_count: Number of messages/contents in the request.
        """
        data = self._base_data()
        data.update({
            "event": "llm_request",
            "agent_name": agent_name,
            "model": model,
            "message_count": message_count,
        })
        self._agent_audit.info("LLM request", extra={"event_data": data})

    def llm_response(
        self,
        agent_name: str,
        model: str,
        latency_ms: float,
        finish_reason: str | None = None,
    ) -> None:
        """Logs an LLM response to the agent_audit stream.

        Args:
            agent_name: Name of the agent that made the LLM call.
            model: Model version from the response.
            latency_ms: Time in milliseconds from request to response.
            finish_reason: Why the model stopped generating (e.g., "STOP").
        """
        data = self._base_data()
        data.update({
            "event": "llm_response",
            "agent_name": agent_name,
            "model": model,
            "latency_ms": round(latency_ms, 1),
        })
        if finish_reason:
            data["finish_reason"] = finish_reason
        self._agent_audit.info("LLM response", extra={"event_data": data})

    def tool_call(
        self, agent_name: str, tool_name: str, args: dict[str, Any]
    ) -> None:
        """Logs a tool invocation to the agent_audit stream.

        Args:
            agent_name: Name of the agent calling the tool.
            tool_name: Name of the tool being called.
            args: Arguments passed to the tool by the LLM.
        """
        data = self._base_data()
        data.update({
            "event": "tool_call",
            "agent_name": agent_name,
            "tool_name": tool_name,
            "args": args,
        })
        self._agent_audit.info("Tool call", extra={"event_data": data})

    def tool_result(
        self,
        agent_name: str,
        tool_name: str,
        result: dict[str, Any],
        latency_ms: float,
    ) -> None:
        """Logs a tool result to the agent_audit stream.

        Args:
            agent_name: Name of the agent that called the tool.
            tool_name: Name of the tool that completed.
            result: The result dict returned by the tool.
            latency_ms: Time in milliseconds the tool took to execute.
        """
        data = self._base_data()
        data.update({
            "event": "tool_result",
            "agent_name": agent_name,
            "tool_name": tool_name,
            "result": result,
            "latency_ms": round(latency_ms, 1),
        })
        self._agent_audit.info("Tool result", extra={"event_data": data})

    def agent_transfer(
        self,
        source: str,
        target: str,
        reason: str | None = None,
    ) -> None:
        """Logs an agent-to-agent transfer to the agent_audit stream.

        Args:
            source: Name of the agent initiating the transfer.
            target: Name of the agent receiving control.
            reason: Optional human-readable reason for the transfer.
        """
        data = self._base_data()
        data.update({
            "event": "agent_transfer",
            "source_agent": source,
            "target_agent": target,
        })
        if reason:
            data["reason"] = reason
        self._agent_audit.info("Agent transfer", extra={"event_data": data})

    def validation_decision(
        self,
        question_id: str,
        user_response: str,
        result: str,
        attempt: int,
        criteria_evaluated: dict[str, Any],
        guidance: str | None = None,
    ) -> None:
        """Logs a validation decision to the agent_audit stream.

        Args:
            question_id: The question being validated (e.g., "q1").
            user_response: The user's response text (truncated to 200 chars).
            result: Validation outcome — "pass" or "fail".
            attempt: Which attempt number this was (1-based).
            criteria_evaluated: The criteria dict from the YAML config.
            guidance: Retry guidance provided to the user on failure.
        """
        data = self._base_data()
        data.update({
            "event": "validation_decision",
            "question_id": question_id,
            # Truncate long responses to keep log entries manageable
            "user_response": user_response[:200] if user_response else "",
            "result": result,
            "attempt": attempt,
            "criteria_evaluated": criteria_evaluated,
        })
        if guidance:
            data["guidance"] = guidance
        self._agent_audit.info(
            "Validation decision", extra={"event_data": data}
        )

    # ------------------------------------------------------------------
    # Platform audit methods — external API calls
    # ------------------------------------------------------------------

    def platform_request(
        self,
        platform: str,
        operation: str,
        payload_summary: dict[str, Any] | None = None,
    ) -> None:
        """Logs an outbound platform API request.

        Args:
            platform: Platform type (e.g., "jira", "servicenow").
            operation: API operation (e.g., "issue_create", "validate").
            payload_summary: Optional summary of the request payload
                (field names, not full content).
        """
        data = self._base_data()
        data.update({
            "event": "platform_request",
            "platform": platform,
            "operation": operation,
        })
        if payload_summary:
            data["payload_summary"] = payload_summary
        self._platform_audit.info(
            "Platform request", extra={"event_data": data}
        )

    def platform_response(
        self,
        platform: str,
        operation: str,
        status: str,
        latency_ms: float,
    ) -> None:
        """Logs a platform API response.

        Args:
            platform: Platform type (e.g., "jira").
            operation: API operation (e.g., "issue_create").
            status: Response status ("success" or "error").
            latency_ms: Time in milliseconds for the API call.
        """
        data = self._base_data()
        data.update({
            "event": "platform_response",
            "platform": platform,
            "operation": operation,
            "status": status,
            "latency_ms": round(latency_ms, 1),
        })
        self._platform_audit.info(
            "Platform response", extra={"event_data": data}
        )

    def platform_submission(
        self,
        platform: str,
        ticket_id: str,
        ticket_url: str | None,
    ) -> None:
        """Logs a successful platform submission.

        Args:
            platform: Platform type (e.g., "jira").
            ticket_id: The created ticket's identifier (e.g., "ALPHA-123").
            ticket_url: Direct URL to the created ticket, if available.
        """
        data = self._base_data()
        data.update({
            "event": "platform_submission",
            "platform": platform,
            "ticket_id": ticket_id,
        })
        if ticket_url:
            data["ticket_url"] = ticket_url
        self._platform_audit.info(
            "Platform submission", extra={"event_data": data}
        )

    def platform_error(
        self, platform: str, operation: str, error: str
    ) -> None:
        """Logs a platform API error.

        Args:
            platform: Platform type (e.g., "jira").
            operation: API operation that failed.
            error: Human-readable error message.
        """
        data = self._base_data()
        data.update({
            "event": "platform_error",
            "platform": platform,
            "operation": operation,
            "error": error,
        })
        self._platform_audit.error(
            "Platform error", extra={"event_data": data}
        )

    # ------------------------------------------------------------------
    # Timing utility
    # ------------------------------------------------------------------

    @contextmanager
    def timed(self) -> Generator[dict[str, float], None, None]:
        """Context manager that tracks elapsed time in milliseconds.

        Yields a dict with a 'start_ms' key. After the block completes,
        adds an 'elapsed_ms' key with the duration.

        Yields:
            A timing dict — read 'elapsed_ms' after the with-block exits.
        """
        timing: dict[str, float] = {"start_ms": time.monotonic() * 1000}
        yield timing
        timing["elapsed_ms"] = (time.monotonic() * 1000) - timing["start_ms"]
