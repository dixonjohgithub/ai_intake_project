"""Route handler for the chat SSE streaming endpoint.

Provides POST /api/chat/{session_id} which accepts a user message and returns
a streaming SSE response with agent replies, UI control signals, progress
updates, and submission results.

SSE Format:
    Each event is a line: data: {json}\n\n
    The stream ends with: data: [DONE]\n\n

Event Types:
    message          — Agent text response
    tool_call        — Agent invoked a function tool
    ui_control       — Frontend should render a dropdown or multi-select
    progress         — Question progress update
    step_change      — User moved to a new step group
    submission_result — Ticket submission outcome
    error            — Error during processing
"""

import asyncio
import json
import logging
import os
import uuid
from collections.abc import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from google.genai import types as genai_types

from app.audit_logger import AuditLogger as CallbackAuditLogger
from app.audit_logger import current_audit_logger
from app.models.schemas import ChatRequest
from app.services.audit_logger import AuditLogger

router = APIRouter(tags=["chat"])

logger = logging.getLogger("app")

# Consistent app name — must match the value in sessions.py
APP_NAME = "intake_system"


def generate_trace_id() -> str:
    """Generates a unique trace ID for correlating log events within a request.

    Returns:
        A trace ID string in the format "tr-{12 hex chars}".
    """
    return f"tr-{uuid.uuid4().hex[:12]}"


def _format_sse(data: dict) -> str:
    """Formats a dict as an SSE data line.

    Args:
        data: The event payload dict to serialize.

    Returns:
        A string in SSE format: "data: {json}\\n\\n"
    """
    return f"data: {json.dumps(data)}\n\n"


@router.post("/chat/{session_id}")
async def chat(
    session_id: str,
    body: ChatRequest,
    request: Request,
) -> StreamingResponse:
    """Sends a user message and receives a streaming SSE response.

    Accepts a user message, processes it through the agent pipeline (or mock
    agent in development), and streams back SSE events as the message is
    processed. The stream includes agent replies, progress updates, step
    changes, UI control signals, and submission results.

    The SSE contract:
    - Each event is a JSON object on a "data:" line
    - Each event has a "type" field identifying its kind
    - The stream always ends with "data: [DONE]\\n\\n"
    - On error, an error event is emitted before [DONE]

    Args:
        session_id: The unique session identifier from the URL path.
        body: The chat request containing the user's message and user_id.
        request: The incoming FastAPI request, used to access app state.

    Returns:
        A StreamingResponse with media_type="text/event-stream".

    Raises:
        HTTPException: 404 if the session is not found.
    """
    session_service = request.app.state.session_service
    session_lookup = request.app.state.session_lookup

    user_id = session_lookup.get(session_id)
    if user_id is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )

    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session_id,
    )

    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )

    trace_id = generate_trace_id()

    # Resolve product from session state for audit log context
    state = session.state if hasattr(session, "state") else {}
    product = state.get("product", "unknown")

    audit = AuditLogger(
        session_id=session_id,
        user_id=user_id,
        product=product,
        trace_id=trace_id,
    )

    # Build question context for the audit log — includes the current
    # question's id and text so log reviewers can see what was being asked
    questions = state.get("config", {}).get("questions", [])
    current_index = state.get("current_question_index", 0)
    question_context = None
    if 0 <= current_index < len(questions):
        current_q = questions[current_index]
        question_context = {
            "id": current_q.get("id"),
            "text": current_q.get("text"),
            "type": current_q.get("type", "text"),
        }

    audit.user_message(body.message, question_context)

    use_mock = os.environ.get("USE_MOCK_AGENT", "true").lower() == "true"

    if use_mock:
        stream = _mock_event_stream(
            session_id=session_id,
            user_id=user_id,
            message=body.message,
            session_service=session_service,
            trace_id=trace_id,
            audit=audit,
        )
    else:
        stream = _agent_event_stream(
            session_id=session_id,
            user_id=user_id,
            message=body.message,
            session_service=session_service,
            trace_id=trace_id,
            audit=audit,
            runner=request.app.state.runner,
        )

    return StreamingResponse(
        content=stream,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Trace-Id": trace_id,
        },
    )


# =============================================================================
# State snapshot and event emission helpers
# =============================================================================


