"""ADK-compatible logging callbacks for structured audit logging.

Provides stateless callback functions that plug into Google ADK's LlmAgent
callback system (before_model_callback, after_model_callback,
before_tool_callback, after_tool_callback). The callbacks read the current
request's AuditLogger from the ``current_audit_logger`` context variable,
making them safe to share across concurrent requests.

Concurrency model:
    The agent tree is built once at startup with callbacks attached. Each
    incoming request sets ``current_audit_logger`` in its own async context
    before calling the ADK Runner. The callbacks read from the context
    variable at call time — they're no-ops when no AuditLogger is set.
    Timing data (for latency calculation) is also stored in context
    variables so concurrent requests don't interfere with each other.

Usage:
    # At startup — build once, share across requests
    root = build_orchestrator()

    # Per-request — set the audit logger for this async context
    audit = AuditLogger(trace_id="abc-123", session_id="session-1")
    token = current_audit_logger.set(audit)
    try:
        runner.run(root, session, message)
    finally:
        current_audit_logger.reset(token)
"""

import contextvars
import time
from typing import Any

from google.adk.agents import LlmAgent

from app.audit_logger import current_audit_logger


# ---------------------------------------------------------------------------
# Request-scoped timing storage
# ---------------------------------------------------------------------------
# Each async task (i.e., each request) gets its own timing dicts via
# contextvars, preventing concurrent requests from clobbering each
# other's latency tracking.

_llm_start_times: contextvars.ContextVar[dict[str, float]] = (
    contextvars.ContextVar("_llm_start_times")
)

_tool_start_times: contextvars.ContextVar[dict[str, float]] = (
    contextvars.ContextVar("_tool_start_times")
)


def _get_llm_times() -> dict[str, float]:
    """Returns the request-scoped LLM timing dict, creating it on first access.

    Uses contextvars so each async task has its own dict. The dict is
    created lazily on the first call within a request context.

    Returns:
        A dict mapping agent names to monotonic start times.
    """
    try:
        return _llm_start_times.get()
    except LookupError:
        times: dict[str, float] = {}
        _llm_start_times.set(times)
        return times


def _get_tool_times() -> dict[str, float]:
    """Returns the request-scoped tool timing dict, creating it on first access.

    Uses contextvars so each async task has its own dict. The dict is
    created lazily on the first call within a request context.

    Returns:
        A dict mapping function_call_ids to monotonic start times.
    """
    try:
        return _tool_start_times.get()
    except LookupError:
        times: dict[str, float] = {}
        _tool_start_times.set(times)
        return times


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _get_agent_name(context: Any) -> str:
    """Extracts the agent name from an ADK callback or tool context.

    Uses the invocation context's agent reference. Falls back to
    "unknown" if the internal API is not accessible.

    Args:
        context: An ADK CallbackContext or ToolContext instance.

    Returns:
        The agent name string, or "unknown" if not available.
    """
    try:
        return context._invocation_context.agent.name
    except AttributeError:
        return "unknown"


# ---------------------------------------------------------------------------
# Stateless callback functions
# ---------------------------------------------------------------------------
# These functions are assigned directly to LlmAgent callback fields.
# They read the AuditLogger from current_audit_logger at call time,
# so the agent tree can be shared across concurrent requests.


def before_model_callback(
    callback_context: Any,
    llm_request: Any,
) -> None:
    """Logs an LLM request before the model is called.

    Records the start time in a request-scoped dict for latency
    calculation in after_model_callback. Logs the agent name, model,
    and message count to the agent_audit stream.

    No-op when no AuditLogger is set for the current request.

    Args:
        callback_context: ADK CallbackContext with session state.
        llm_request: ADK LlmRequest with model and contents.

    Returns:
        None — never skips the model call.
    """
    audit = current_audit_logger.get(None)
    if not audit:
        return None

    agent_name = _get_agent_name(callback_context)
    model = getattr(llm_request, "model", None) or "unknown"
    contents = getattr(llm_request, "contents", None) or []

    _get_llm_times()[agent_name] = time.monotonic()
    audit.llm_request(agent_name, model, len(contents))

    return None


