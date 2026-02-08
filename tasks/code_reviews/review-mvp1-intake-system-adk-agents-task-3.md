# Code Review: Agent Tools

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 3.0 — Agent tools
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-3.md`

## Code Structure Overview

The agent tools form the state management layer between agents and session state. Each tool reads from and writes to the session state dict, returning a status dict for the agent.

```
Agent calls tool
  → state_tools.store_answer()      → mutates state["answers"], returns confirmation
  → state_tools.advance_question()  → mutates state["current_question_index"], returns new index
  → state_tools.increment_attempts() → mutates state["current_question_attempts"]
  → state_tools.set_guidance()      → mutates state["current_guidance"]
  → skip_tool.skip_question()       → stores skip answer, advances question, returns status
  → aggregation_tool.aggregate_fields() → reads state, returns platform payload dict
  → submit_tool.submit_intake()     → aggregate_fields → get_adapter → adapter.submit → update state
```

## File-by-File Review

### `backend/app/agents/tools/state_tools.py`

**Purpose:** Four functions for managing session state during the question-answer cycle.

**Approach:** Each function follows the same pattern: mutate state in place, return a status dict. This matches the ADK FunctionTool contract where state is passed by reference and the return value becomes the tool result.

**Walkthrough:**
- `store_answer()` creates the answers dict if missing, then stores a structured record with response, validated flag, skipped=False, and current attempts count. The attempts count comes from `state.get("current_question_attempts", 0)` — safe default if the key is somehow missing.
- `advance_question()` increments the index and resets all per-question tracking fields (validated, attempts, guidance). This ensures each new question starts clean.
- `increment_attempts()` is a simple counter increment. Returns both current count and max (hardcoded to 3) so the agent knows the context.
- `set_guidance()` stores the guidance string for the ask agent to display on retry.

**Documentation:** All four functions have complete Google-style docstrings with description, Args, and Returns. The module docstring explains the overall pattern and lists the session state schema.

**Readability:** Clear, straightforward code. Descriptive function names. No nesting beyond one level. The `.get()` calls with defaults handle edge cases gracefully.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/tools/skip_tool.py`

**Purpose:** Allows users to skip optional questions during the conversation.

**Approach:** Single function that checks if the current question is optional, stores the skip_default value, and advances to the next question. Required questions are rejected with a clear error message.

**Walkthrough:**
- Reads current question index from state, bounds-checks against the questions list.
- Checks `question["required"]` — if True, returns an error dict without modifying state.
- Creates the answers dict if missing (same guard as store_answer).
- Stores the answer with `response=question.get("skip_default")` — this can be a string (included in submission) or None (omitted from submission).
- Advances the question index and resets tracking fields inline rather than calling `advance_question()`. This is documented in the module docstring.

**Documentation:** Complete docstring with Args and Returns covering both success and error cases. Module docstring explains skip_default behavior (None means omit from submission).

**Readability:** Clean guard-clause pattern — error cases return early, happy path flows naturally. The inline comments explain the skip_default semantics and why tracking fields are reset here.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/tools/aggregation_tool.py`

**Purpose:** Maps validated answers to platform submission fields, with aggregation support for multi-question fields.

**Approach:** Two-pass algorithm. First pass collects all answers into their platform fields, concatenating when multiple questions map to the same field. Second pass applies templates from `field_aggregation` config, replacing `{question_id}` placeholders with actual responses.

**Walkthrough:**
- `get_question_by_id()` is a simple linear scan of the questions list. Returns None if no match — the caller skips that answer.
- `aggregate_fields()` iterates over all answers. For each:
  - Looks up the question config to get `platform_field`.
  - Skipped answers with None response are omitted entirely (important for clean submissions).
  - If the platform_field already has a value, uses the configured separator to concatenate.
  - If the platform_field is new, stores directly.
- Second pass: for each field in `field_aggregation` config, takes the template string and replaces `{question_id}` placeholders with actual responses from answers.

**Documentation:** Both functions have complete docstrings. The module docstring explains the three special cases handled (skip omission, multi-field concatenation, template rendering).

**Readability:** The two-pass approach is easy to follow — comments clearly separate "First pass: collect" from "Second pass: apply templates". Variable names are descriptive (`platform_field`, `response_text`, `rendered`).

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/tools/submit_tool.py`

