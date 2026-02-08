# Agentic Intake System — Logging & Auditing Requirements

## Overview

This document defines the logging and auditing strategy for the Agentic Intake System. Every LLM response, tool invocation, user message, validation decision, and platform interaction must be logged in a structured, traceable format that supports both real-time debugging and post-hoc auditing.

Logging is a cross-cutting concern that applies to both MVP1 and MVP2. It lives entirely in the **backend** — the frontend does not produce audit logs.

### Goals

1. **Audit trail**: An immutable, complete record of every LLM decision and agent interaction for compliance review. Auditors can reconstruct exactly what the system said, why, and what data it used.
2. **Debugging**: Engineers can trace a single conversation end-to-end across all agents, tools, and platform calls to diagnose failures, unexpected behavior, or quality issues.
3. **Observability**: Operations teams can monitor system health, latency, error rates, and LLM usage in real time.

### Non-Goals (MVP)

- Log aggregation platform (Splunk, ELK, Cloud Logging) — future production concern.
- Real-time alerting — future production concern.
- Frontend client-side logging — out of scope.
- Log-based analytics dashboards — future enhancement.

---

## What Gets Logged

### Log Categories

The system produces four distinct log streams. Each has a different purpose, retention policy, and audience.

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│  APPLICATION LOG (app.log)                                          │
│  Standard application events: startup, config loading, errors,      │
│  warnings. Used by engineers for general debugging.                 │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  AGENT AUDIT LOG (agent_audit.log)                                  │
│  Every LLM call and response, every agent transition, every tool    │
│  invocation. The complete record of all agent decisions. Used by    │
│  auditors and engineers for compliance and quality review.          │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  CONVERSATION LOG (conversation_audit.log)                          │
│  Every user message and assistant response in presentation order.   │
│  The human-readable record of what the user saw. Used by auditors   │
│  to review the user experience without reading agent internals.     │
│                                                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  PLATFORM LOG (platform_audit.log)                                  │
│  Every external API call to Jira, ServiceNow, or webhooks.          │
│  Request payloads, response codes, ticket IDs. Used by engineers    │
│  for integration debugging and by auditors for submission records.  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Log Event Taxonomy

Every log event belongs to one of these categories. The table defines what is captured, when, and in which log stream.

#### Agent Events (agent_audit.log)

| Event | When | What's Logged |
|-------|------|---------------|
| `agent.llm_request` | Before every LLM call | Agent name, model, full prompt (system + user messages), temperature, session_id |
| `agent.llm_response` | After every LLM response | Agent name, model, full response text, token usage (input/output/total), latency_ms, session_id |
| `agent.transfer` | When one agent hands off to another | Source agent, target agent, reason, session_id |
| `agent.tool_call` | When an agent invokes a FunctionTool | Agent name, tool name, input parameters, session_id |
| `agent.tool_result` | When a FunctionTool returns | Agent name, tool name, output result, latency_ms, success/failure, session_id |
| `agent.validation_decision` | When the Validation Agent evaluates an answer | Question ID, user response (first 500 chars), pass/fail, criteria evaluated, guidance generated, attempt number, session_id |
| `agent.assist_triggered` | When the Assist Agent generates help | Question ID, prior context used, suggestion generated, session_id |
| `agent.duplicate_search` | When duplicate detection runs (MVP2) | Layers executed, candidates found per layer, total candidates, top confidence score, session_id |
| `agent.duplicate_decision` | When user decides on duplicates (MVP2) | Decision (proceed/collaborate/more_info), selected ticket ID (if collaborate), session_id |
| `agent.ranker_evaluation` | When the Duplicate Ranker agent evaluates candidates (MVP2) | Candidates in, candidates out, filtered reasons, session_id |

#### Conversation Events (conversation_audit.log)

| Event | When | What's Logged |
|-------|------|---------------|
| `conversation.user_message` | User sends a message | Full message text, session_id, user_id, timestamp |
| `conversation.assistant_message` | Agent responds to user | Full response text, responding agent name, session_id, timestamp |
| `conversation.ui_control` | Backend sends UI control event | Control type (dropdown/multi-select), options, question_id, session_id |
| `conversation.step_change` | User progresses to next step | Step ID, step name, step index, session_id |
| `conversation.session_start` | New session created | Session ID, user ID, product/intake name, config ID, total questions |
| `conversation.session_complete` | Intake submitted or abandoned | Session ID, outcome (submitted/collaborated/abandoned), ticket_id (if submitted), duration_seconds |

