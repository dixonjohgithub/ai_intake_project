# Code Review: ADK Logging Callbacks & Adapter Logging

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 7.0 — ADK logging callbacks & adapter logging
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-7.md`

## Code Structure Overview

The logging system has three layers: AuditLogger (structured methods wrapping Python loggers), stateless callback functions (ADK-compatible, read from contextvars), and integration points (orchestrator wiring, adapter audit, validation logging).

```
AuditLogger (audit_logger.py)
  → 12 structured methods + context variable

Stateless Callbacks (logging_callbacks.py)
  → 4 module-level callback functions
  → 2 ContextVars for request-scoped timing (_llm_start_times, _tool_start_times)
  → attach_logging_callbacks() recursive walker

Integration Points:
  → orchestrator.py — build_orchestrator() always attaches callbacks
  → jira_adapter.py — platform_request / platform_response / platform_error
  → validation_agent.py — validation_decision via context variable
  → submit_tool.py — passes audit to adapter via context variable
```

## File-by-File Review

### `backend/app/audit_logger.py`

**Purpose:** Provides the AuditLogger class and the `current_audit_logger` context variable for request-scoped access.

**Approach:** Each method builds a data dict from `_base_data()` (with trace_id and session_id), adds event-specific fields, and logs to the appropriate Python logger. All methods use the `extra={"event_data": data}` pattern that the existing JSONFormatter merges into the log output.

**Walkthrough:**
- `_base_data()`: Returns dict with trace_id and optionally session_id.
- Agent audit methods: `llm_request`, `llm_response`, `tool_call`, `tool_result`, `agent_transfer`, `validation_decision` — all log to `agent_audit`.
- Platform audit methods: `platform_request`, `platform_response`, `platform_submission` — log to `platform_audit` at INFO. `platform_error` logs at ERROR level.
- `timed()`: Context manager that yields a timing dict. After the block, `elapsed_ms` is set. Used by JiraAdapter to measure API call latency.
- `current_audit_logger`: ContextVar with default None. Set by the FastAPI endpoint, read by tools and adapters.

**Documentation:** Complete docstrings on all methods including Args and Returns. Module docstring explains the purpose of both the class and the context variable.

**Readability:** Clean separation — each method is 5-10 lines, builds a dict, logs it. The `_base_data()` helper avoids repetition across all methods. `validation_decision` truncates `user_response` to 200 chars with a comment explaining why.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/logging_callbacks.py`

**Purpose:** ADK-compatible stateless callback functions that bridge between ADK's callback system and AuditLogger, safe for concurrent requests sharing a single agent tree.

**Approach:** Four module-level functions match ADK's callback signatures. Each function reads the current request's AuditLogger from `current_audit_logger` context variable and is a no-op when none is set. Timing data for latency calculation is stored in two `ContextVar[dict[str, float]]` variables (`_llm_start_times`, `_tool_start_times`) so concurrent requests don't interfere. `attach_logging_callbacks()` walks the agent tree recursively to set all four functions on every LlmAgent.

**Walkthrough:**
- `_llm_start_times`, `_tool_start_times`: ContextVars holding per-request timing dicts. Lazily initialized by `_get_llm_times()` and `_get_tool_times()`.
- `_get_agent_name(context)`: Extracts agent name from `context._invocation_context.agent.name` with try/except fallback to "unknown".
- `before_model_callback`: Reads audit from contextvars. Records start time keyed by agent name, logs `llm_request`.
- `after_model_callback`: Reads audit from contextvars. Pops start time, calculates latency, logs `llm_response` with model version and finish reason.
- `before_tool_callback`: Reads audit from contextvars. Records start time keyed by function_call_id, logs `tool_call`. Detects `transfer_to_agent` tool and logs `agent_transfer` separately.
- `after_tool_callback`: Reads audit from contextvars. Pops start time, calculates latency, logs `tool_result`.
- `attach_logging_callbacks(agent)`: Walks tree, sets all 4 callbacks on every LlmAgent. No `audit` parameter — callbacks read from contextvars at call time.
- `_set_callbacks_recursive(agent)`: Sets 4 module-level function references on LlmAgents, recurses into sub_agents of all agent types.

**Concurrency safety:** All state is in contextvars. The functions themselves are stateless — they read `current_audit_logger` and timing dicts from the current async context. The agent tree is built once at startup with callbacks attached. Each request sets its own `current_audit_logger` and gets its own timing dicts via lazy initialization in `_get_llm_times()` / `_get_tool_times()`.

**Documentation:** Complete docstrings on all functions. Module docstring explains the concurrency model and usage pattern. Comments explain why contextvars are used and how lazy initialization works.

