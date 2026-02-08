# Code Review: Structured Logging Infrastructure

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** FastAPI Backend
- **Task:** 5.0 — Structured logging infrastructure
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-fastapi.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-5.md`

## Code Structure Overview

```text
logging_config.py
  JSONFormatter(logging.Formatter)
    format(record) → single-line JSON string
  setup_logging()
    → creates logs/ dir, 4 RotatingFileHandlers, 1 stdout StreamHandler

audit_logger.py
  AuditLogger(session_id, user_id, product, trace_id)
    _base_fields() → common context dict
    _emit(logger, level, event, **fields) → structured log call

    Agent events → agent_audit logger:
      llm_request(), llm_response(), agent_transfer(),
      tool_call(), tool_result(), validation_decision()

    Conversation events → conversation_audit logger:
      user_message(), assistant_message(),
      session_start(), session_complete()

    Platform events → platform_audit logger:
      platform_request(), platform_response(),
      platform_submission(), platform_error()

    Helpers:
      _sanitize_url(url) → strips credentials
      _sanitize_payload(payload) → redacts sensitive keys
      timed(label) → context manager → {"latency_ms": float}
```

## File-by-File Review

### `backend/app/logging_config.py`

**Purpose:** JSON log formatter and log stream setup with rotating file handlers.

**Approach:** `JSONFormatter` extends `logging.Formatter` to produce single-line JSON with UTC ISO 8601 timestamps, log level, logger name, and merged `event_data` from the record's extra dict. `setup_logging()` creates four named loggers with `RotatingFileHandler` (50 MB, 10 backups) and adds a `StreamHandler` to stdout on the `app` logger for development visibility.

**Walkthrough:** The formatter uses `datetime.now(timezone.utc)` with `isoformat(timespec="milliseconds")` for consistent timestamps. Event data is merged via `hasattr` check and `dict.update()`. Exception info uses the parent class's `formatException()` for the traceback string. `setup_logging()` uses an idempotency guard (`if not stream_logger.handlers`) to prevent duplicate handlers on repeated calls. The stdout handler check is more specific — it verifies the stream target is `sys.stdout` to avoid false matches.

**Documentation:** Module docstring explains the four log streams and usage. Class docstring on `JSONFormatter`. Google-style docstrings on both `format()` and `setup_logging()` with Args and Returns.

**Readability:** Clean and straightforward. The log stream definitions are a concise tuple list. Constants (`MAX_BYTES`, `BACKUP_COUNT`) are at module level with explanatory comments.

**Issues Found:**

- None — code meets standards.

### `backend/app/services/audit_logger.py`

**Purpose:** Structured audit logging utility with 14 event methods, sanitization, and timing.

**Approach:** `AuditLogger` is instantiated per-request with session context (session_id, user_id, product, trace_id). All events share `_base_fields()` for correlation. The `_emit()` method merges base fields, event name, and method-specific fields into a single `event_data` dict and logs via the standard `extra` pattern. Agent events go to `agent_audit`, conversation events to `conversation_audit`, and platform events to `platform_audit`. Platform requests are automatically sanitized (URL credentials stripped, sensitive payload keys redacted).

**Walkthrough:**

1. Constructor stores references to the four named loggers to avoid repeated `getLogger()` calls.
2. `_emit()` uses `**` dict unpacking to merge `_base_fields()`, the event name, and caller-provided fields — a clean one-liner that keeps every event method's body focused on its own parameters.
3. Agent events (6 methods) cover the full LLM request/response cycle, tool invocation lifecycle, agent transfers, and validation decisions. Log levels are appropriate: DEBUG for high-volume events (LLM calls, tool calls), INFO for significant decisions (transfers, validation).
4. Conversation events (4 methods) track the session lifecycle and message flow.
5. Platform events (4 methods) sanitize before logging. `platform_request()` calls both `_sanitize_url()` and `_sanitize_payload()`. `platform_error()` logs at ERROR level.
6. `_sanitize_url()` handles both scheme URLs (`https://user:pass@host`) and bare URLs (`user:pass@host`). The scheme is preserved by splitting on `://` first.
7. `_sanitize_payload()` uses a compiled regex (`_SENSITIVE_KEY_PATTERN`) with `re.IGNORECASE` for case-insensitive matching. Returns a new dict to avoid mutating the original.
8. `timed()` is a `@staticmethod` `@contextmanager` that uses `time.perf_counter()` for monotonic, high-resolution timing. The `finally` block ensures latency is recorded even on exception.