#### Platform Events (platform_audit.log)

| Event | When | What's Logged |
|-------|------|---------------|
| `platform.api_request` | Before calling an external API | Platform type, HTTP method, URL (sanitized), request payload (sanitized), session_id |
| `platform.api_response` | After external API responds | Platform type, HTTP status code, response body (sanitized), latency_ms, session_id |
| `platform.submission` | Ticket created successfully | Platform type, ticket_id, ticket_url, session_id |
| `platform.submission_error` | Ticket creation failed | Platform type, error message, HTTP status, session_id |
| `platform.search` | Duplicate search query executed (MVP2) | Platform type, JQL/query string, result count, latency_ms, session_id |
| `platform.embedding_request` | Gemini embedding API called (MVP2) | Text count, model, latency_ms, session_id |

#### Application Events (app.log)

| Event | When | What's Logged |
|-------|------|---------------|
| `app.startup` | Backend starts | Config files loaded, adapter registry state, environment |
| `app.config_loaded` | Intake config parsed and validated | Config ID, product name, question count, validation result |
| `app.config_error` | Config validation failed | Config ID, error details |
| `app.request` | HTTP request received | Method, path, session_id (if applicable), user_id |
| `app.response` | HTTP response sent | Status code, latency_ms, session_id |
| `app.error` | Unhandled exception | Exception type, message, stack trace, session_id (if available) |

---

## Log Format

All logs use **structured JSON** — one JSON object per line (JSONL format). This makes logs machine-parseable for search, filtering, and aggregation while remaining human-readable.

### Common Fields (Every Log Entry)

Every log entry includes these fields regardless of category:

```json
{
  "timestamp": "2026-02-07T14:32:15.123Z",
  "level": "INFO",
  "logger": "agent_audit",
  "event": "agent.llm_response",
  "trace_id": "tr-a1b2c3d4",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  ...event-specific fields...
}
```

| Field | Type | Description |
|-------|------|-------------|
| `timestamp` | ISO 8601 | UTC timestamp with millisecond precision |
| `level` | string | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `logger` | string | Which log stream: `app`, `agent_audit`, `conversation_audit`, `platform_audit` |
| `event` | string | Event type from the taxonomy above |
| `trace_id` | string | Unique ID for correlating all events within a single user message → agent response cycle |
| `session_id` | string | Intake session ID — correlates all events across an entire intake conversation |
| `user_id` | string | User who initiated the session |
| `product` | string | Intake config ID (e.g., "genai_idea_intake") |

### Example Log Entries

#### LLM Request (agent_audit.log)

```json
{
  "timestamp": "2026-02-07T14:32:15.001Z",
  "level": "INFO",
  "logger": "agent_audit",
  "event": "agent.llm_request",
  "trace_id": "tr-a1b2c3d4",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  "agent_name": "validation_agent",
  "model": "gemini-2.0-flash",
  "prompt_messages": [
    {
      "role": "system",
      "content": "You are a validation agent. Evaluate the user's response against the following criteria..."
    },
    {
      "role": "user",
      "content": "The user answered: 'We want to use AI for stuff.' Criteria: min_length=50, must articulate a clear business problem..."
    }
  ],
  "temperature": 0.1,
  "max_tokens": 1024
}
```

#### LLM Response (agent_audit.log)

```json
{
  "timestamp": "2026-02-07T14:32:16.234Z",
  "level": "INFO",
  "logger": "agent_audit",
  "event": "agent.llm_response",
  "trace_id": "tr-a1b2c3d4",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  "agent_name": "validation_agent",
  "model": "gemini-2.0-flash",
  "response_text": "VALIDATION_RESULT: FAIL. The response is too short (28 characters, minimum 50) and does not articulate a specific business problem or affected user group. GUIDANCE: Please describe the specific business problem you're trying to solve. Who is affected? What is the measurable impact?",
  "token_usage": {
    "input_tokens": 342,
    "output_tokens": 67,
    "total_tokens": 409
  },
  "latency_ms": 1233,
  "finish_reason": "stop"
}
```

