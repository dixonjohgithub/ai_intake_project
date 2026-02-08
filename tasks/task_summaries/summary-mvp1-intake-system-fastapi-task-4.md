# Task Summary: Chat SSE Endpoint

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** FastAPI Backend
- **Task:** 4.0 — Chat SSE endpoint
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-fastapi.md`

## What Was Built

Implemented the `POST /api/chat/{session_id}` SSE streaming endpoint that accepts user messages and streams back agent responses, progress updates, step changes, UI control signals, and submission results. Built a mock agent that simulates full conversation turns (guarded by `USE_MOCK_AGENT=true`) and structured the real agent path as a placeholder for ADK Runner integration. Implemented trace ID generation, state snapshot-based change detection, and error handling with SSE error events. Wrote 11 tests covering all SSE event types and edge cases.

## Key Decisions

- **Decision:** Used a "snapshot before / compare after" pattern for detecting state changes rather than hooking into individual tool calls.
  - **Why:** This approach works identically for both mock and real agent paths — the stream doesn't need to know how state changed, only what changed. It also avoids coupling the SSE emission logic to the ADK event processing loop.
  - **Alternatives considered:** Emitting events inline during tool processing — rejected because the real agent path processes events asynchronously and state changes happen inside the runner.

- **Decision:** The mock agent modifies InMemorySessionService's internal storage directly rather than going through `append_event()` with state_delta.
  - **Why:** The mock is a development convenience, not a production path. Direct state mutation is simpler and more transparent for testing. The real agent path will use `runner.run_async()` which handles state through the proper ADK event pipeline.

- **Decision:** Defaulted `USE_MOCK_AGENT` to `"true"` (not `"false"`) since the real agent pipeline isn't wired yet.
  - **Why:** Prevents confusing error messages when developers start the backend for the first time. When the agent pipeline is ready, the default can be flipped.

- **Decision:** Extracted `_emit_state_change_events()` as a shared async generator used by both mock and real paths.
  - **Why:** The state change detection and event emission logic is identical regardless of whether the state was changed by a mock or real agent. Sharing it prevents duplication and ensures consistent behavior.

## Key Insights

- SSE format requires `"data: "` prefix on every line and `"\n\n"` after each event. The `[DONE]` terminator is a raw string, not JSON — this matches the OpenAI streaming convention that frontends commonly support.
- The `_find_step_for_question()` helper maps a question ID to its step by scanning the steps config. This is called during step change detection to compare the old and new question's steps.
- The mock agent simulates tool calls (store_answer, advance_question) by emitting tool_call events and directly mutating state, giving the frontend the same event sequence it would see from the real agent.
- The `X-Trace-Id` response header lets the frontend correlate its requests with backend logs without parsing the SSE stream.

## Key Outcomes

- `POST /api/chat/{session_id}` returns a `StreamingResponse` with `text/event-stream` media type
- 7 SSE event types implemented: message, tool_call, progress, step_change, ui_control, submission_result, error
- Mock agent simulates full conversation turns with state mutation and all event types
- Real agent path structured with TODO comments for ADK Runner integration
- `generate_trace_id()` produces `"tr-{12 hex chars}"` format trace IDs
- 11 new tests, 110 total backend tests passing
- Chat route was already registered in main.py from Task 1.0

## Files Created or Modified

| File | Action | Description |
| ---- | ------ | ----------- |
| `backend/app/routes/chat.py` | Modified | Full SSE endpoint with mock agent, state change detection, all event types |
| `backend/tests/test_chat_endpoint.py` | Created | 11 tests covering SSE format, events, errors, progress, steps, dropdown |

## Dependencies and Impact

- **Dependencies used:** `InMemorySessionService` internal storage access (same pattern as session endpoint tests).
- **Impact on other tracks:** The SSE event format and types establish the contract the frontend SSE consumer must parse. The mock agent provides a working backend for frontend development before the real agent is ready.
- **Follow-up:** When the ADK agent pipeline is complete, implement `_agent_event_stream()` to replace the mock path. The `_emit_state_change_events()` function is already built and ready to use.

## Open Issues or TODOs

- `_agent_event_stream()` is a placeholder — needs ADK Runner wiring when the agent pipeline is ready (marked with `TODO(integration)`).
