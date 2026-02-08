"""Structured audit logging utility for the Agentic Intake System.

Provides the ``AuditLogger`` class that emits structured JSON log events across
the four named loggers (app, agent_audit, conversation_audit, platform_audit).
Each method corresponds to a specific event type — agent LLM calls, tool
invocations, user/assistant messages, platform API requests, etc.

All events include common fields (session_id, user_id, product, trace_id) for
cross-stream correlation. Sensitive data in URLs and payloads is automatically
sanitized before logging.

Usage:
    audit = AuditLogger(
        session_id="abc-123",
        user_id="user1",
        product="my_product",
        trace_id="tr-deadbeef0123",
    )
    audit.user_message("Hello, I need help", question_context={"id": "q1"})
"""

import logging
import re
import time
from collections.abc import Generator
from contextlib import contextmanager

# Patterns that indicate a sensitive field value — matched case-insensitively
# against payload dict keys during sanitization
_SENSITIVE_KEY_PATTERN = re.compile(
    r"(password|token|api_key|secret|authorization)",
    re.IGNORECASE,
)

_REDACTED = "***REDACTED***"


class AuditLogger:
    """Emits structured audit events across the four application log streams.

    Creates a logger instance scoped to a single request/session. Every event
    includes session_id, user_id, product, and trace_id for log correlation.

    The four log streams are:
        - ``app`` — general application events
        - ``agent_audit`` — LLM requests/responses, tool calls, validation decisions
        - ``conversation_audit`` — user and assistant messages, session lifecycle
        - ``platform_audit`` — external ticketing platform API calls

    Args:
        session_id: The session this logger is scoped to.
        user_id: The user who owns the session.
        product: The product/config ID for the intake.
        trace_id: A per-request trace ID for correlating events within a turn.
    """

    def __init__(
        self,
        session_id: str,
        user_id: str,
        product: str,
        trace_id: str,
    ) -> None:
        self.session_id = session_id
        self.user_id = user_id
        self.product = product
        self.trace_id = trace_id

        # Store references to the four named loggers so each method can emit
        # to the correct stream without re-fetching every time
        self._app_logger = logging.getLogger("app")
        self._agent_logger = logging.getLogger("agent_audit")
        self._conversation_logger = logging.getLogger("conversation_audit")
        self._platform_logger = logging.getLogger("platform_audit")

    def _base_fields(self) -> dict:
        """Returns the common fields included in every audit event.

        These fields allow log entries to be correlated across all four
        streams by session, user, product, and request trace.

        Returns:
            A dict with session_id, user_id, product, and trace_id.
        """
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "product": self.product,
            "trace_id": self.trace_id,
        }

    def _emit(
        self,
        target_logger: logging.Logger,
        level: int,
        event: str,
        **fields: object,
    ) -> None:
        """Logs a structured event to the specified logger.

        Merges base fields, the event name, and any additional keyword
        arguments into a single ``event_data`` dict, then emits it at the
        given level.

        Args:
            target_logger: The named logger to emit to.
            level: The logging level (e.g., ``logging.INFO``).
            event: The event name string (e.g., ``"agent.llm_request"``).
            **fields: Additional event-specific fields to include.
        """
        event_data = {**self._base_fields(), "event": event, **fields}
        target_logger.log(level, "", extra={"event_data": event_data})

    # -----------------------------------------------------------------
    # Agent audit events
    # -----------------------------------------------------------------

    def llm_request(
        self,
        agent_name: str,
        model: str,
        prompt_messages: list,
        **kwargs: object,
    ) -> None:
        """Logs an outbound LLM request from an agent.

        Args:
            agent_name: The name of the agent making the request.
            model: The LLM model identifier (e.g., ``"gemini-2.0-flash"``).
            prompt_messages: The list of prompt messages sent to the model.
            **kwargs: Additional fields to include in the event.
        """
        self._emit(
            self._agent_logger,
            logging.DEBUG,
            "agent.llm_request",
            agent_name=agent_name,
            model=model,
            prompt_messages=prompt_messages,
            **kwargs,
        )

    def llm_response(
        self,
        agent_name: str,
        model: str,
        response_text: str,
        token_usage: dict,
        latency_ms: float,
        **kwargs: object,
    ) -> None:
        """Logs an LLM response received by an agent.

        Args:
            agent_name: The name of the agent that received the response.
            model: The LLM model identifier.
            response_text: The text content of the model's response.
            token_usage: Token usage stats (prompt_tokens, completion_tokens, etc.).
            latency_ms: Round-trip latency in milliseconds.
            **kwargs: Additional fields to include in the event.
        """
        self._emit(
            self._agent_logger,
            logging.DEBUG,
            "agent.llm_response",
            agent_name=agent_name,
            model=model,
            response_text=response_text,
            token_usage=token_usage,
            latency_ms=latency_ms,
            **kwargs,
        )

    def agent_transfer(
        self,
        source: str,
        target: str,
        reason: str,
    ) -> None:
        """Logs a transfer of control between agents.

        Args:
            source: The agent transferring control.
            target: The agent receiving control.
            reason: Why the transfer happened.
        """
        self._emit(
            self._agent_logger,
            logging.INFO,
            "agent.transfer",
            source=source,
            target=target,
            reason=reason,
        )

    def tool_call(
        self,
        agent_name: str,
        tool_name: str,
        input_params: dict,
    ) -> None:
        """Logs an agent invoking a tool/function.

        Args:
            agent_name: The agent that invoked the tool.
            tool_name: The name of the tool being called.
            input_params: The parameters passed to the tool.
        """
        self._emit(
            self._agent_logger,
            logging.DEBUG,
            "agent.tool_call",
            agent_name=agent_name,
            tool_name=tool_name,
            input_params=input_params,
        )

    def tool_result(
        self,
        agent_name: str,
        tool_name: str,
        result: object,
        latency_ms: float,
        success: bool,
    ) -> None:
        """Logs the result of a tool invocation.

        Args:
            agent_name: The agent that called the tool.
            tool_name: The name of the tool.
            result: The return value from the tool.
            latency_ms: Execution time in milliseconds.
            success: Whether the tool completed successfully.
        """
        self._emit(
            self._agent_logger,
            logging.DEBUG,
            "agent.tool_result",
            agent_name=agent_name,
            tool_name=tool_name,
            result=result,
            latency_ms=latency_ms,
            success=success,
        )

    def validation_decision(
        self,
        question_id: str,
        user_response: str,
        result: str,
        attempt: int,
        criteria: dict,
        guidance: str | None,
    ) -> None:
        """Logs a validation decision for a user's answer.

        Args:
            question_id: The question being validated.
            user_response: The user's answer text.
            result: The validation outcome (e.g., ``"pass"``, ``"fail"``).
            attempt: The attempt number (1-based).
            criteria: The validation criteria from the config.
            guidance: Guidance text provided to the user on failure, or None.
        """
        self._emit(
            self._agent_logger,
            logging.INFO,
            "agent.validation_decision",
            question_id=question_id,
            user_response=user_response,
            result=result,
            attempt=attempt,
            criteria=criteria,
            guidance=guidance,
        )

    # -----------------------------------------------------------------
    # Conversation audit events
    # -----------------------------------------------------------------

    def user_message(
        self,
        message_text: str,
        question_context: dict | None = None,
    ) -> None:
        """Logs an incoming user message.

        Args:
            message_text: The raw text of the user's message.
            question_context: Optional dict with the current question info
                (id, text, type) for context.
        """
        self._emit(
            self._conversation_logger,
            logging.INFO,
            "conversation.user_message",
            message_text=message_text,
            question_context=question_context,
        )

    def assistant_message(
        self,
        message_text: str,
        responding_agent: str,
        is_retry: bool,
        **kwargs: object,
    ) -> None:
        """Logs an outgoing assistant message.

        Args:
            message_text: The text of the assistant's response.
            responding_agent: The agent that produced the response.
            is_retry: Whether this is a retry/re-ask after validation failure.
            **kwargs: Additional fields to include.
        """
        self._emit(
            self._conversation_logger,
            logging.INFO,
            "conversation.assistant_message",
            message_text=message_text,
            responding_agent=responding_agent,
            is_retry=is_retry,
            **kwargs,
        )

    def session_start(self, total_questions: int) -> None:
        """Logs the start of a new intake session.

        Args:
            total_questions: The total number of questions in this intake.
        """
        self._emit(
            self._conversation_logger,
            logging.INFO,
            "conversation.session_start",
            total_questions=total_questions,
        )

    def session_complete(self, outcome: str, **kwargs: object) -> None:
        """Logs the completion of an intake session.

        Args:
            outcome: The outcome string (e.g., ``"submitted"``, ``"abandoned"``).
            **kwargs: Additional fields (ticket_id, ticket_url, etc.).
        """
        self._emit(
            self._conversation_logger,
            logging.INFO,
            "conversation.session_complete",
            outcome=outcome,
            **kwargs,
        )

    # -----------------------------------------------------------------
    # Platform audit events
    # -----------------------------------------------------------------

    def platform_request(
        self,
        platform_type: str,
        method: str,
        url: str,
        payload: dict,
    ) -> None:
        """Logs an outbound HTTP request to a ticketing platform.

        URL credentials and sensitive payload fields are sanitized before
        logging to prevent secrets from appearing in log files.

        Args:
            platform_type: The platform identifier (e.g., ``"jira"``, ``"servicenow"``).
            method: The HTTP method (GET, POST, etc.).
            url: The request URL (credentials will be stripped).
            payload: The request body (sensitive keys will be redacted).
        """
        self._emit(
            self._platform_logger,
            logging.INFO,
            "platform.request",
            platform_type=platform_type,
            method=method,
            url=self._sanitize_url(url),
            payload=self._sanitize_payload(payload),
        )

    def platform_response(
        self,
        platform_type: str,
        status_code: int,
        response_body: object,
        latency_ms: float,
    ) -> None:
        """Logs a response from a ticketing platform.

        Args:
            platform_type: The platform identifier.
            status_code: The HTTP status code.
            response_body: The response body (may be dict, str, etc.).
            latency_ms: Round-trip latency in milliseconds.
        """
        self._emit(
            self._platform_logger,
            logging.INFO,
            "platform.response",
            platform_type=platform_type,
            status_code=status_code,
            response_body=response_body,
            latency_ms=latency_ms,
        )

    def platform_submission(
        self,
        platform_type: str,
        ticket_id: str,
        ticket_url: str,
    ) -> None:
        """Logs a successful ticket submission to a platform.

        Args:
            platform_type: The platform identifier.
            ticket_id: The created ticket's ID.
            ticket_url: The URL to the created ticket.
        """
        self._emit(
            self._platform_logger,
            logging.INFO,
            "platform.submission",
            platform_type=platform_type,
            ticket_id=ticket_id,
            ticket_url=ticket_url,
        )

    def platform_error(
        self,
        platform_type: str,
        error: str,
        status_code: int | None = None,
    ) -> None:
        """Logs an error from a ticketing platform call.

        Args:
            platform_type: The platform identifier.
            error: The error message or description.
            status_code: The HTTP status code, or None if the request failed
                before receiving a response.
        """
        self._emit(
            self._platform_logger,
            logging.ERROR,
            "platform.error",
            platform_type=platform_type,
            error=error,
            status_code=status_code,
        )

    # -----------------------------------------------------------------
    # Sanitization helpers
    # -----------------------------------------------------------------

    @staticmethod
    def _sanitize_url(url: str) -> str:
        """Strips credentials from a URL to prevent secrets in logs.

        Handles URLs with embedded credentials like
        ``https://user:pass@host.com/path`` by removing everything before
        the ``@`` sign and preserving the scheme prefix.

        Args:
            url: The URL to sanitize.

        Returns:
            The URL with credentials removed, or the original URL if no
            credentials were embedded.
        """
        if "@" not in url:
            return url

        # Split on "://" to preserve the scheme, then strip the credentials
        # from the authority portion
        scheme_sep = "://"
        if scheme_sep in url:
            scheme, rest = url.split(scheme_sep, 1)
            if "@" in rest:
                host_and_path = rest.split("@", 1)[1]
                return f"{scheme}{scheme_sep}{host_and_path}"

        # Fallback: no scheme, just strip everything before @
        return url.split("@", 1)[1]

    @staticmethod
    def _sanitize_payload(payload: dict) -> dict:
        """Redacts sensitive keys in a payload dict before logging.

        Keys matching common sensitive patterns (password, token, api_key,
        secret, authorization) are replaced with ``"***REDACTED***"``. Only
        top-level keys are checked — nested dicts are not recursively scanned,
        keeping the implementation simple and predictable.

        Args:
            payload: The dict to sanitize. Not modified in place.

        Returns:
            A new dict with sensitive values replaced by the redaction marker.
        """
        sanitized = {}
        for key, value in payload.items():
            if _SENSITIVE_KEY_PATTERN.search(key):
                sanitized[key] = _REDACTED
            else:
                sanitized[key] = value
        return sanitized

    # -----------------------------------------------------------------
    # Timing context manager
    # -----------------------------------------------------------------

    @staticmethod
    @contextmanager
    def timed(label: str) -> Generator[dict, None, None]:
        """Context manager that measures elapsed time in milliseconds.

        Yields a mutable dict with a ``latency_ms`` key. The value is set
        to ``0.0`` on entry and updated to the actual elapsed time when the
        context exits. Use the yielded dict to pass the timing into a log
        call after the timed block completes.

        Args:
            label: A descriptive label for the timed operation (for future
                use in nested timing or logging; currently stored but not
                emitted automatically).

        Yields:
            A dict ``{"label": label, "latency_ms": float}`` — latency_ms
            is populated when the context exits.

        Example:
            with AuditLogger.timed("jira_submit") as timing:
                result = await submit_to_jira(payload)
            audit.platform_response("jira", 201, result, timing["latency_ms"])
        """
        timing: dict = {"label": label, "latency_ms": 0.0}
        start = time.perf_counter()
        try:
            yield timing
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            timing["latency_ms"] = elapsed_ms
