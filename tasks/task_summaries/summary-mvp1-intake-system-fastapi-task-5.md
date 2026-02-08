# Task Summary: Structured Logging Infrastructure

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** FastAPI Backend
- **Task:** 5.0 — Structured logging infrastructure
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-fastapi.md`

## What Was Built

Implemented the `AuditLogger` class — a structured audit logging utility that emits JSON log events across four named loggers (app, agent_audit, conversation_audit, platform_audit). The class provides 14 event methods covering agent events (LLM requests/responses, tool calls, validation decisions, agent transfers), conversation events (user/assistant messages, session lifecycle), and platform events (HTTP requests/responses, submissions, errors). Includes URL credential stripping, payload field redaction, and a `timed()` context manager for latency measurement. The `JSONFormatter` and `setup_logging()` were already implemented from an earlier task and were verified to work correctly. Wrote 43 tests covering all components.

## Key Decisions

- **Decision:** Made `_sanitize_url()` and `_sanitize_payload()` static methods rather than standalone functions.
  - **Why:** They're logically part of the AuditLogger's responsibility (preventing secrets in logs), but don't need instance state. Static methods keep them on the class for discoverability while making them easy to test in isolation.

- **Decision:** Only sanitize top-level payload keys, not nested dicts.
  - **Why:** Keeps the implementation simple and predictable. The API payloads we send to ticketing platforms have secrets at the top level (api_key, authorization headers). Deep recursive sanitization adds complexity without a clear current need.

- **Decision:** Used `logging.log(level, "", extra={"event_data": {...}})` as the emission pattern — empty message string with all data in `event_data`.
  - **Why:** Matches the existing pattern used throughout the codebase (chat.py, sessions.py, config.py). The JSONFormatter merges `event_data` into the JSON output, so the message field is unused. Consistency across the codebase is more important than using the message parameter.

- **Decision:** Used `caplog` (pytest's built-in log capture) for testing event methods rather than mocking loggers.
  - **Why:** Tests verify the actual logging behavior end-to-end rather than just checking that a mock was called. `caplog.at_level()` scoped to the specific named logger ensures events go to the right stream.

## Key Insights

- The `timed()` context manager uses `time.perf_counter()` rather than `time.time()` because `perf_counter` is monotonic and has higher resolution — it won't be affected by system clock adjustments during measurement.
- The `_SENSITIVE_KEY_PATTERN` regex uses `re.IGNORECASE` to catch all casing variants (Password, API_TOKEN, authorization, etc.) without needing an exhaustive list.
- The `_emit()` method uses `**` unpacking to merge base fields, the event name, and method-specific fields into a single `event_data` dict, keeping each event method's body clean and focused on its specific parameters.

## Key Outcomes

- `AuditLogger` class with 14 event methods across 3 categories (agent, conversation, platform)
- `_sanitize_url()` strips embedded credentials from URLs
- `_sanitize_payload()` redacts 5 sensitive key patterns (password, token, api_key, secret, authorization)
- `timed()` context manager for latency measurement with `time.perf_counter()`
- `JSONFormatter` produces valid single-line JSON with UTC ISO 8601 timestamps
- `setup_logging()` configures 4 rotating file handlers + stdout for the app logger
- 43 new tests (12 for logging_config, 31 for audit_logger), 190 total backend tests passing

## Files Created or Modified

| File | Action | Description |
| ---- | ------ | ----------- |
| `backend/app/services/audit_logger.py` | Created | AuditLogger class with 14 event methods, sanitization, timed() |
| `backend/tests/test_logging.py` | Created | 12 tests for JSONFormatter and setup_logging() |
| `backend/tests/test_audit_logger.py` | Created | 31 tests for AuditLogger (sanitization, timed, all event methods) |

## Dependencies and Impact

- **Dependencies used:** Python standard library only (logging, re, time, contextlib). No new third-party packages.
- **Impact on other tracks:** The AuditLogger will be used by the chat endpoint (Task 6.0) and the ADK agent tools when integrated. The four log files provide separate audit trails for debugging agent behavior, reviewing conversations, and monitoring platform calls.
- **Follow-up:** Task 6.0 will integrate the AuditLogger into the chat endpoint and add HTTP request/response middleware.

## Open Issues or TODOs

- None — all sub-tasks complete.