#### Validation Decision (agent_audit.log)

```json
{
  "timestamp": "2026-02-07T14:32:16.250Z",
  "level": "INFO",
  "logger": "agent_audit",
  "event": "agent.validation_decision",
  "trace_id": "tr-a1b2c3d4",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  "question_id": "q1",
  "question_text": "What business problem does this request solve?",
  "user_response": "We want to use AI for stuff.",
  "validation_result": "fail",
  "attempt_number": 1,
  "max_attempts": 3,
  "criteria_evaluated": {
    "min_length": {"required": 50, "actual": 28, "passed": false},
    "must_include_keywords": {"required": ["business value", "impact", "users"], "found": [], "passed": false},
    "guideline_assessment": "fail"
  },
  "guidance_generated": "Please describe the specific business problem you're trying to solve. Who is affected? What is the measurable impact?"
}
```

#### User Message (conversation_audit.log)

```json
{
  "timestamp": "2026-02-07T14:32:14.500Z",
  "level": "INFO",
  "logger": "conversation_audit",
  "event": "conversation.user_message",
  "trace_id": "tr-a1b2c3d4",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  "message_text": "We want to use AI for stuff.",
  "question_context": {
    "question_id": "q1",
    "question_text": "What business problem does this request solve?",
    "attempt_number": 1
  }
}
```

#### Assistant Response (conversation_audit.log)

```json
{
  "timestamp": "2026-02-07T14:32:16.300Z",
  "level": "INFO",
  "logger": "conversation_audit",
  "event": "conversation.assistant_message",
  "trace_id": "tr-a1b2c3d4",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  "message_text": "I need a bit more detail to make sure your intake is complete. Could you describe the specific business problem you're trying to solve? For example, who is affected and what measurable impact do you expect?",
  "responding_agent": "ask_agent",
  "is_retry": true,
  "retry_reason": "validation_failed"
}
```

#### Platform Submission (platform_audit.log)

```json
{
  "timestamp": "2026-02-07T14:45:02.100Z",
  "level": "INFO",
  "logger": "platform_audit",
  "event": "platform.submission",
  "trace_id": "tr-x9y8z7w6",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  "platform_type": "jira",
  "ticket_id": "GENAI-42",
  "ticket_url": "https://company.atlassian.net/browse/GENAI-42",
  "payload_fields": ["summary", "description", "priority", "labels", "custom_field_10020"],
  "latency_ms": 892
}
```

#### Session Complete (conversation_audit.log)

```json
{
  "timestamp": "2026-02-07T14:45:02.200Z",
  "level": "INFO",
  "logger": "conversation_audit",
  "event": "conversation.session_complete",
  "session_id": "sess-abc-123",
  "user_id": "user-456",
  "product": "genai_idea_intake",
  "outcome": "submitted",
  "ticket_id": "GENAI-42",
  "total_questions": 8,
  "questions_answered": 8,
  "questions_skipped": 0,
  "total_validation_attempts": 12,
  "total_assist_triggers": 1,
  "duplicate_candidates_found": 0,
  "duplicate_decision": null,
  "session_duration_seconds": 487,
  "total_llm_calls": 24,
  "total_tokens_used": 18420
}
```

---

## Tracing and Correlation

### Correlation IDs

Two IDs enable tracing at different granularities:

**`session_id`** — Correlates everything in a single intake conversation. From session creation to submission (or abandonment). Use this to reconstruct the entire user journey.

**`trace_id`** — Correlates everything within a single request/response cycle (one user message → all agent processing → one assistant response). A session has many traces. Use this to debug a specific turn in the conversation.

