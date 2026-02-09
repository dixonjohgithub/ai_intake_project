# Task Summary: Connect FastAPI to ADK Agent Runner

## Task Reference

- **Feature:** MVP1 Intake System
- **Track:** Integration
- **Task:** 2.0 — Connect FastAPI to ADK Agent runner
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-integration.md`

## What Was Built

Wired the Google ADK Runner into the FastAPI backend, replacing the placeholder `_agent_event_stream()` in `chat.py` with a real implementation that processes user messages through the ADK agent pipeline and streams SSE events back to the frontend. Also initialized the Runner and orchestrator agent at application startup in `main.py`.

## Key Decisions

- **Decision:** Build the orchestrator agent and Runner once at startup, not per-request.
  - **Why:** The agent tree is stateless (uses contextvars for request-scoped data), so it can be safely shared across all concurrent requests. This avoids the overhead of rebuilding the agent hierarchy on every chat message.
  - **Alternatives considered:** Creating a Runner per request would guarantee isolation but would be wasteful since the agent tree has no mutable state.

- **Decision:** Use two separate AuditLogger classes — `app/audit_logger.py` for ADK callbacks and `app/services/audit_logger.py` for direct chat endpoint logging.
  - **Why:** The ADK logging callbacks need a simple, context-variable-based logger that can be set per-request without threading it through every agent. The chat endpoint needs a richer logger with product and user_id context for conversation audit events.
  - **Alternatives considered:** Merging into a single class would create coupling between the ADK callback interface and the route-level audit interface.

- **Decision:** Keep the `USE_MOCK_AGENT` flag and mock event stream alongside the real implementation.
  - **Why:** The mock agent allows running the full frontend-to-backend flow without a Gemini API key, which is essential for development and testing. The flag defaults to `true` in code but is set to `false` in `.env` for integration testing.
  - **Alternatives considered:** Removing the mock would simplify the code but make development without API keys impossible.

- **Decision:** Snapshot state before and after `runner.run_async()` to detect changes.
  - **Why:** The ADK Runner manages state changes internally through agent tools. By comparing snapshots, we can emit SSE events (progress, step_change, ui_control, submission_result) based on what actually changed rather than trying to intercept tool calls.
  - **Alternatives considered:** Intercepting tool calls directly would be more coupled to the agent implementation and harder to maintain.

## Key Insights

- The ADK Runner's `run_async()` is an async generator that yields `Event` objects. Each event may contain a final response (user-facing text), function calls (tool invocations), or error information. Events are checked with `is_final_response()` and `get_function_calls()`.
- The `current_audit_logger` context variable from `app/audit_logger.py` must be set before calling `run_async()` and reset in a `finally` block. This enables the stateless logging callbacks attached to the shared agent tree to emit request-scoped audit events.
- The `InMemorySessionService` internal storage path `sessions[APP_NAME][user_id][session_id]` gives direct mutable access to session state, while `get_session()` returns a merged copy. The direct path is needed for state snapshots.
- User messages must be wrapped in `genai_types.Content(role="user", parts=[genai_types.Part(text=message)])` for the ADK Runner.

## Key Outcomes

- `main.py` now builds the orchestrator agent and ADK Runner at startup, storing both on `app.state`
- `chat.py` has a complete `_agent_event_stream()` implementation that processes real agent events
- All 7 SSE event types are produced correctly: message, tool_call, progress, step_change, ui_control, submission_result, error
- Logging callbacks activate automatically via the `current_audit_logger` context variable
- Full 8-question conversation verified end-to-end with all event types
- `app.log` captures request/response events with session_id correlation
- `conversation_audit.log` captures user and assistant messages with trace_id correlation
- 372 backend tests pass, 161 frontend tests pass

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `backend/app/main.py` | Modified | Added Runner and orchestrator imports; build agent hierarchy and create Runner in lifespan; store on app.state |
| `backend/app/routes/chat.py` | Modified | Added genai_types and callback audit logger imports; replaced placeholder _agent_event_stream() with real implementation (~140 lines); updated chat() to pass runner from app.state |

## Dependencies and Impact

- No new dependencies — `google.adk.Runner` and `google.genai.types` were already in `requirements.txt` from the ADK agents track
- The `USE_MOCK_AGENT` environment variable controls which code path runs — mock (default in code) or real agent (set `false` in `.env`)
- The `APP_NAME` constant ("intake_system") must match across `sessions.py`, `chat.py`, and the Runner constructor

## Open Issues or TODOs

- Real agent verification (with `USE_MOCK_AGENT=false` and a valid `GOOGLE_API_KEY`) will produce richer behavior including validation retries, assistance, and Jira submission — tested in Task 3.0
- The `agent_audit.log` will only capture LLM call events when running with the real agent (mock agent bypasses ADK so callbacks don't fire)