**Purpose:** Final submission step — aggregates answers and dispatches to the platform adapter.

**Approach:** Reads platform config from state, calls aggregate_fields to build the payload, dispatches to the adapter via the registry, and updates state with the result.

**Walkthrough:**
- Extracts `platform_type` and `platform_config` from `state["config"]["platform"]`.
- Calls `aggregate_fields(state)` to build the payload dict.
- Gets the adapter via `get_adapter(platform_type)` — this will raise ValueError for unknown types.
- Awaits `adapter.submit(payload, platform_config)`.
- On success: stores `ticket_id` and `ticket_url` in state, returns success dict.
- On failure: returns error dict without modifying state.

**Documentation:** Complete docstring with Args and Returns covering both success and failure. Module docstring explains the submission pipeline and adapter dispatch pattern.

**Readability:** Short, focused function. The branching is clear — success path stores and returns, failure path just returns. The comment in the module docstring explains why this tool doesn't know about specific platforms.

**Issues Found:**
- None — code meets standards.

### `backend/tests/test_agent_tools.py`

**Purpose:** 22 tests covering all four tool modules.

**Approach:** Uses a `_base_state()` helper that returns a minimal valid session state dict with 3 questions covering all interesting variations (required text, required text same field, optional with skip_default). Each test class corresponds to a tool function.

**Walkthrough:**
- `_base_state(**overrides)` builds a complete state dict with config, questions, empty answers, and tracking fields. Overrides allow tests to set specific starting conditions.
- `TestStoreAnswer` (3 tests): Verifies answer storage, answers dict creation, and unvalidated answer storage.
- `TestAdvanceQuestion` (2 tests): Verifies index increment and tracking field reset.
- `TestIncrementAttempts` (2 tests): Verifies counter increment from 0 and from 1.
- `TestSetGuidance` (1 test): Verifies guidance string storage and return.
- `TestSkipQuestion` (4 tests): Covers optional with default, optional with null default, required error, and past-end error.
- `TestGetQuestionById` (2 tests): Covers found and not-found cases.
- `TestAggregateFields` (5 tests): Covers single field, multi-field with template, null skip omission, default skip inclusion, and template placeholder replacement.
- `TestSubmitIntake` (3 tests): Uses `AsyncMock` and `patch` to mock the adapter. Tests success (state updated), failure (error returned, state untouched), and correct adapter dispatch.

**Documentation:** Module docstring lists all tools covered. Each test class has a class docstring. Each test has a docstring explaining what it verifies.

**Readability:** Tests are well-organized by tool. Each test follows arrange-act-assert. The `_base_state()` helper keeps tests concise while remaining readable.

**Issues Found:**
- None — code meets standards.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | ✅ | Every function and test class has a complete docstring |
| Comments explain "why" not "what" | ✅ | Comments explain skip_default semantics, two-pass reasoning, adapter dispatch pattern |
| No `console.log` or `print()` | ✅ | No print statements anywhere |
| Type hints on all Python functions | ✅ | All function signatures and return types annotated |
| No `any` types in TypeScript | N/A | Python-only task |
| Error handling on async operations | ✅ | submit_tool handles adapter failure via SubmissionResult |
| Descriptive variable/function names | ✅ | platform_field, response_text, question_config, etc. |
| No deep nesting (max 2-3 levels) | ✅ | Maximum 2 levels in aggregation_tool loops |
| Tests cover happy path | ✅ | 22 tests covering all tools + edge cases |
| No hardcoded strings for config values | ✅ | Error messages are descriptive, config values come from state |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The agent tools are clean, focused, and well-documented. Each tool follows the same mutation-plus-return pattern that ADK expects, and the code reads linearly from top to bottom. The two-pass aggregation algorithm is the most complex piece, but it's clearly commented and easy to trace. All 22 tests pass, covering happy paths, edge cases, and error conditions. The tools are ready to be wrapped as FunctionTools in Tasks 4.0-5.0.