def _take_state_snapshot(state: dict) -> dict:
    """Captures a snapshot of session state fields used for change detection.

    Called before and after agent processing to detect which state fields
    changed, so the appropriate SSE events can be emitted.

    Args:
        state: The session state dict.

    Returns:
        A snapshot dict with the relevant fields.
    """
    answers = state.get("answers", {})
    answered_count = sum(
        1 for a in answers.values()
        if isinstance(a, dict) and (a.get("validated") or a.get("skipped"))
    )

    return {
        "question_index": state.get("current_question_index", 0),
        "answers_count": answered_count,
        "status": state.get("status", "in_progress"),
        "ticket_id": state.get("ticket_id"),
        "ticket_url": state.get("ticket_url"),
    }


def _find_step_for_question(
    question_id: str | None,
    steps: list[dict],
) -> tuple[int, dict] | None:
    """Finds which step a question belongs to.

    Args:
        question_id: The question ID to look up.
        steps: The list of step config dicts.

    Returns:
        A tuple of (step_index, step_dict) if found, or None if the question
        doesn't belong to any step.
    """
    if not question_id or not steps:
        return None

    for step_index, step in enumerate(steps):
        if question_id in step.get("question_ids", []):
            return (step_index, step)
    return None


async def _emit_state_change_events(
    pre_snapshot: dict,
    state: dict,
    config: dict,
) -> AsyncGenerator[str, None]:
    """Yields SSE events for any state changes detected between snapshots.

    Compares the pre-processing snapshot with the current state and emits
    the appropriate events: progress, step_change, ui_control, and
    submission_result.

    Args:
        pre_snapshot: The state snapshot captured before agent processing.
        state: The current session state dict (after agent processing).
        config: The full intake config dict.

    Yields:
        SSE-formatted event strings.
    """
    questions = config.get("questions", [])
    steps = config.get("steps", [])
    answers = state.get("answers", {})
    total_questions = state.get("total_questions", len(questions))

    new_index = state.get("current_question_index", 0)
    old_index = pre_snapshot["question_index"]

    answered_count = sum(
        1 for a in answers.values()
        if isinstance(a, dict) and (a.get("validated") or a.get("skipped"))
    )

    # If the agent advanced the question index without storing a validated
    # answer (e.g., the LLM skipped calling store_answer_tool), count the
    # index advancement as implicit progress so the UI stays in sync.
    if new_index > old_index and answered_count < new_index:
        answered_count = new_index

    old_answered = pre_snapshot.get("answers_count", 0)
    progress_changed = (new_index != old_index) or (answered_count != old_answered)

    # Progress event — emit if the question index or answer count changed
    if progress_changed:
        yield _format_sse({
            "type": "progress",
            "current_question_index": new_index,
            "total_questions": total_questions,
            "questions_answered": answered_count,
            "questions_remaining": total_questions - answered_count,
        })

        # Step change event — emit if the question moved to a different step
        if steps:
            old_q_id = (
                questions[old_index]["id"]
                if 0 <= old_index < len(questions)
                else None
            )
            new_q_id = (
                questions[new_index]["id"]
                if 0 <= new_index < len(questions)
                else None
            )

            old_step = _find_step_for_question(old_q_id, steps)
            new_step = _find_step_for_question(new_q_id, steps)

            if new_step and (old_step is None or old_step[0] != new_step[0]):
                step_index, step_data = new_step
                yield _format_sse({
                    "type": "step_change",
                    "step_index": step_index,
                    "step_id": step_data["id"],
                    "step_name": step_data["name"],
                    "step_description": step_data.get("description"),
                })

    # UI control event — emit once per question when the question type is
    # dropdown or multi-select. Only emit when the index just changed to
    # avoid re-emitting on validation retries for the same question.
    if new_index != old_index and 0 <= new_index < len(questions):
        next_question = questions[new_index]
        question_type = next_question.get("type", "text")

        if question_type in ("dropdown", "multi-select"):
            options = next_question.get("options", [])
            yield _format_sse({
                "type": "ui_control",
                "control": question_type,
                "options": [
                    {"label": opt.get("label", ""), "value": opt.get("value", "")}
                    for opt in options
                ],
                "required": next_question.get("required", False),
            })

    # Review actions event — emit when transitioning into the review phase
    # (all questions answered). Includes the full Q&A data so the frontend
    # can offer a "Save as JSON" download without a separate API call.
    if new_index >= total_questions and old_index < total_questions:
        review_answers = []
        for question in questions:
            q_id = question.get("id", "")
            q_text = question.get("text", "")
            answer = answers.get(q_id, {})
            response_val = answer.get("response")
            skipped = answer.get("skipped", False)

            if skipped and response_val is None:
                display = "Skipped"
            elif response_val is not None:
                display = str(response_val)
            else:
                display = "Not answered"

            review_answers.append({
                "question_id": q_id,
                "question_text": q_text,
                "response": display,
                "skipped": skipped,
            })

        yield _format_sse({
            "type": "ui_control",
            "control": "review_actions",
            "options": [],
            "required": False,
            "answers": review_answers,
            "product": config.get("product", "Intake"),
        })

    # Submission result event — emit if a ticket was created
    new_ticket_id = state.get("ticket_id")
    if new_ticket_id and pre_snapshot["ticket_id"] is None:
        yield _format_sse({
            "type": "submission_result",
            "status": "submitted",
            "ticket_id": new_ticket_id,
            "ticket_url": state.get("ticket_url"),
        })


