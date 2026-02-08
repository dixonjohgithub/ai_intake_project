# Task Summary: Logging Integration with Endpoints

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** FastAPI Backend
- **Task:** 6.0 — Logging integration with endpoints
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-fastapi.md`

## What Was Built

Integrated the `AuditLogger` into the chat SSE endpoint so every chat request produces structured audit events: `conversation.user_message` (with question context), `conversation.assistant_message` for each agent response, and `agent.tool_call` for each tool invocation. Added an HTTP request/response logging middleware (`RequestLoggingMiddleware`) that emits `app.request` and `app.response` events on every request, including extracted session_id from URL paths and latency measured via `AuditLogger.timed()`. The startup logging (`app.startup`, `app.config_loaded`) and config error logging (`app.config_error`) were already implemented from earlier tasks. Wrote 9 integration tests covering all three areas.

## Key Decisions

- **Decision:** Made the `audit` parameter optional (`AuditLogger | None = None`) in both `_mock_event_stream()` and `_agent_event_stream()`.
  - **Why:** Preserves backward compatibility with existing tests that call these functions without an audit logger. The `if audit:` guard keeps audit logging non-disruptive — if no logger is provided, the stream functions behave exactly as before.

- **Decision:** Used `BaseHTTPMiddleware` from Starlette for request/response logging rather than a custom ASGI wrapper.
  - **Why:** `BaseHTTPMiddleware` provides a clean `dispatch(request, call_next)` interface that's idiomatic for FastAPI. The slight overhead is negligible for a logging middleware, and the readability gain is significant.

- **Decision:** Extracted session_id from the URL path using a regex (`/api/(?:chat|sessions)/([^/]+)`) rather than parsing the request body.
  - **Why:** The request body is a stream that can only be consumed once in middleware (reading it would break downstream handlers). The URL path always contains the session_id for chat and session-status endpoints, so regex extraction is sufficient without body parsing complications.

- **Decision:** Built question context from the session state's config and current_question_index rather than waiting for the mock agent to process.
  - **Why:** The `user_message` audit event should capture what the user was responding to at the time the message arrived, not after the agent processes it. Reading the current question from state before stream processing gives accurate context.

## Key Insights

- The `AuditLogger.timed()` context manager integrates naturally with middleware — wrap `call_next(request)` in a `with timed()` block and the latency_ms is automatically available for the response log event.
- Starlette's `BaseHTTPMiddleware` runs after CORS middleware in the middleware stack, so request logging only captures requests that pass CORS checks — this avoids noisy preflight logging.
- The `caplog` pytest fixture with `at_level()` scoped to a specific logger name is the cleanest way to test audit events — it captures actual log records without mocking, and the scope prevents cross-contamination between different log streams.

## Key Outcomes

- Chat endpoint creates `AuditLogger` per-request with session_id, user_id, product, and trace_id
- `conversation.user_message` logged with message text and question context (id, text, type)
- `conversation.assistant_message` logged for every mock agent response (3 per turn: ack, next question, or completion)
- `agent.tool_call` logged for store_answer and advance_question tool invocations
- `RequestLoggingMiddleware` emits `app.request` and `app.response` for every HTTP request
- Session_id extracted from URL paths via regex for log correlation
- Response latency measured with `AuditLogger.timed()` and included in `app.response` events
- 9 new tests, 199 total backend tests passing

## Files Created or Modified

| File | Action | Description |
| ---- | ------ | ----------- |
| `backend/app/routes/chat.py` | Modified | Added AuditLogger creation, user_message, assistant_message, and tool_call audit logging |
| `backend/app/main.py` | Modified | Added RequestLoggingMiddleware with app.request and app.response events |
| `backend/tests/test_logging_integration.py` | Created | 9 tests covering chat audit events, middleware logging, and startup events |

## Dependencies and Impact

- **Dependencies used:** `starlette.middleware.base.BaseHTTPMiddleware` (bundled with FastAPI), `AuditLogger` from Task 5.0.
- **Impact on other tracks:** The audit log events provide an observable record of all chat interactions, which will be valuable for debugging agent behavior during ADK integration.
- **Follow-up:** When the real agent pipeline is integrated, the `_agent_event_stream()` function should use the `audit` parameter to log LLM requests/responses and tool calls from the ADK Runner events.

## Open Issues or TODOs

- None — all sub-tasks complete. This is the final task in the FastAPI Backend track.