```
Session: sess-abc-123
│
├── Trace: tr-001 (session start, first question asked)
│   ├── agent.llm_request  → ask_agent
│   ├── agent.llm_response → ask_agent
│   └── conversation.assistant_message
│
├── Trace: tr-002 (user answers, validation fails)
│   ├── conversation.user_message
│   ├── agent.llm_request  → router_agent
│   ├── agent.llm_response → router_agent
│   ├── agent.transfer     → router → validation_agent
│   ├── agent.llm_request  → validation_agent
│   ├── agent.llm_response → validation_agent
│   ├── agent.validation_decision (fail)
│   ├── agent.tool_call    → state_updater
│   ├── agent.tool_result  → state_updater
│   ├── agent.llm_request  → ask_agent (retry)
│   ├── agent.llm_response → ask_agent
│   └── conversation.assistant_message
│
├── Trace: tr-003 (user answers again, validation passes)
│   ├── ...
│
└── Trace: tr-015 (submission)
    ├── agent.tool_call    → aggregate_fields
    ├── agent.tool_result  → aggregate_fields
    ├── platform.api_request  → Jira
    ├── platform.api_response → Jira
    ├── platform.submission
    └── conversation.session_complete
```

### Trace ID Generation

```python
import uuid

def generate_trace_id() -> str:
    return f"tr-{uuid.uuid4().hex[:12]}"
```

A new `trace_id` is generated for each incoming `POST /api/chat/{session_id}` request and propagated through all agents, tools, and platform calls within that request cycle.

---

## Implementation

### Logger Setup

```python
# app/logging_config.py
import logging
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

class JSONFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
        }

        # Merge extra fields from the log call
        if hasattr(record, "event_data"):
            log_entry.update(record.event_data)

        # Include exception info if present
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": self.formatException(record.exc_info),
            }

        return json.dumps(log_entry, default=str, ensure_ascii=False)


def setup_logging():
    """Configure all four log streams."""
    json_formatter = JSONFormatter()

    # --- Application log ---
    app_logger = logging.getLogger("app")
    app_logger.setLevel(logging.DEBUG)
    app_handler = logging.FileHandler(LOG_DIR / "app.log")
    app_handler.setFormatter(json_formatter)
    app_logger.addHandler(app_handler)

    # --- Agent audit log ---
    agent_logger = logging.getLogger("agent_audit")
    agent_logger.setLevel(logging.DEBUG)
    agent_handler = logging.FileHandler(LOG_DIR / "agent_audit.log")
    agent_handler.setFormatter(json_formatter)
    agent_logger.addHandler(agent_handler)

    # --- Conversation audit log ---
    conv_logger = logging.getLogger("conversation_audit")
    conv_logger.setLevel(logging.INFO)
    conv_handler = logging.FileHandler(LOG_DIR / "conversation_audit.log")
    conv_handler.setFormatter(json_formatter)
    conv_logger.addHandler(conv_handler)

    # --- Platform audit log ---
    platform_logger = logging.getLogger("platform_audit")
    platform_logger.setLevel(logging.INFO)
    platform_handler = logging.FileHandler(LOG_DIR / "platform_audit.log")
    platform_handler.setFormatter(json_formatter)
    platform_logger.addHandler(platform_handler)

    # Also log app events to stdout for development
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setFormatter(json_formatter)
    stdout_handler.setLevel(logging.INFO)
    app_logger.addHandler(stdout_handler)
```

### Audit Logger Utility

A helper that makes it easy to emit structured log events from anywhere in the backend:

