# Code Review: Question Flow Agents

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 4.0 — Question flow agents
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-4.md`

## Code Structure Overview

The four agents form the inner loop of the intake conversation. Each has a factory function and a dynamic instruction provider.

```
User message
  → Router Agent (classifies intent)
    → transfer to Validation Agent (substantive answer)
      → calls state tools: store_answer, advance_question OR increment_attempts, set_guidance
    → transfer to Assist Agent (help request)
      → generates suggestion text (no tools)
    → calls skip_question_tool (skip request)
      → mutates state directly

Ask Agent (presents next question, runs at start of each question cycle)
  → reads state to build prompt (no tools)
```

## File-by-File Review

### `backend/app/agents/ask_agent.py`

**Purpose:** Presents the current intake question in a conversational tone.

**Approach:** Factory function `build_ask_agent()` returns an LlmAgent with a dynamic `InstructionProvider` that reads question config from session state. No tools — the agent only generates text.

**Walkthrough:**
- `_build_ask_instruction()` reads the current question index, question config, attempts, and guidance from state.
- Builds instruction in parts: base role, question context, type-specific presentation (text/dropdown/multi-select), optional skip mention, and retry guidance.
- The instruction adapts to three question types: text (free-form), dropdown (lists options), multi-select (lists options, mentions multiple selection).
- Past-last-question guard returns a completion message.
- Retry guidance is only included when `attempts > 0 AND guidance is not None`.

**Documentation:** Complete docstrings on both functions. Module docstring explains the agent's role and boundaries.

**Readability:** The instruction builder uses a list of parts joined by newlines — easy to read and extend. Each section is clearly labeled with comments. Question type handling uses simple if/elif branches.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/validation_agent.py`

**Purpose:** Evaluates user responses against quality criteria and manages state transitions.

**Approach:** Factory function returns an LlmAgent with 4 FunctionTool wrappers that bridge ADK's ToolContext to the existing state tool functions.

**Walkthrough:**
- Four wrapper functions (`_store_answer_tool`, `_advance_question_tool`, `_increment_attempts_tool`, `_set_guidance_tool`) each accept `tool_context` as the last parameter and delegate to the corresponding state tool with `tool_context.state`.
- `_build_validation_instruction()` reads the current question's criteria and constructs evaluation rules. It includes:
  - All criteria fields: guideline, min_length, must_include_keywords, format, requires_justification, allowed_values.
  - Decision logic: what to do on pass (store + advance) vs fail (increment + guidance).
  - Final attempt handling: on the last attempt (attempts >= MAX_ATTEMPTS - 1), tells the agent to store the answer as unvalidated and advance anyway.
- The instruction explicitly tells the agent to always call tools and never just reply with text.

**Documentation:** Complete docstrings on all functions. The factory function docstring details state dependencies and mutations.

**Readability:** Tool wrappers are straightforward one-liner delegates with clear docstrings. The instruction builder uses the same parts-list pattern as the Ask Agent. The MAX_ATTEMPTS constant is defined at module level.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/assist_agent.py`

**Purpose:** Helps stuck users by generating suggestions based on question context and prior answers.

**Approach:** Factory function returns an LlmAgent with a dynamic instruction provider. No tools — the agent only generates conversational text.

**Walkthrough:**
- `_build_assist_instruction()` reads the current question, its guideline, and all prior answers.
- For dropdown/multi-select questions, includes the available options so the agent can explain them.
- Prior answers are formatted as "Question: Answer" pairs to give the agent project context for making relevant suggestions.
- The instruction emphasizes being warm and encouraging, not judgmental.

**Documentation:** Complete docstrings. Module docstring explains the assistance strategy and context sources.

**Readability:** Clean code with the same patterns as other agents. The prior-answers loop uses a `next()` call to find question config by ID — clear and readable.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/router_agent.py`

**Purpose:** Classifies user messages and dispatches to the right handler.

**Approach:** Factory function accepts validation_agent and assist_agent as parameters, wires them as sub_agents for transfer capability, and adds skip_question as a direct tool.

**Walkthrough:**
- `_skip_question_tool()` is a thin wrapper around `skip_question(tool_context.state)`.
- `_build_router_instruction()` constructs classification rules with three categories (substantive answer, help request, skip request), explicit disambiguation examples, and current question context.
- The `build_router_agent()` factory takes the two sub-agents as parameters. ADK automatically provides `transfer_to_agent()` when sub_agents are defined.
- The instruction includes current question context (required/optional) to help the agent handle skip attempts on required questions.

**Documentation:** Complete docstrings. Module docstring explains the classification challenge and gives examples.

**Readability:** The classification instruction is well-structured with clear categories, action instructions, and disambiguation examples. The factory function signature makes the dependency on validation and assist agents explicit.

**Issues Found:**
- None — code meets standards.

### `backend/tests/test_agents.py`

**Purpose:** 37 tests covering all four agents.

**Approach:** Tests agent construction (factory returns correct type, tools/sub-agents wired) and instruction generation (correct content for different state configurations). Uses `_mock_context()` and `_base_state()` helpers.

**Walkthrough:**
- `TestBuildAskAgent` (3 tests): Verifies LlmAgent creation, no tools, dynamic instruction.
- `TestAskInstruction` (8 tests): Question text, number, type-specific presentation, optional skip, retry guidance, first attempt, past-end.
- `TestBuildValidationAgent` (3 tests): LlmAgent creation, 4 tools with correct names, dynamic instruction.
- `TestValidationInstruction` (5 tests): Criteria inclusion, question ID, retry flow, final attempt, past-end.
- `TestBuildAssistAgent` (3 tests): LlmAgent creation, no tools, dynamic instruction.
- `TestAssistInstruction` (5 tests): Question text, guideline, prior answers, no-answers case, dropdown options.
- `TestBuildRouterAgent` (4 tests): LlmAgent creation, skip tool, sub-agents, dynamic instruction.
- `TestRouterInstruction` (6 tests): Categories, transfer targets, current question, required/optional, distinction examples.

**Documentation:** Module docstring, class docstrings, and individual test docstrings.

**Readability:** Well-organized by agent. The `_base_state()` helper includes three question types (text required, dropdown required, text optional with skip_default) which covers all interesting test scenarios.

**Issues Found:**
- None — code meets standards.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | ✅ | Every function, including wrappers, has a complete docstring |
| Comments explain "why" not "what" | ✅ | Module-level comments explain agent roles, tool wrapper rationale |
| No `console.log` or `print()` | ✅ | No print statements anywhere |
| Type hints on all Python functions | ✅ | All function signatures and return types annotated |
| No `any` types in TypeScript | N/A | Python-only task |
| Error handling on async operations | ✅ | N/A — no async in agent builders; tools delegate error handling to state tools |
| Descriptive variable/function names | ✅ | instruction_parts, question_text, option_labels, etc. |
| No deep nesting (max 2-3 levels) | ✅ | Maximum 2 levels in instruction builders |
| Tests cover happy path | ✅ | 37 tests covering construction and instruction generation |
| No hardcoded strings for config values | ✅ | GEMINI_MODEL constant, MAX_ATTEMPTS constant |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The four question flow agents are cleanly structured with a consistent pattern: factory function + dynamic instruction provider. The tool wrapper pattern in the Validation Agent elegantly bridges ADK's ToolContext to the existing state tools without coupling those tools to ADK. The Router Agent's classification instruction includes good disambiguation examples for the tricky help-vs-answer distinction. All 37 tests pass, covering construction, instruction generation, and edge cases. The agents are ready to be composed into the orchestration hierarchy in Task 5.0.
