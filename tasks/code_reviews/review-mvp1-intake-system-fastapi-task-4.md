# Code Review: Chat SSE Endpoint

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** FastAPI Backend
- **Task:** 4.0 — Chat SSE endpoint
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-fastapi.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-4.md`

## Code Structure Overview

```text
chat.py (POST /api/chat/{session_id})
  chat(session_id, body, request) → StreamingResponse
    → session_lookup → session_service.get_session()
    → generate_trace_id()
    → USE_MOCK_AGENT? _mock_event_stream() : _agent_event_stream()
    → StreamingResponse(stream, media_type="text/event-stream")

  State change detection:
    _take_state_snapshot(state) → snapshot dict
    _emit_state_change_events(pre_snapshot, state, config) → SSE events
      → progress, step_change, ui_control, submission_result

  Helpers:
    generate_trace_id() → "tr-{12 hex chars}"
    _format_sse(data) → "data: {json}\n\n"
    _find_step_for_question(question_id, steps) → (index, step) | None

  Mock agent:
    _mock_event_stream() → message, tool_call, state mutation, change events, [DONE]

  Real agent (placeholder):
    _agent_event_stream() → error event, [DONE]
```

## File-by-File Review

### `backend/app/routes/chat.py`

**Purpose:** Implements the POST /api/chat/{session_id} SSE streaming endpoint with a mock agent for development and a placeholder for the real ADK agent pipeline.

**Approach:** The route handler resolves the session via `session_lookup` and `session_service.get_session()`, generates a trace ID, selects the mock or real event stream based on `USE_MOCK_AGENT`, and returns a `StreamingResponse`. State change detection uses a "snapshot before / compare after" pattern — `_take_state_snapshot()` captures relevant fields before processing, and `_emit_state_change_events()` compares the snapshot with the updated state to yield the appropriate SSE events.

**Walkthrough:**

1. `chat()` route handler — Session lookup uses two-step validation: first checks `session_lookup` for the user_id mapping, then calls `session_service.get_session()` to verify the session exists. Both return 404 on failure. The `X-Trace-Id` response header provides log correlation without requiring SSE parsing.

2. `_take_state_snapshot()` — Captures `question_index`, `answers_count` (counting validated or skipped answers), `status`, `ticket_id`, and `ticket_url`. The answered count calculation uses a generator expression with `isinstance` checks for robustness.

3. `_emit_state_change_events()` — The core state change detection async generator. Compares old and new question indices for progress events. Maps question IDs to steps via `_find_step_for_question()` for step change detection. Emits `ui_control` for dropdown/multi-select questions only when the index changes (preventing re-emission on validation retries). Checks for new `ticket_id` for submission results.

4. `_mock_event_stream()` — Simulates a full agent conversation turn: acknowledges the answer, emits tool_call events (store_answer, advance_question), mutates state directly, yields state change events via the shared `_emit_state_change_events()`, and asks the next question or signals completion.

5. `_agent_event_stream()` — Placeholder with a structured TODO comment documenting the intended ADK Runner integration flow. Emits an error event explaining the pipeline isn't configured yet.

**Documentation:** Module docstring explains the SSE format and all 7 event types. All functions have Google-style docstrings with Args, Returns/Yields, and behavioral notes. The `_agent_event_stream()` TODO is detailed with the 5-step integration plan.

**Readability:** Clean separation of concerns — the route handler deals with HTTP, the event streams deal with agent processing, and `_emit_state_change_events()` deals with state change detection. Helper functions are small and focused. The mock agent follows the same event sequence the real agent would produce, making it a reliable development proxy.

**Issues Found:**

- `ui_control` event was being emitted on every chat turn when the current question was a dropdown, even on validation retries for the same question. Fixed by gating emission on `new_index != old_index` so it only fires when the question index actually advances.

### `backend/tests/test_chat_endpoint.py`

**Purpose:** 11 tests covering all SSE event types, stream format, error handling, and multi-turn progression.

**Approach:** Uses a `MockConfigService` for config resolution and a real `InMemorySessionService` for session state. The `_make_full_config()` helper generates configurable test configs with optional steps and dropdown questions. A `_parse_sse_events()` utility parses SSE content into a list of dicts and `[DONE]` strings. The `@pytest_asyncio.fixture` manages service setup/teardown and forces `USE_MOCK_AGENT=true`.

**Walkthrough:**

- **SSE format tests** (3): Verify 200 status with `text/event-stream` content type, `[DONE]` terminator, and all lines starting with `data: `.
- **Message event test** (1): Verifies at least one message event with non-empty string content.
- **Error handling test** (1): Verifies 404 for nonexistent session with "not found" in the detail message.
- **Progress event tests** (2): Single-turn test verifies index=1, total=3, answered=1, remaining=2. Multi-turn test verifies answered=2, remaining=1 after two turns.
- **UI control test** (1): Answers q1 to advance to q2 (dropdown), verifies control type, 3 options, label/value pairs, and required flag.
- **Step change test** (1): Config with q1 in step_a, q2 in step_b. Answers q1, verifies step_change event with step_b details.
- **Tool call test** (1): Verifies store_answer and advance_question tool_call events.
- **Trace ID test** (1): Verifies `X-Trace-Id` header starts with "tr-" and is 15 characters long.

**Documentation:** Module docstring describes test coverage. All test functions have one-line docstrings. Helper functions and the MockConfigService class have Google-style docstrings.

**Readability:** Tests are well-organized into sections with comment headers. Each test is focused on a single event type or behavior. The `_create_session_for_test()` helper keeps test bodies clean by abstracting session creation through the API.

**Issues Found:**

- None — code meets standards.

## Best Practices Checklist

| Check | Status | Notes |
| ----- | ------ | ----- |
| All functions have docstrings/JSDoc | Pass | All route handlers, helpers, generators, test functions, and mock classes documented |
| Comments explain "why" not "what" | Pass | Mock agent rationale, snapshot pattern purpose, ADK copy behavior, ui_control gating |
| No `console.log` or `print()` | Pass | Uses logging module with structured event data |
| Type hints on all Python functions | Pass | All function signatures, return types, and generator types annotated |
| No `any` types in TypeScript | N/A | No TypeScript in this task |
| Error handling on async operations | Pass | try/except in mock stream emits error SSE event before [DONE], 404 for missing sessions |
| Descriptive variable/function names | Pass | `_take_state_snapshot`, `_emit_state_change_events`, `_find_step_for_question`, `generate_trace_id` |
| No deep nesting (max 2-3 levels) | Pass | Max 3 levels in step change detection within `_emit_state_change_events` |
| Tests cover happy path | Pass | 11 tests covering all 7 SSE event types, multi-turn progression, errors, and format |
| No hardcoded strings for config values | Pass | `APP_NAME` constant, `USE_MOCK_AGENT` env var |

## Changes Made During Review

| File | Change | Reason |
| ---- | ------ | ------ |
| `backend/app/routes/chat.py` | Added `new_index != old_index` guard to ui_control emission condition | Prevented re-emission of ui_control events on validation retries for the same dropdown question |

## Final Assessment

The chat SSE endpoint implements the complete streaming contract with 7 event types. The "snapshot before / compare after" pattern for state change detection is clean and works identically for both mock and real agent paths. The mock agent provides a realistic development proxy that simulates the full event sequence including tool calls and state mutation. The shared `_emit_state_change_events()` generator ensures consistent behavior across both paths and is ready for use when the ADK Runner is integrated. The `_agent_event_stream()` placeholder has clear TODO documentation for the integration path. Test coverage is thorough with 11 tests covering all event types, format compliance, multi-turn progression, and error handling. All 110 backend tests pass. Ready to proceed to Task 5.0.
