# Code Review: Orchestration Agents + Submission Pipeline

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 5.0 — Orchestration agents + 6.0 — Submission agent pipeline
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-5.md`

## Code Structure Overview

The orchestrator assembles all agents into a tree, and the submission agent handles the final phase.

```
build_orchestrator()
  → build_ask_agent(), build_validation_agent(), build_assist_agent()
  → build_router_agent(validation, assist)
  → build_question_cycle(ask, router) → LoopAgent
  → build_intake_loop(question_cycle) → LoopAgent
  → build_greeter_agent()
  → build_submission_agent() → SequentialAgent(review, submitter)
  → build_root_orchestrator(greeter, intake_loop, submission) → LlmAgent
```

## File-by-File Review

### `backend/app/agents/orchestrator.py`

**Purpose:** Assembles the complete agent hierarchy and provides the `build_orchestrator()` entry point.

**Approach:** Builder-function pattern — each component has its own `build_*()` function. The main `build_orchestrator()` calls them in order and wires them together. LoopAgents use escalate-based exit via checker agents.

**Walkthrough:**
- **Greeter Agent** (`build_greeter_agent`): LlmAgent with `_store_user_identity` tool and dynamic instruction. Asks for name/email, stores in state, greets by name. Instruction adapts when name is already stored (resumed session).
- **Question Cycle** (`build_question_cycle`): LoopAgent wrapping a SequentialAgent of [Ask, Router, Completion Checker]. The checker calls `_check_question_complete` which tests 4 exit conditions (validated, max attempts, skipped, index advanced) and sets `escalate=True`.
- **Intake Loop** (`build_intake_loop`): LoopAgent wrapping [Question Cycle, Intake Checker]. The checker calls `_check_all_questions_complete` which tests `current_index >= total_questions`.
- **Root Orchestrator** (`build_root_orchestrator`): LlmAgent with 3 sub-agents (greeter, intake_loop, submission). Dynamic instruction describes the flow.
- **Assembly** (`build_orchestrator`): Calls all builders in dependency order, returns root.

**Documentation:** Complete docstrings on all functions including hierarchy diagram in `build_orchestrator()`. Module docstring shows the full agent tree.

**Readability:** Clear separation of concerns — each builder is independent and focused. The hierarchy is documented both in the module docstring and in the `build_orchestrator()` docstring.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/submission_agent.py`

**Purpose:** Handles the submission phase: review summary + platform dispatch.

**Approach:** SequentialAgent with two sub-agents: Review Agent (presents summary) and Submitter Agent (calls aggregate + submit tools).

**Walkthrough:**
- `_aggregate_fields_tool`: Wraps `aggregate_fields()`, stores the payload in state for the review agent. Returns status + payload dict.
- `_submit_intake_tool`: Async wrapper around `submit_intake()`. Updates `state["status"] = "submitted"` on success.
- `_build_review_instruction`: Reads all answers and formats them as a question→response list. Handles skipped questions (with default values and None). Uses the user's name.
- `_build_submitter_instruction`: Tells the agent to call aggregate then submit, and report the result. Uses the user's name.
- `build_submission_agent`: Assembles review + submitter into SequentialAgent.

**Documentation:** Complete docstrings. Module docstring notes this was scaffolded during Task 5.0 and will be refined in Task 6.0.

**Readability:** Clean and straightforward. The review instruction iterates over questions (not answers) to maintain the original question order, looking up answers by ID.

**Issues Found:**
- None — code meets standards.

### `backend/app/agents/ask_agent.py` (modified)

**Purpose:** Added user name personalization.

**Walkthrough:** Reads `state["user_name"]` and adds an instruction segment telling the agent to use the name occasionally. Guard clause ensures no name-related instruction when `user_name` is None.

**Issues Found:**
- None — minimal, targeted change.

### `backend/app/agents/assist_agent.py` (modified)

**Purpose:** Added user name personalization.

**Walkthrough:** Same pattern as ask_agent — reads name from state, adds instruction when available.

**Issues Found:**
- None — minimal, targeted change.

### `backend/app/routes/sessions.py` (modified)

**Purpose:** Added `user_name` and `user_email` to initial session state.

**Walkthrough:** Two new fields initialized to None with a comment explaining they're collected by the greeter agent.

**Issues Found:**
- None — minimal, targeted change.

### `backend/tests/test_orchestrator.py`

**Purpose:** 34 tests covering the orchestrator module.

**Walkthrough:**
- `TestBuildGreeterAgent` (3 tests): Agent creation, tool, dynamic instruction.
- `TestGreeterInstruction` (3 tests): New session asks for identity, existing name skips, includes product.
- `TestStoreUserIdentity` (1 test): Tool stores name and email in state.
- `TestCheckQuestionComplete` (4 tests): Validated escalates, max attempts escalates, skipped escalates, in-progress doesn't.
- `TestBuildQuestionCycle` (4 tests): Returns LoopAgent, has max_iterations, wraps SequentialAgent, correct sub-agents.
- `TestCheckAllQuestionsComplete` (2 tests): All answered escalates, remaining doesn't.
- `TestBuildIntakeLoop` (2 tests): Returns LoopAgent, has max_iterations.
- `TestRootInstruction` (4 tests): Product name, user name, submitted status, describes flow.
- `TestBuildRootOrchestrator` (2 tests): Returns LlmAgent, has 3 sub-agents.
- `TestBuildOrchestrator` (4 tests): Returns root, full hierarchy, question cycle nested, all names unique.
- `TestPersonalization` (5 tests): Name used in ask, assist, greeter, root instructions; works without name.

**Issues Found:**
- None — comprehensive coverage.

### `backend/tests/test_submission_pipeline.py`

**Purpose:** 13 tests covering the submission agent pipeline.

**Walkthrough:**
- `TestBuildSubmissionAgent` (3 tests): Returns SequentialAgent, has review + submitter, submitter has tools.
- `TestAggregateFieldsTool` (1 test): Aggregates and stores payload in state.
- `TestSubmitIntakeTool` (2 tests): Success updates state, failure doesn't.
- `TestReviewInstruction` (5 tests): All answers, question text, user name, skipped with default, skipped with None.
- `TestSubmitterInstruction` (2 tests): Describes flow, includes user name.

**Issues Found:**
- None — good coverage of tools and instructions.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | ✅ | Every function has a complete docstring |
| Comments explain "why" not "what" | ✅ | Safety limits, escalate pattern, identity vs questions |
| No `console.log` or `print()` | ✅ | No print statements |
| Type hints on all Python functions | ✅ | All signatures annotated |
| No `any` types in TypeScript | N/A | Python-only |
| Error handling on async operations | ✅ | submit_intake_tool handles failure gracefully |
| Descriptive variable/function names | ✅ | build_greeter_agent, _check_question_complete, etc. |
| No deep nesting (max 2-3 levels) | ✅ | Max 2 levels |
| Tests cover happy path | ✅ | 47 tests across both files |
| No hardcoded strings for config values | ✅ | GEMINI_MODEL constant, max_iterations as parameters |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The orchestrator cleanly assembles a 15-agent hierarchy using ADK's LoopAgent, SequentialAgent, and LlmAgent primitives. The builder-function pattern keeps each component independently testable. The escalate-based exit mechanism for LoopAgents is well-designed with multiple safety checks in the completion tools. The personalization feature (user name) flows naturally through session state and is used by 5 different agents. All 246 tests pass with no regressions. The agent hierarchy is ready for integration with the FastAPI chat endpoint and YAML configuration files.