def after_model_callback(
    callback_context: Any,
    llm_response: Any,
) -> None:
    """Logs an LLM response after the model returns.

    Calculates latency from the start time recorded in before_model_callback.
    Logs the agent name, model version, latency, and finish reason.

    No-op when no AuditLogger is set for the current request.

    Args:
        callback_context: ADK CallbackContext with session state.
        llm_response: ADK LlmResponse with content and metadata.

    Returns:
        None — never replaces the model response.
    """
    audit = current_audit_logger.get(None)
    if not audit:
        return None

    agent_name = _get_agent_name(callback_context)

    start_time = _get_llm_times().pop(agent_name, None)
    latency_ms = 0.0
    if start_time is not None:
        latency_ms = (time.monotonic() - start_time) * 1000

    model = getattr(llm_response, "model_version", None) or "unknown"

    finish_reason = None
    raw_finish = getattr(llm_response, "finish_reason", None)
    if raw_finish is not None:
        finish_reason = str(raw_finish)

    audit.llm_response(agent_name, model, latency_ms, finish_reason)

    return None


def before_tool_callback(
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
) -> None:
    """Logs a tool call before the tool is executed.

    Records start time in a request-scoped dict for latency calculation.
    Also detects agent transfers (the transfer_to_agent tool) and logs
    them as a separate agent_transfer event.

    No-op when no AuditLogger is set for the current request.

    Args:
        tool: ADK BaseTool instance with a name attribute.
        args: The arguments dict passed to the tool by the LLM.
        tool_context: ADK ToolContext with session state.

    Returns:
        None — never skips the tool call.
    """
    audit = current_audit_logger.get(None)
    if not audit:
        return None

    agent_name = _get_agent_name(tool_context)
    tool_name = getattr(tool, "name", "unknown")

    # Key by function_call_id for accurate per-call latency tracking
    call_id = getattr(tool_context, "function_call_id", None) or tool_name
    _get_tool_times()[call_id] = time.monotonic()

    audit.tool_call(agent_name, tool_name, args)

    # Detect agent transfers — the transfer_to_agent tool is ADK's
    # built-in mechanism for passing control between agents
    if tool_name == "transfer_to_agent":
        target = args.get("agent_name", "unknown")
        audit.agent_transfer(agent_name, target)

    return None


def after_tool_callback(
    tool: Any,
    args: dict[str, Any],
    tool_context: Any,
    tool_response: dict,
) -> None:
    """Logs a tool result after the tool finishes.

    Calculates latency from the start time recorded in before_tool_callback.

    No-op when no AuditLogger is set for the current request.

    Args:
        tool: ADK BaseTool instance.
        args: The arguments dict that was passed to the tool.
        tool_context: ADK ToolContext with session state.
        tool_response: The response dict returned by the tool.

    Returns:
        None — never replaces the tool response.
    """
    audit = current_audit_logger.get(None)
    if not audit:
        return None

    agent_name = _get_agent_name(tool_context)
    tool_name = getattr(tool, "name", "unknown")

    call_id = getattr(tool_context, "function_call_id", None) or tool_name
    start_time = _get_tool_times().pop(call_id, None)
    latency_ms = 0.0
    if start_time is not None:
        latency_ms = (time.monotonic() - start_time) * 1000

    audit.tool_result(agent_name, tool_name, tool_response, latency_ms)

    return None


# ---------------------------------------------------------------------------
# Tree walker — attaches callbacks to all LlmAgents
# ---------------------------------------------------------------------------


def attach_logging_callbacks(agent: Any) -> None:
    """Attaches logging callbacks to all LlmAgents in an agent hierarchy.

    Walks the agent tree recursively and sets stateless callback functions
    on every LlmAgent found. The callbacks read the current request's
    AuditLogger from the ``current_audit_logger`` context variable at
    call time, so the agent tree can be built once and shared safely
    across concurrent requests.

    When no AuditLogger is set (default), the callbacks return immediately
    with no overhead beyond a single contextvars lookup.

    Call this once after building the agent tree — not per-request.

    Args:
        agent: The root agent (or any agent node) to start from.
    """
    _set_callbacks_recursive(agent)


def _set_callbacks_recursive(agent: Any) -> None:
    """Recursively sets logging callbacks on all LlmAgents in the tree.

    Handles LlmAgent, SequentialAgent, LoopAgent, and any agent that
    has sub_agents. Only LlmAgents get callbacks — structural agents
    (Sequential, Loop) don't make LLM calls or tool calls directly.

    Args:
        agent: The current agent node to process.
    """
    if isinstance(agent, LlmAgent):
        agent.before_model_callback = before_model_callback
        agent.after_model_callback = after_model_callback
        agent.before_tool_callback = before_tool_callback
        agent.after_tool_callback = after_tool_callback

    # Walk sub-agents regardless of agent type — SequentialAgent and
    # LoopAgent have sub_agents but aren't LlmAgents themselves
    sub_agents = getattr(agent, "sub_agents", None) or []
    for sub in sub_agents:
        _set_callbacks_recursive(sub)