```python
# app/services/audit_logger.py
import logging
import time
from contextlib import contextmanager
from typing import Any

class AuditLogger:
    """Structured logging for agent, conversation, and platform events."""

    def __init__(self, session_id: str, user_id: str, product: str, trace_id: str):
        self.session_id = session_id
        self.user_id = user_id
        self.product = product
        self.trace_id = trace_id

        self.agent_log = logging.getLogger("agent_audit")
        self.conv_log = logging.getLogger("conversation_audit")
        self.platform_log = logging.getLogger("platform_audit")

    def _base_fields(self) -> dict:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "product": self.product,
            "trace_id": self.trace_id,
        }

    def _emit(self, logger: logging.Logger, level: int, event: str, **fields):
        data = {"event": event, **self._base_fields(), **fields}
        logger.log(level, "", extra={"event_data": data})

    # --- Agent events ---

    def llm_request(self, agent_name: str, model: str, prompt_messages: list, **kwargs):
        self._emit(self.agent_log, logging.INFO, "agent.llm_request",
                   agent_name=agent_name, model=model,
                   prompt_messages=prompt_messages, **kwargs)

    def llm_response(self, agent_name: str, model: str, response_text: str,
                     token_usage: dict, latency_ms: int, **kwargs):
        self._emit(self.agent_log, logging.INFO, "agent.llm_response",
                   agent_name=agent_name, model=model,
                   response_text=response_text, token_usage=token_usage,
                   latency_ms=latency_ms, **kwargs)

    def agent_transfer(self, source: str, target: str, reason: str = ""):
        self._emit(self.agent_log, logging.INFO, "agent.transfer",
                   source_agent=source, target_agent=target, reason=reason)

    def tool_call(self, agent_name: str, tool_name: str, input_params: dict):
        self._emit(self.agent_log, logging.INFO, "agent.tool_call",
                   agent_name=agent_name, tool_name=tool_name,
                   input_params=input_params)

    def tool_result(self, agent_name: str, tool_name: str, result: Any,
                    latency_ms: int, success: bool = True):
        self._emit(self.agent_log, logging.INFO, "agent.tool_result",
                   agent_name=agent_name, tool_name=tool_name,
                   result=result, latency_ms=latency_ms, success=success)

    def validation_decision(self, question_id: str, user_response: str,
                            result: str, attempt: int, criteria: dict,
                            guidance: str = ""):
        self._emit(self.agent_log, logging.INFO, "agent.validation_decision",
                   question_id=question_id,
                   user_response=user_response[:500],
                   validation_result=result, attempt_number=attempt,
                   criteria_evaluated=criteria, guidance_generated=guidance)

    def duplicate_search(self, layers_executed: list, candidates_per_layer: dict,
                         total_candidates: int, top_confidence: float):
        self._emit(self.agent_log, logging.INFO, "agent.duplicate_search",
                   layers_executed=layers_executed,
                   candidates_per_layer=candidates_per_layer,
                   total_candidates=total_candidates,
                   top_confidence=top_confidence)

    # --- Conversation events ---

    def user_message(self, message_text: str, question_context: dict = None):
        self._emit(self.conv_log, logging.INFO, "conversation.user_message",
                   message_text=message_text, question_context=question_context)

    def assistant_message(self, message_text: str, responding_agent: str,
                          is_retry: bool = False, **kwargs):
        self._emit(self.conv_log, logging.INFO, "conversation.assistant_message",
                   message_text=message_text, responding_agent=responding_agent,
                   is_retry=is_retry, **kwargs)

    def session_start(self, total_questions: int):
        self._emit(self.conv_log, logging.INFO, "conversation.session_start",
                   total_questions=total_questions)

    def session_complete(self, outcome: str, **kwargs):
        self._emit(self.conv_log, logging.INFO, "conversation.session_complete",
                   outcome=outcome, **kwargs)

    # --- Platform events ---

    def platform_request(self, platform_type: str, method: str, url: str,
                         payload: dict = None):
        self._emit(self.platform_log, logging.INFO, "platform.api_request",
                   platform_type=platform_type, method=method,
                   url=self._sanitize_url(url),
                   payload=self._sanitize_payload(payload))

    def platform_response(self, platform_type: str, status_code: int,
                          response_body: Any, latency_ms: int):
        self._emit(self.platform_log, logging.INFO, "platform.api_response",
                   platform_type=platform_type, status_code=status_code,
                   response_body=response_body, latency_ms=latency_ms)

    def platform_submission(self, platform_type: str, ticket_id: str, ticket_url: str):
        self._emit(self.platform_log, logging.INFO, "platform.submission",
                   platform_type=platform_type, ticket_id=ticket_id,
                   ticket_url=ticket_url)

    def platform_error(self, platform_type: str, error: str, status_code: int = None):
        self._emit(self.platform_log, logging.ERROR, "platform.submission_error",
                   platform_type=platform_type, error=error,
                   status_code=status_code)

    # --- Timing helper ---

    @contextmanager
    def timed(self, label: str):
        """Context manager that tracks elapsed time in milliseconds."""
        start = time.perf_counter()
        result = {"latency_ms": 0}
        try:
            yield result
        finally:
            result["latency_ms"] = int((time.perf_counter() - start) * 1000)

    # --- Sanitization ---

    def _sanitize_url(self, url: str) -> str:
        """Remove credentials from URLs."""
        return url.split("@")[-1] if "@" in url else url

    def _sanitize_payload(self, payload: dict) -> dict:
        """Remove or mask sensitive fields from payloads before logging."""
        if not payload:
            return {}
        sanitized = dict(payload)
        sensitive_keys = {"password", "token", "api_key", "secret", "authorization"}
        for key in list(sanitized.keys()):
            if key.lower() in sensitive_keys:
                sanitized[key] = "***REDACTED***"
        return sanitized
```