# =============================================================================
# Mock agent implementation
# =============================================================================


async def _mock_event_stream(
    session_id: str,
    user_id: str,
    message: str,
    session_service: object,
    trace_id: str,
    audit: AuditLogger | None = None,
) -> AsyncGenerator[str, None]:
    """Generates mock SSE events simulating an agent conversation turn.

    Used during development before the ADK agent pipeline is wired in.
    Simulates: acknowledging the user's answer, storing it as validated,
    advancing to the next question, and asking the next question. Emits
    the same event types the real agent would produce.

    Guarded by the USE_MOCK_AGENT=true environment variable.

    Args:
        session_id: The session identifier.
        user_id: The user identifier.
        message: The user's message text.
        session_service: The InMemorySessionService instance.
        trace_id: Trace ID for log correlation.
        audit: Optional AuditLogger for structured audit logging.

    Yields:
        SSE-formatted event strings.
    """
    try:
        # Access internal storage directly — get_session returns a merged copy
        internal = session_service.sessions[APP_NAME][user_id][session_id]
        state = internal.state
        config = state.get("config", {})
        questions = config.get("questions", [])
        total_questions = state.get("total_questions", len(questions))

        pre_snapshot = _take_state_snapshot(state)
        current_index = state.get("current_question_index", 0)

        if current_index >= total_questions:
            # All questions already answered
            completion_msg = (
                "All questions have been completed. "
                "Your intake is ready for submission."
            )
            yield _format_sse({
                "type": "message",
                "content": completion_msg,
            })
            if audit:
                audit.assistant_message(
                    completion_msg, "mock_agent", is_retry=False,
                )
        else:
            current_question = questions[current_index]
            q_id = current_question["id"]
            q_text = current_question.get("text", "")

            # Simulate the agent accepting and validating the answer
            ack_msg = f"Thank you for your response to: \"{q_text}\""
            yield _format_sse({
                "type": "message",
                "content": ack_msg,
            })
            if audit:
                audit.assistant_message(ack_msg, "mock_agent", is_retry=False)

            # Simulate tool calls the agent would make
            yield _format_sse({"type": "tool_call", "name": "store_answer"})
            if audit:
                audit.tool_call("mock_agent", "store_answer", {"question_id": q_id, "response": message})

            yield _format_sse({"type": "tool_call", "name": "advance_question"})
            if audit:
                audit.tool_call("mock_agent", "advance_question", {"from_index": current_index})

            # Update state as the agent tools would
            if "answers" not in state:
                state["answers"] = {}

            state["answers"][q_id] = {
                "response": message,
                "validated": True,
                "skipped": False,
                "attempts": 0,
            }
            state["current_question_index"] = current_index + 1
            state["current_question_validated"] = False
            state["current_question_attempts"] = 0
            state["current_guidance"] = None

            new_index = state["current_question_index"]

            # Emit state change events (progress, step_change, ui_control)
            async for event in _emit_state_change_events(
                pre_snapshot, state, config
            ):
                yield event

            # Ask the next question or indicate completion
            if new_index < total_questions:
                next_question = questions[new_index]
                next_q_text = next_question["text"]
                yield _format_sse({
                    "type": "message",
                    "content": next_q_text,
                })
                if audit:
                    audit.assistant_message(
                        next_q_text, "mock_agent", is_retry=False,
                    )
            else:
                state["status"] = "completed"
                done_msg = (
                    "All questions have been answered. "
                    "Your intake is now complete!"
                )
                yield _format_sse({
                    "type": "message",
                    "content": done_msg,
                })
                if audit:
                    audit.assistant_message(
                        done_msg, "mock_agent", is_retry=False,
                    )

        logger.info(
            "",
            extra={
                "event_data": {
                    "event": "chat.mock_response",
                    "session_id": session_id,
                    "trace_id": trace_id,
                    "question_index": state.get("current_question_index", 0),
                }
            },
        )

    except Exception as exc:
        logger.error(
            "",
            extra={
                "event_data": {
                    "event": "chat.error",
                    "session_id": session_id,
                    "trace_id": trace_id,
                    "error": str(exc),
                }
            },
        )
        yield _format_sse({
            "type": "error",
            "message": f"An error occurred while processing your message: {exc}",
            "retryable": True,
        })

    yield "data: [DONE]\n\n"


