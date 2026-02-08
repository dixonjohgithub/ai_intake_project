# Task Summary: ADK Logging Callbacks & Adapter Logging

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 7.0 — ADK logging callbacks & adapter logging
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`

## What Was Built

Implemented structured audit logging throughout the agent hierarchy and adapter chain. This includes: AuditLogger class with 12 structured logging methods and a request-scoped context variable, stateless module-level callback functions compatible with ADK's callback system (before/after model, before/after tool) with request-scoped timing via contextvars, a recursive attach_logging_callbacks utility that walks the agent tree once at startup, audit logging integration in JiraAdapter (platform request/response/submission/error), validation decision logging in the validation agent's store_answer tool, and optional audit parameter added to the SubmissionAdapter base class and all 4 adapter implementations. The entire callback system is concurrency-safe — the agent tree is built once and shared across all concurrent requests. All 288 tests pass.

## Key Decisions

- **Decision:** Created a standalone `AuditLogger` class (`audit_logger.py`) rather than adding methods to the existing `logging_config.py`.
  - **Why:** The existing module handles log stream setup (formatters, handlers, file rotation). The AuditLogger is a higher-level abstraction that provides structured convenience methods with trace_id correlation. Keeping them separate follows single-responsibility — one sets up the pipes, the other provides the API.
  - **Alternatives considered:** Adding methods to logging_config.py. Rejected because it would mix infrastructure (setup) with domain (audit events).

- **Decision:** Used Python's `contextvars` module for request-scoped audit logger access.
  - **Why:** Tool functions in ADK have constrained signatures (ADK injects `tool_context` automatically). Adding an `audit` parameter would require the LLM to provide it as a function call argument, which doesn't work. The context variable provides clean request-scoped access without signature changes.
  - **Alternatives considered:** Storing audit logger in session state (not serializable), adding to ToolContext (ADK-managed, can't extend).

- **Decision:** Used `attach_logging_callbacks()` to walk the agent tree post-construction rather than threading callbacks through every builder function.
  - **Why:** The agent tree has 15 agents built by 7+ builder functions. Threading a callbacks parameter through all of them would touch every function signature. Walking the tree after construction is a single operation that doesn't change any existing builder.
  - **Alternatives considered:** Adding `callbacks=None` parameter to every `build_*()` function. Rejected because it creates churn across 7+ files for a cross-cutting concern.

- **Decision:** Used stateless module-level callback functions with contextvars instead of a class-based approach.
  - **Why:** The initial implementation used an `AgentLoggingCallbacks` class that stored an AuditLogger instance and timing dicts on `self`. This was not concurrency-safe — the agent tree is built once at startup and shared across all requests, so a single class instance would be shared by all concurrent users. Module-level functions with `contextvars.ContextVar` for both the audit logger and timing data ensures each async request has its own isolated state.
  - **Alternatives considered:** (1) Class-based with per-instance timing dicts — rejected because a shared agent tree means a shared class instance. (2) Rebuilding the agent tree per-request — rejected because it's wasteful and ADK expects a stable tree. (3) Module-level functions reading from contextvars — chosen because it makes the callbacks truly stateless and concurrency-safe.

- **Decision:** Added optional `audit` parameter to the `SubmissionAdapter` base class rather than using only contextvars for adapters.
  - **Why:** Explicit is better than implicit for the adapter interface. The `audit` parameter makes it clear that adapters can log, and callers can see the capability in the function signature. The contextvars approach is used for internal tools where signatures are constrained by ADK.

- **Decision:** Used `Any` type annotations for ADK callback parameters instead of importing specific types.
  - **Why:** The ADK callback type definitions use complex TypeAliases and nested generics. Importing them would create tight coupling to ADK internals. Using `Any` with descriptive docstrings keeps the code simple and resilient to ADK version changes.

## Key Insights

- ADK's `CallbackContext._invocation_context.agent.name` provides the current agent name in callbacks. This is an internal API (underscore prefix) but is the only way to identify which agent triggered a callback. Wrapped in a try/except to degrade gracefully if ADK changes the internal structure.
- Module-level functions work as ADK callback values because `Callable[[CallbackContext, LlmRequest], ...]` accepts any callable with matching args. Unlike bound methods, module-level functions have stable identity — `root.before_model_callback is ask_agent.before_model_callback` is `True`.
- ADK LoopAgents and SequentialAgents don't have callback fields — only LlmAgents do. The `attach_logging_callbacks()` walker must check `isinstance(agent, LlmAgent)` before setting callbacks, while still recursing into all agent types via `sub_agents`.
- The `timed()` context manager on AuditLogger is used by JiraAdapter to measure actual API call latency, separate from the overall tool latency that the after_tool_callback measures.
- Python's `contextvars.ContextVar` provides automatic isolation for async tasks — each asyncio task gets its own copy of context variables. This makes `_llm_start_times` and `_tool_start_times` request-scoped without any explicit cleanup. The lazy initialization pattern (`_get_llm_times()` creates the dict on first access) means each new request context starts with an empty timing dict.
- When testing contextvars isolation with `copy_context()`, previous tests can pollute the parent context. The `copy_context()` call copies references to mutable objects, so child contexts may share the same dict. In production this doesn't happen because the event loop's parent context never has timing vars set. Tests that verify isolation must explicitly set fresh dicts in each simulated request context.

## Key Outcomes

- AuditLogger class with 12 structured methods: llm_request, llm_response, tool_call, tool_result, agent_transfer, validation_decision, platform_request, platform_response, platform_submission, platform_error, plus timed() and _base_data()
- `current_audit_logger` context variable for request-scoped access
- 4 stateless module-level callback functions (before/after model, before/after tool) that read from contextvars
- `_llm_start_times` and `_tool_start_times` context variables for request-scoped latency tracking
- Agent transfer detection in before_tool_callback (recognizes `transfer_to_agent` tool)
- `attach_logging_callbacks(agent)` recursive utility — called once at startup, no `audit` parameter needed
- `build_orchestrator()` always attaches stateless callbacks (no `audit` parameter)
- JiraAdapter with full platform audit logging (request, response, submission, error)
- SubmissionAdapter base class updated with optional `audit` parameter
- All 4 adapters (Jira, Test, ServiceNow, Webhook) updated to accept `audit`
- submit_tool.py reads audit from context variable and passes to adapter
- Validation decision logging in _store_answer_tool via context variable
- 42 new tests (15 AuditLogger + 2 agent name + 9 callbacks + 4 attach + 3 concurrency + 4 JiraAdapter + 3 validation + 3 context var)
- Full suite: 288 tests pass with no regressions

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `backend/app/audit_logger.py` | Created | AuditLogger class with 12 structured methods + context variable |
| `backend/app/agents/logging_callbacks.py` | Created | Stateless callback functions + contextvars timing + attach_logging_callbacks utility |
| `backend/app/agents/orchestrator.py` | Modified | build_orchestrator() always attaches stateless callbacks |
| `backend/app/adapters/base.py` | Modified | Added optional audit parameter to submit() and validate_connection() |
| `backend/app/adapters/jira_adapter.py` | Modified | Full platform audit logging in submit() and validate_connection() |
| `backend/app/adapters/test_adapter.py` | Modified | Added audit parameter to match base class interface |
| `backend/app/adapters/servicenow_adapter.py` | Modified | Added audit parameter to match base class interface |
| `backend/app/adapters/webhook_adapter.py` | Modified | Added audit parameter to match base class interface |
| `backend/app/agents/tools/submit_tool.py` | Modified | Reads current_audit_logger, passes to adapter |
| `backend/app/agents/validation_agent.py` | Modified | Validation decision logging in _store_answer_tool |
| `backend/tests/test_logging_callbacks.py` | Created | 42 tests for audit logger, callbacks, concurrency safety, attach utility, JiraAdapter, validation |

## Dependencies and Impact

- No new dependencies — uses only Python stdlib (logging, contextvars, time, contextlib).
- Depends on google-adk (LlmAgent, SequentialAgent, LoopAgent) — already installed.
- The agent tree is built once at startup with stateless callbacks always attached. Each incoming request sets `current_audit_logger` in its own async context before calling the ADK Runner.
- The context variable (`current_audit_logger`) must be set by the FastAPI endpoint middleware before processing each request. This is documented in comments.
- When no AuditLogger is set (default), callbacks are no-ops with minimal overhead (one contextvars lookup per callback).
- Existing adapter tests continue to work because the `audit` parameter defaults to `None`.

## Open Issues or TODOs

- The `_get_agent_name()` helper uses `context._invocation_context.agent.name` which is an internal ADK API. If ADK provides a public API for agent name access in callbacks, this should be updated.
- The `on_tool_error_callback` is defined by ADK but not wired in the callbacks. It could be added to log tool errors separately from after_tool_callback, but for MVP1 the after_tool_callback captures the normal flow.
- The FastAPI chat endpoint needs to: (1) create an AuditLogger per-request with a UUID trace_id, (2) set `current_audit_logger.set(audit)` before running the agent, (3) reset the context variable after the request completes.