### Integration with Chat Endpoint

```python
# app/routes/chat.py (logging integration)
from app.services.audit_logger import AuditLogger

@router.post("/chat/{session_id}")
async def chat(session_id: str, request: Request):
    body = await request.json()
    user_message = body["message"]
    user_id = body.get("user_id", "default")
    trace_id = generate_trace_id()

    session = await session_service.get_session(...)
    product = session.state.get("product", "unknown")

    audit = AuditLogger(
        session_id=session_id,
        user_id=user_id,
        product=product,
        trace_id=trace_id,
    )

    # Log incoming user message
    audit.user_message(
        message_text=user_message,
        question_context={
            "question_id": get_current_question_id(session.state),
            "attempt_number": session.state.get("current_question_attempts", 0),
        }
    )

    async def event_stream():
        async for event in runner.run_async(...):
            if event.is_final_response():
                text = event.content.parts[0].text

                # Log assistant response
                audit.assistant_message(
                    message_text=text,
                    responding_agent=event.author or "unknown",
                )

                yield f"data: {json.dumps({'type': 'message', 'content': text})}\n\n"

            elif event.get_function_calls():
                for fc in event.get_function_calls():
                    audit.tool_call(
                        agent_name=event.author or "unknown",
                        tool_name=fc.name,
                        input_params=fc.args or {},
                    )
                    yield f"data: {json.dumps({'type': 'tool_call', 'name': fc.name})}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

### Integration with Adapters

```python
# app/adapters/jira_adapter.py (logging integration)

class JiraAdapter(SubmissionAdapter):

    async def submit(self, payload: dict, platform_config: dict,
                     audit: AuditLogger = None) -> SubmissionResult:
        jira = self._get_client(platform_config)
        url = f"{platform_config['base_url']}/rest/api/2/issue"

        if audit:
            audit.platform_request("jira", "POST", url, payload)

        with (audit.timed("jira_submit") if audit else nullcontext()) as timing:
            try:
                issue = jira.issue_create(fields={
                    "project": {"key": platform_config["project_key"]},
                    "issuetype": {"name": platform_config["issue_type"]},
                    **payload,
                })
            except Exception as e:
                if audit:
                    audit.platform_error("jira", str(e))
                raise

        if audit:
            audit.platform_response("jira", 201, {"key": issue["key"]},
                                    timing["latency_ms"])
            audit.platform_submission("jira", issue["key"],
                                      f"{platform_config['base_url']}/browse/{issue['key']}")

        return SubmissionResult(
            success=True,
            ticket_id=issue["key"],
            ticket_url=f"{platform_config['base_url']}/browse/{issue['key']}",
        )
```

### Google ADK Callback Integration

Google ADK supports callbacks/hooks on agent events. Use these to capture LLM calls without modifying each agent individually:

```python
# app/agents/logging_callbacks.py
from google.adk.agents import CallbackContext
import time

