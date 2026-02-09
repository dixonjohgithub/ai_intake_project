# Code Review: Connect FastAPI to ADK Agent Runner

## Review Reference

- **Feature:** MVP1 Intake System
- **Track:** Integration
- **Task:** 2.0 — Connect FastAPI to ADK Agent runner
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-integration.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-integration-task-2.md`

## Code Structure Overview

```
main.py lifespan() → build_orchestrator() → Runner(agent, session_service)
                                                     ↓
chat.py chat() → _agent_event_stream(runner) → runner.run_async() → Event processing → SSE events
                   ↓                                                    ↓
         set current_audit_logger              _emit_state_change_events() → progress/step/ui_control SSE
                   ↓
         logging_callbacks.py (automatic LLM/tool logging)
```

## File-by-File Review

### `backend/app/main.py`

**Purpose:** FastAPI application entry point — initializes all shared resources at startup.

**Approach:** Builds the orchestrator agent tree and ADK Runner once in the `lifespan()` function, storing both on `application.state`. This follows the "build once, share across requests" pattern since the agent tree is stateless.

**Walkthrough:**
1. After creating the `InMemorySessionService` and `session_lookup` dict, the orchestrator is built via `build_orchestrator()` (line 85)
2. The orchestrator is stored on `application.state.agent` for reference
3. The `Runner` is created with `app_name="intake_system"` matching the value in `sessions.py` (line 90-94)
4. The Runner is stored on `application.state.runner` for the chat endpoint to use

**Documentation:** The lifespan function has a clear docstring. Inline comments explain why the agent tree is stateless and safe to share, and why `app_name` must match.

**Readability:** Clean and well-organized. The startup sequence follows a logical order: logging → config service → session service → lookup map → agent → runner → config loading.

**Issues Found:**
- None — code is minimal and correct.

### `backend/app/routes/chat.py`

**Purpose:** Chat SSE streaming endpoint — processes user messages through agents and emits SSE events.

**Approach:** The `_agent_event_stream()` function wraps the ADK Runner's async generator, processing each event and emitting the appropriate SSE event type. State change detection uses a snapshot-and-compare pattern.

**Walkthrough:**

1. **Guard clause** (lines 534-551): If runner is None, logs the error and emits an error SSE event with `retryable: False`. Returns immediately.

2. **Callback logger setup** (lines 555-559): Creates a `CallbackAuditLogger` with the request's trace_id and session_id, then sets it on the `current_audit_logger` context variable. This enables the shared logging callbacks to emit request-scoped events.

3. **State snapshot** (lines 563-567): Accesses the internal session storage directly (not `get_session()` which returns a merged copy) and captures a pre-processing snapshot.

4. **Message wrapping** (lines 570-573): Wraps the user's text message in ADK's `genai_types.Content` format.

5. **Event processing loop** (lines 575-626):
   - Error events → emit error SSE with retryable flag
   - Function calls → emit tool_call SSE events (audit logging handled by callbacks)
   - Final response with text → emit message SSE, log via audit logger

6. **Post-stream state changes** (lines 630-634): Re-reads state from internal storage and calls `_emit_state_change_events()` to emit progress, step_change, ui_control, and submission_result SSE events based on what changed.

7. **Cleanup** (lines 671-672): Resets the context variable in a `finally` block to prevent leaks.

8. **Stream termination** (line 674): Always emits `[DONE]` as the final event.

**Documentation:** Full docstring with description, all parameters, and yields. Inline comments explain the callback logger pattern and why direct storage access is needed.

**Readability:** Good flow — guard clause first, setup, main loop, post-processing, cleanup. The event processing within the loop uses clear `if` blocks for each event type. Variable names are descriptive (`callback_audit`, `pre_snapshot`, `user_content`, `text_parts`).

**Issues Found:**
- None — code follows established patterns and is well-documented.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | ✅ | `_agent_event_stream` has full Google-style docstring |
| Comments explain "why" not "what" | ✅ | Comments explain callback pattern, direct storage access, and ADK format requirements |
| No `console.log` or `print()` | ✅ | All logging uses `logging.getLogger("app")` |
| Type hints on all Python functions | ✅ | Full type hints including `AsyncGenerator[str, None]` return type |
| No `any` types in TypeScript | N/A | No TypeScript modified |
| Error handling on async operations | ✅ | Try/except wraps the entire agent processing with error SSE fallback |
| Descriptive variable/function names | ✅ | `callback_audit`, `pre_snapshot`, `user_content`, `text_parts` |
| No deep nesting (max 2-3 levels) | ✅ | Max 3 levels in the event processing loop (for → if → if) |
| Tests cover happy path | ✅ | 372 backend tests pass; mock agent path fully tested |
| No hardcoded strings for config values | ✅ | `APP_NAME` constant used consistently |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The Runner integration in `main.py` is clean and minimal — 4 lines of setup in the right place. The `_agent_event_stream()` implementation in `chat.py` is well-structured with clear error handling, proper context variable management, and a logical flow from message processing to state change detection. The code follows established patterns (snapshot-and-compare, SSE formatting, audit logging) and is consistent with the mock agent implementation. Ready to proceed to Task 3.0 (end-to-end testing).