**Documentation:** Module docstring with usage example. Class docstring with Args. Every method has a Google-style docstring with Args and Returns/Yields. The `timed()` docstring includes a practical usage example.

**Readability:** Well-organized with section separators. Each method is focused and follows the same pattern (`_emit` with target logger, level, event name, and fields). The sanitization helpers are static methods — they don't need instance state but are logically part of the class's responsibility.

**Issues Found:**

- Section comments referenced sub-task numbers (e.g., `(sub-task 5.5)`) — removed during review as these are task tracking artifacts, not meaningful code comments.

### `backend/tests/test_logging.py`

**Purpose:** 12 tests covering `JSONFormatter` output format and `setup_logging()` configuration.

**Approach:** The `TestJSONFormatter` class uses a `_make_record()` helper to construct `LogRecord` instances with configurable parameters. Tests verify JSON validity, single-line output, common field presence, UTC timestamp format, event data merging, and exception info inclusion. The `TestSetupLogging` class verifies directory creation, handler attachment, and stdout handler presence.

**Documentation:** Module docstring, class docstrings, method docstrings on the helper and all test functions.

**Readability:** Tests are organized into two classes matching the two components. Each test is focused on one behavior.

**Issues Found:**

- None — code meets standards.

### `backend/tests/test_audit_logger.py`

**Purpose:** 31 tests covering all `AuditLogger` functionality.

**Approach:** Uses pytest's `caplog` fixture scoped to specific named loggers to verify events go to the correct stream. Tests are organized into 7 classes: base fields, URL sanitization (4 tests), payload redaction (7 tests including case-insensitivity and immutability), timed context manager (4 tests), agent events (6 tests), conversation events (4 tests), and platform events (5 tests including sanitization verification).

**Walkthrough:** The `_make_audit_logger()` helper creates consistent test instances. `caplog.at_level()` is scoped to the specific logger name (e.g., `logger="agent_audit"`) to avoid capturing events from other loggers. Each event method test verifies the event name, key fields, and base field presence.

**Documentation:** Module docstring, class docstrings, function docstrings throughout.

**Readability:** Clean organization mirrors the source code's structure. The payload sanitization tests cover all 5 sensitive patterns individually, plus case-insensitivity and original-dict immutability.

**Issues Found:**

- None — code meets standards.

## Best Practices Checklist

| Check | Status | Notes |
| ----- | ------ | ----- |
| All functions have docstrings/JSDoc | Pass | All classes, methods, helpers, and test functions documented |
| Comments explain "why" not "what" | Pass | Logger caching rationale, perf_counter choice, top-level-only sanitization reasoning |
| No `console.log` or `print()` | Pass | Uses logging module exclusively |
| Type hints on all Python functions | Pass | All signatures and return types annotated, including Generator type for timed() |
| No `any` types in TypeScript | N/A | No TypeScript in this task |
| Error handling on async operations | Pass | timed() uses finally block for exception safety |
| Descriptive variable/function names | Pass | `_sanitize_url`, `_sanitize_payload`, `_base_fields`, `_SENSITIVE_KEY_PATTERN` |
| No deep nesting (max 2-3 levels) | Pass | Max 2 levels in _sanitize_url() |
| Tests cover happy path | Pass | 43 tests covering all components, edge cases, and error paths |
| No hardcoded strings for config values | Pass | `_REDACTED` constant, `_SENSITIVE_KEY_PATTERN` compiled regex, `MAX_BYTES`/`BACKUP_COUNT` constants |

## Changes Made During Review

| File | Change | Reason |
| ---- | ------ | ------ |
| `backend/app/services/audit_logger.py` | Removed sub-task number references from section comments | Task tracking artifacts don't belong in code comments |

## Final Assessment

The logging infrastructure provides a clean, structured audit trail across four log streams with automatic sanitization of sensitive data. The `AuditLogger` class follows a consistent pattern — every event method delegates to `_emit()` with the appropriate logger, level, and fields. The `timed()` context manager integrates naturally with platform event methods for latency tracking. URL sanitization preserves the scheme while stripping credentials, and payload redaction uses a compiled regex for efficient case-insensitive matching. Test coverage is thorough with 43 tests covering JSON formatting, log setup, sanitization, timing, and all 14 event methods. All 190 backend tests pass. Ready to proceed to Task 6.0.