**Readability:** Clear and focused. Each callback follows the same pattern: read audit from contextvars, early-return if None, extract agent name, look up timing, log event, return None.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/orchestrator.py` (modified)

**Purpose:** Always attaches stateless logging callbacks to the agent tree.

**Walkthrough:**
- Import: `attach_logging_callbacks` from logging_callbacks.
- `build_orchestrator()`: No `audit` parameter. After building the root agent, always calls `attach_logging_callbacks(root)`. Callbacks are stateless no-ops when no AuditLogger is set.
- Docstring explains that callbacks are stateless and safe to share across concurrent requests.

**Issues Found:**
- None — minimal, targeted change.

### `backend/app/adapters/base.py` (modified)

**Purpose:** Added optional `audit` parameter to the abstract interface.

**Walkthrough:** Added `from __future__ import annotations` and TYPE_CHECKING import for AuditLogger. Both `submit()` and `validate_connection()` now accept `audit: AuditLogger | None = None`. Docstrings updated with audit parameter documentation.

**Issues Found:**
- None — clean interface change.

### `backend/app/adapters/jira_adapter.py` (modified)

**Purpose:** Full platform audit logging for Jira API calls.

**Walkthrough:**
- `submit()`: Logs `platform_request` before the API call. Uses `audit.timed()` to measure latency. Logs `platform_response` on success with latency. Logs `platform_submission` with ticket ID and URL. Logs `platform_error` on exception. All guarded by `if audit:` checks.
- `validate_connection()`: Same pattern — logs request, measures with `timed()`, logs response or error.
- Uses `from __future__ import annotations` + TYPE_CHECKING to avoid runtime import of AuditLogger.

**Readability:** The `if audit:` guard pattern keeps the code dual-mode (works with or without logging) without excessive nesting. The audit-enabled path uses `with audit.timed() as timing:` to measure API latency.

**Issues Found:**
- None — code meets standards.

### `backend/app/adapters/test_adapter.py` (modified)

**Purpose:** Accept audit parameter for interface compliance.

**Walkthrough:** Added `audit: AuditLogger | None = None` to both methods. No actual logging — the test adapter doesn't call external APIs. Import structure matches other adapters.

**Issues Found:**
- None — minimal change for interface compliance.

### `backend/app/adapters/servicenow_adapter.py` (modified)

**Purpose:** Accept audit parameter for interface compliance.

**Walkthrough:** Same pattern as test_adapter — added import and parameter. No logging implementation (adapter is not registered for MVP1).

**Issues Found:**
- None — minimal change for interface compliance.

### `backend/app/adapters/webhook_adapter.py` (modified)

**Purpose:** Accept audit parameter for interface compliance.

**Walkthrough:** Same pattern as test_adapter and servicenow_adapter.

**Issues Found:**
- None — minimal change for interface compliance.

### `backend/app/agents/tools/submit_tool.py` (modified)

**Purpose:** Thread audit logger through to the adapter via context variable.

**Walkthrough:** Imports `current_audit_logger`. In `submit_intake()`, reads `audit = current_audit_logger.get(None)` and passes it to `adapter.submit(payload, platform_config, audit=audit)`. Comment explains the context variable pattern.

**Issues Found:**
- None — targeted change with clear comment.

### `backend/app/agents/validation_agent.py` (modified)

**Purpose:** Added validation decision audit logging.

**Walkthrough:** Imports `current_audit_logger`. In `_store_answer_tool()`, after calling `store_answer()`, reads audit from context variable. If available, looks up the current question's criteria and calls `audit.validation_decision()` with question_id, response, pass/fail, attempt number, criteria, and guidance. Comment explains the context variable pattern.

**Issues Found:**
- None — targeted change with clear documentation.

### `backend/tests/test_logging_callbacks.py`

**Purpose:** 42 tests covering the full logging infrastructure including concurrency safety.

**Walkthrough:**
- `TestAuditLogger` (15 tests): Base data, all 4 agent audit methods, validation decision (including truncation), all 4 platform audit methods, timed() context manager.
- `TestGetAgentName` (2 tests): Normal extraction, graceful fallback.
- `TestBeforeModelCallback` (3 tests): Logs request, records start time, no-op without audit.
- `TestAfterModelCallback` (2 tests): Logs response with latency, handles missing start time.
- `TestBeforeToolCallback` (2 tests): Logs tool call, detects agent transfer.
- `TestAfterToolCallback` (1 test): Logs result with latency.
- `TestAttachLoggingCallbacks` (4 tests): Single agent, nested in Sequential, through Loop, shared function references.
- `TestConcurrencySafety` (3 tests): Timing data is request-scoped, callbacks are no-ops without audit, separate contexts log to separate audits.
- `TestJiraAdapterAuditLogging` (4 tests): Submit logs all events, error logging, works without audit, validate_connection logging.
- `TestValidationDecisionLogging` (3 tests): Pass decision, fail with guidance, works without audit.
- `TestCurrentAuditLogger` (3 tests): Default None, set/get, reset.

**Concurrency tests:** Use `contextvars.copy_context()` to simulate separate async request contexts. Each simulated request explicitly sets a fresh `_llm_start_times` dict to avoid pollution from previous test runs (mirrors production behavior where each asyncio task starts with unset timing vars).

**Issues Found:**
- None — comprehensive coverage with concurrency safety verification.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | Pass | Every function has a complete docstring |
| Comments explain "why" not "what" | Pass | Concurrency model, context variable rationale, ADK internal API note |
| No `console.log` or `print()` | Pass | No print statements |
| Type hints on all Python functions | Pass | All signatures annotated |
| No `any` types in TypeScript | N/A | Python-only |
| Error handling on async operations | Pass | JiraAdapter handles exceptions, _get_agent_name has try/except |
| Descriptive variable/function names | Pass | attach_logging_callbacks, _get_agent_name, current_audit_logger, etc. |
| No deep nesting (max 2-3 levels) | Pass | Max 2 levels |
| Tests cover happy path | Pass | 42 tests across all components including concurrency |
| No hardcoded strings for config values | Pass | Event names are constants in context |
| Concurrency-safe for shared state | Pass | All request-scoped data in contextvars |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The logging infrastructure cleanly bridges ADK's callback system with the project's structured JSON logging. The stateless callback approach (module-level functions reading from contextvars) ensures the agent tree can be safely shared across concurrent requests — a critical requirement since ADK expects a stable agent tree. The `attach_logging_callbacks()` walker non-invasively adds logging to the entire agent tree without changing any builder function signatures. All request-scoped state (audit logger, LLM timing, tool timing) lives in `contextvars.ContextVar` for automatic async isolation. Platform audit logging in JiraAdapter uses `if audit:` guards so the adapter works identically with or without logging. All 288 tests pass with no regressions, including 3 dedicated concurrency safety tests.