class AgentLoggingCallbacks:
    """ADK callbacks that automatically log all LLM calls and agent transfers."""

    def __init__(self, audit: AuditLogger):
        self.audit = audit
        self._llm_start_time = None

    async def on_llm_start(self, context: CallbackContext, messages: list, **kwargs):
        """Called before every LLM invocation."""
        self._llm_start_time = time.perf_counter()
        self.audit.llm_request(
            agent_name=context.agent_name,
            model=kwargs.get("model", "unknown"),
            prompt_messages=[{"role": m.role, "content": str(m.parts)} for m in messages],
        )

    async def on_llm_end(self, context: CallbackContext, response, **kwargs):
        """Called after every LLM response."""
        latency_ms = int((time.perf_counter() - self._llm_start_time) * 1000)
        response_text = str(response.content.parts[0].text) if response.content else ""
        self.audit.llm_response(
            agent_name=context.agent_name,
            model=kwargs.get("model", "unknown"),
            response_text=response_text,
            token_usage=getattr(response, "usage_metadata", {}),
            latency_ms=latency_ms,
        )

    async def on_tool_start(self, context: CallbackContext, tool_name: str, args: dict):
        """Called before every tool invocation."""
        self.audit.tool_call(
            agent_name=context.agent_name,
            tool_name=tool_name,
            input_params=args,
        )

    async def on_tool_end(self, context: CallbackContext, tool_name: str,
                          result: Any, latency_ms: int):
        """Called after every tool returns."""
        self.audit.tool_result(
            agent_name=context.agent_name,
            tool_name=tool_name,
            result=result,
            latency_ms=latency_ms,
        )

    async def on_agent_transfer(self, context: CallbackContext,
                                 source: str, target: str, reason: str = ""):
        """Called when one agent transfers to another."""
        self.audit.agent_transfer(source, target, reason)
```

---

## Log File Structure

### MVP — Local Files

```
backend/
├── logs/
│   ├── app.log                    # Application events
│   ├── agent_audit.log            # All LLM calls and agent decisions
│   ├── conversation_audit.log     # User messages and assistant responses
│   └── platform_audit.log         # External API calls
```

All files are JSONL format (one JSON object per line). They can be searched with standard command-line tools:

```bash
# Find all validation failures for a session
cat logs/agent_audit.log | jq 'select(.event == "agent.validation_decision" and .session_id == "sess-abc-123" and .validation_result == "fail")'

# Find all LLM calls for a specific trace
cat logs/agent_audit.log | jq 'select(.trace_id == "tr-a1b2c3d4" and (.event == "agent.llm_request" or .event == "agent.llm_response"))'

# Reconstruct the user-facing conversation
cat logs/conversation_audit.log | jq 'select(.session_id == "sess-abc-123") | {timestamp, event, message_text}' | sort

# Find slow platform calls
cat logs/platform_audit.log | jq 'select(.event == "platform.api_response" and .latency_ms > 5000)'

# Session summary
cat logs/conversation_audit.log | jq 'select(.event == "conversation.session_complete")'
```

### Production — Centralized Logging

In production, logs are shipped to a centralized logging system. The structured JSON format makes this straightforward.

| Phase | Storage | Search |
|-------|---------|--------|
| MVP | Local JSONL files | `jq`, `grep` |
| Pilot | Cloud Logging (GCP) or CloudWatch (AWS) | Native log explorer |
| Production | ELK Stack (Elasticsearch + Kibana) or Splunk | Full-text search, dashboards, alerts |

The same JSON format works with all backends. Only the transport changes (file → stdout → log agent → centralized store).

---

## Log Rotation and Retention

### MVP — Local

```python
# Use RotatingFileHandler instead of FileHandler for MVP
from logging.handlers import RotatingFileHandler

handler = RotatingFileHandler(
    LOG_DIR / "agent_audit.log",
    maxBytes=50 * 1024 * 1024,  # 50 MB per file
    backupCount=10,              # Keep 10 rotated files
)
```

### Production Retention Policy

| Log Stream | Retention | Reason |
|------------|-----------|--------|
| `app.log` | 30 days | Operational debugging |
| `agent_audit.log` | 1 year | Audit compliance — full LLM decision record |
| `conversation_audit.log` | 1 year | Audit compliance — user interaction record |
| `platform_audit.log` | 1 year | Audit compliance — submission records |

Audit logs (agent, conversation, platform) have a longer retention because they serve as the compliance record of what the AI system decided and communicated.

---

## Privacy and Sensitive Data

### What Gets Logged

User responses are logged in full in the conversation audit log because the audit trail requires knowing exactly what the user said and what the system responded. This is the same data that gets submitted to the ticketing platform.

### Sanitization Rules

| Data Type | Treatment |
|-----------|-----------|
| User message text | Logged in full (required for audit) |
| LLM prompt and response | Logged in full (required for audit) |
| API tokens, passwords | Redacted (`***REDACTED***`) |
| Platform URLs | Credentials stripped |
| User ID | Logged as-is (required for audit trail attribution) |
| Email addresses in duplicate contacts (MVP2) | Logged as-is (already in the ticketing platform) |

### Access Control (Production)

- Audit logs should be stored in a location with restricted access (separate from application logs).
- Only authorized personnel (audit team, security, senior engineers) should have access to audit log files.
- Log access itself should be logged (handled by the centralized logging platform).
- Audit logs should be immutable — append-only, no deletion or modification.

---

## Debugging Workflows

### "Why did the agent reject this answer?"

```bash
# 1. Find the session
cat logs/conversation_audit.log | jq 'select(.session_id == "sess-abc-123" and .event == "conversation.user_message")'