# =============================================================================
# Real agent implementation (placeholder for ADK integration)
# =============================================================================


async def _agent_event_stream(
    session_id: str,
    user_id: str,
    message: str,
    session_service: object,
    trace_id: str,
    audit: AuditLogger | None = None,
    runner: object | None = None,
) -> AsyncGenerator[str, None]:
    """Streams SSE events from the ADK agent runner.

    Sends the user message through the ADK Runner, processes agent events,
    and emits SSE events for the frontend. After the agent completes,
    detects state changes and emits progress, step_change, ui_control,
    and submission_result events.

    The logging callbacks attached to the agent tree are activated by
    setting the ``current_audit_logger`` context variable before running.
    This enables automatic logging of all LLM calls and tool invocations
    without threading the audit logger through every agent.

    Args:
        session_id: The session identifier.
        user_id: The user identifier.
        message: The user's message text.
        session_service: The InMemorySessionService instance.
        trace_id: Trace ID for log correlation.
        audit: Optional AuditLogger for structured audit logging.
        runner: The ADK Runner instance from app.state.

    Yields:
        SSE-formatted event strings.
    """
    if runner is None:
        logger.error(
            "",
            extra={
                "event_data": {
                    "event": "chat.runner_missing",
                    "session_id": session_id,
                    "trace_id": trace_id,
                }
            },
        )
        yield _format_sse({
            "type": "error",
            "message": "Agent runner not initialized. Check server startup logs.",
            "retryable": False,
        })
        yield "data: [DONE]\n\n"
        return

    # Set the callback audit logger so ADK logging callbacks can emit
    # structured events for this request's LLM calls and tool invocations
    callback_audit = CallbackAuditLogger(
        trace_id=trace_id,
        session_id=session_id,
    )
    token = current_audit_logger.set(callback_audit)

    # Maximum number of silent retries for transient 429/RESOURCE_EXHAUSTED
    # errors from the Gemini API. Uses exponential backoff (1s, 2s, 4s).
    max_retries = 3

    try:
        # Access internal storage directly — get_session returns a merged copy
        internal = session_service.sessions[APP_NAME][user_id][session_id]
        state = internal.state
        config = state.get("config", {})

        pre_snapshot = _take_state_snapshot(state)

        # Wrap the user message in ADK's Content format
        user_content = genai_types.Content(
            role="user",
            parts=[genai_types.Part(text=message)],
        )

        # Retry loop — silently retries on 429/RESOURCE_EXHAUSTED errors
        # so the user doesn't see transient rate-limit errors from the LLM
        agent_succeeded = False
        for attempt in range(max_retries):
            try:
                async for event in runner.run_async(
                    user_id=user_id,
                    session_id=session_id,
                    new_message=user_content,
                ):
                    # Agent error — check if it's a retryable 429
                    if event.error_code or event.error_message:
                        error_msg = (
                            event.error_message
                            or f"Agent error: {event.error_code}"
                        )
                        logger.warning(
                            "",
                            extra={
                                "event_data": {
                                    "event": "chat.agent_error",
                                    "session_id": session_id,
                                    "trace_id": trace_id,
                                    "error_code": str(
                                        event.error_code
                                    ) if event.error_code else None,
                                    "error_message": event.error_message,
                                }
                            },
                        )
                        if _is_rate_limit_error(error_msg):
                            raise _RateLimitError(error_msg)
                        yield _format_sse({
                            "type": "error",
                            "message": error_msg,
                            "retryable": True,
                        })
                        continue

                    # Function calls — emit tool_call events for frontend
                    function_calls = event.get_function_calls()
                    if function_calls:
                        for fc in function_calls:
                            tool_name = fc.name if fc.name else "unknown"
                            yield _format_sse({
                                "type": "tool_call",
                                "name": tool_name,
                            })

                    # Final response with text — emit message event
                    if event.is_final_response():
                        if event.content and event.content.parts:
                            text_parts = [
                                part.text
                                for part in event.content.parts
                                if part.text
                            ]
                            if text_parts:
                                full_text = "".join(text_parts)
                                yield _format_sse({
                                    "type": "message",
                                    "content": full_text,
                                })
                                if audit:
                                    agent_name = getattr(
                                        event, "author", None,
                                    ) or "unknown"
                                    audit.assistant_message(
                                        full_text,
                                        agent_name,
                                        is_retry=False,
                                    )

                # If we reach here, the agent stream completed without
                # a rate-limit error — break out of the retry loop
                agent_succeeded = True
                break

            except _RateLimitError as rle:
                wait_seconds = 2 ** attempt  # 1s, 2s, 4s
                logger.warning(
                    "",
                    extra={
                        "event_data": {
                            "event": "chat.rate_limit_retry",
                            "session_id": session_id,
                            "trace_id": trace_id,
                            "attempt": attempt + 1,
                            "max_retries": max_retries,
                            "wait_seconds": wait_seconds,
                            "error": str(rle),
                        }
                    },
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(wait_seconds)
                    # Re-snapshot state before retrying
                    pre_snapshot = _take_state_snapshot(state)
                else:
                    # All retries exhausted — surface the error to the user
                    yield _format_sse({
                        "type": "error",
                        "message": (
                            "The AI service is temporarily busy. "
                            "Please try again in a few seconds."
                        ),
                        "retryable": True,
                    })

        # After the agent stream completes, detect state changes and
        # emit progress, step_change, ui_control, and submission events
        if agent_succeeded:
            state = internal.state
            async for event_str in _emit_state_change_events(
                pre_snapshot, state, config,
            ):
                yield event_str

            logger.info(
                "",
                extra={
                    "event_data": {
                        "event": "chat.agent_response",
                        "session_id": session_id,
                        "trace_id": trace_id,
                        "question_index": state.get(
                            "current_question_index", 0,
                        ),
                    }
                },
            )

    except Exception as exc:
        # Check if the outer exception is a rate-limit error that somehow
        # escaped the retry loop (e.g., thrown during session access)
        error_str = str(exc)
        if _is_rate_limit_error(error_str):
            yield _format_sse({
                "type": "error",
                "message": (
                    "The AI service is temporarily busy. "
                    "Please try again in a few seconds."
                ),
                "retryable": True,
            })
        else:
            logger.error(
                "",
                extra={
                    "event_data": {
                        "event": "chat.error",
                        "session_id": session_id,
                        "trace_id": trace_id,
                        "error": error_str,
                    }
                },
            )
            yield _format_sse({
                "type": "error",
                "message": (
                    "An error occurred while processing your message: "
                    f"{exc}"
                ),
                "retryable": True,
            })

    finally:
        current_audit_logger.reset(token)

    yield "data: [DONE]\n\n"


# ---------------------------------------------------------------------------
# Rate-limit retry helpers
# ---------------------------------------------------------------------------


class _RateLimitError(Exception):
    """Internal exception raised when a 429/RESOURCE_EXHAUSTED error is
    detected during agent execution, triggering the retry loop."""


def _is_rate_limit_error(error_text: str) -> bool:
    """Checks whether an error string indicates a rate-limit (429) error.

    Matches common patterns from the Google Gemini API including
    RESOURCE_EXHAUSTED status codes and HTTP 429 responses.

    Args:
        error_text: The error message string to check.

    Returns:
        True if the error appears to be a rate-limit/quota error.
    """
    lower = error_text.lower()
    return (
        "resource_exhausted" in lower
        or "429" in error_text
        or "rate limit" in lower
        or "quota" in lower
    )
