# Task Summary: Agent Tools

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 3.0 — Agent tools
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`

## What Was Built

Implemented the four core agent tools that agents use to manage session state and orchestrate the intake flow: state management tools (store, advance, increment, guidance), skip tool for optional questions, field aggregation tool for mapping answers to platform fields, and the async submission tool that dispatches to platform adapters. All 22 tests pass.

## Key Decisions

- **Decision:** All state tools mutate the state dict in place AND return a status dict.
  - **Why:** The ADK framework passes session state as the first argument to FunctionTools and uses the return value as the tool result shown to the agent. Both are needed — mutation for persistence, return for agent awareness.
  - **Alternatives considered:** Returning a new state dict (immutable approach), but ADK expects in-place mutation of the session state object.

- **Decision:** The skip tool advances the question index and resets tracking fields itself, rather than calling `advance_question()`.
  - **Why:** Skip is a single atomic operation — it stores the skip answer and advances in one step. Delegating to advance_question would require the agent to make two tool calls for a skip, which adds unnecessary complexity and a potential failure point.
  - **Alternatives considered:** Having the agent call skip_question then advance_question separately. Rejected because the skip path should be one call to keep the agent's decision tree simple.

- **Decision:** The aggregation tool uses a two-pass approach: collect answers into fields, then apply templates.
  - **Why:** Templates need access to all question responses at once (e.g., `## Problem\n{q1}\n\n## Requirements\n{q2}`). Collecting first ensures all responses are available before template rendering.
  - **Alternatives considered:** Single-pass with deferred template resolution. Rejected for readability — two explicit passes are easier to follow.

- **Decision:** The submit tool reads `platform_config` from state but doesn't pass it to `aggregate_fields`.
  - **Why:** Field aggregation is purely about mapping answers to field names — it doesn't need platform credentials or connection details. The platform_config only matters for the adapter's submit call.

## Key Insights

- The `_base_state()` test helper with 3 questions (required text, required text same field, optional with skip_default) covers all the interesting edge cases: single field mapping, multi-question aggregation, skip behavior, and template rendering.
- Skipped questions with `None` response are omitted from the submission payload entirely — this is by design so that platform fields aren't populated with empty/null values for questions the user chose not to answer.
- The submit tool is the only async tool — all others are synchronous. This is because only submit needs to await the adapter's HTTP call to the platform.

## Key Outcomes

- 4 tool modules providing 7 functions that cover the full state management lifecycle
- Two-pass field aggregation with template support for combining multiple answers into a single platform field
- Async submission pipeline: aggregate → dispatch → update state
- 22 passing tests covering all tools, edge cases, and error paths
- Full test suite (99 tests) passes with no regressions

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `backend/app/agents/tools/state_tools.py` | Created | store_answer, advance_question, increment_attempts, set_guidance |
| `backend/app/agents/tools/skip_tool.py` | Created | skip_question with required check and skip_default handling |
| `backend/app/agents/tools/aggregation_tool.py` | Created | aggregate_fields (two-pass) and get_question_by_id helper |
| `backend/app/agents/tools/submit_tool.py` | Created | async submit_intake dispatching to platform adapters |
| `backend/tests/test_agent_tools.py` | Created | 22 tests across all 4 tool modules |

## Dependencies and Impact

- No new dependencies. submit_tool imports from `app.adapters.registry` (Task 2.0) and `aggregation_tool` (this task).
- The question flow agents (Task 4.0) will wrap these tools as `FunctionTool` instances and use them for state transitions during the conversation.
- The orchestration agents (Task 5.0) will use `advance_question` and `increment_attempts` to control the question loop's exit conditions.
- The submission agent (Task 6.0) will call `submit_intake` as the final step.

## Open Issues or TODOs

- These tools are plain functions — they will be wrapped as `google.adk.tools.FunctionTool` when agents are built in Tasks 4.0-5.0.
- The `increment_attempts` function hardcodes `max_attempts: 3` in its return dict. This could be made configurable via the YAML config if different intake forms need different retry limits.
- The aggregation tool doesn't handle the edge case where a template references a question_id that has no answer (e.g., if a question was somehow skipped without storing anything). It will leave the `{question_id}` placeholder in the rendered text. This is acceptable for MVP1 since the question flow guarantees all questions get answered or explicitly skipped.