# 2. Find the validation decision
cat logs/agent_audit.log | jq 'select(.session_id == "sess-abc-123" and .event == "agent.validation_decision")'

# 3. See the full LLM reasoning
cat logs/agent_audit.log | jq 'select(.trace_id == "<trace_id from step 2>" and .event == "agent.llm_response" and .agent_name == "validation_agent")'
```

### "Why wasn't a duplicate detected?"

```bash
# 1. Check if duplicate detection ran
cat logs/agent_audit.log | jq 'select(.session_id == "sess-abc-123" and .event == "agent.duplicate_search")'

# 2. Check platform search results
cat logs/platform_audit.log | jq 'select(.session_id == "sess-abc-123" and .event == "platform.search")'

# 3. Check semantic search
cat logs/platform_audit.log | jq 'select(.session_id == "sess-abc-123" and .event == "platform.embedding_request")'

# 4. Check ranker decisions
cat logs/agent_audit.log | jq 'select(.session_id == "sess-abc-123" and .event == "agent.ranker_evaluation")'
```

### "What exactly did the user see?"

```bash
# Reconstruct the full conversation in order
cat logs/conversation_audit.log | jq 'select(.session_id == "sess-abc-123")' | jq -s 'sort_by(.timestamp)[] | "\(.timestamp) [\(.event)] \(.message_text // .outcome // "")"'
```

### "How long did submission take?"

```bash
# Platform call timing
cat logs/platform_audit.log | jq 'select(.session_id == "sess-abc-123" and .event == "platform.api_response") | {platform_type, latency_ms, status_code}'
```

---

## Updated Backend Project Structure

```
backend/
├── app/
│   ├── main.py                         # Calls setup_logging() on startup
│   ├── services/
│   │   ├── audit_logger.py             # AuditLogger class
│   │   └── config_service.py           # Config loading (file or Mongo)
│   ├── logging_config.py               # Logger setup, JSON formatter
│   ├── agents/
│   │   ├── logging_callbacks.py        # ADK callbacks for automatic LLM logging
│   │   └── ...                         # All other agents unchanged
│   ├── routes/
│   │   └── chat.py                     # Creates AuditLogger per request, passes to agents
│   └── adapters/
│       └── jira_adapter.py             # Accepts AuditLogger, logs platform calls
├── logs/                               # Log output directory (gitignored)
│   ├── app.log
│   ├── agent_audit.log
│   ├── conversation_audit.log
│   └── platform_audit.log
└── .gitignore                          # Includes logs/
```

---

## Startup Logging

When the backend starts, it logs a summary of the loaded configuration:

```json
{
  "timestamp": "2026-02-07T14:00:00.000Z",
  "level": "INFO",
  "logger": "app",
  "event": "app.startup",
  "config_source": "filesystem",
  "configs_loaded": 4,
  "configs_enabled": 1,
  "adapters_registered": ["jira"],
  "environment": "development",
  "adk_version": "0.3.0",
  "log_dir": "logs/"
}
```

Each loaded config is also logged:

```json
{
  "timestamp": "2026-02-07T14:00:00.010Z",
  "level": "INFO",
  "logger": "app",
  "event": "app.config_loaded",
  "config_id": "genai_idea_intake",
  "product": "Submit a Gen AI Idea",
  "enabled": true,
  "question_count": 8,
  "platform_type": "jira",
  "duplicate_detection_enabled": true,
  "validation_result": "valid"
}
```
