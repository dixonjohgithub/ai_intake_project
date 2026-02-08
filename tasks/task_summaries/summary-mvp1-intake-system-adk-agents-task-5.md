# Task Summary: Orchestration Agents + Submission Pipeline

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 5.0 — Orchestration agents + 6.0 — Submission agent pipeline
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`

## What Was Built

Implemented the complete agent hierarchy for the conversational intake system. This includes: Greeter Agent (collects user name/email before questions), Question Cycle (inner LoopAgent for one question), Intake Loop (outer LoopAgent over all questions), Submission Agent pipeline (review + submit as SequentialAgent), Root Orchestrator (top-level entry point), and the `build_orchestrator()` assembly function. Also updated Ask Agent and Assist Agent to use the user's name for personalization, and added `user_name`/`user_email` to session state. Tasks 5.0 and 6.0 were combined because the orchestrator needs the submission agent for assembly. All 246 tests pass.

## Key Decisions

- **Decision:** Added a Greeter Agent for name/email collection instead of using YAML questions.
  - **Why:** Name and email are system-level identity, not product-specific intake data. Every intake needs them regardless of the YAML config. The greeter runs once at session start, stores identity in state, then the Ask/Assist agents use the name for personalization throughout.
  - **Alternatives considered:** Adding name/email as YAML config questions. Rejected because it would require every YAML config to duplicate these questions and they'd be treated as answers rather than identity.

- **Decision:** Used "completion checker" LlmAgents with escalate tools instead of LoopAgent exit callbacks.
  - **Why:** ADK's LoopAgent exits when a sub-agent's event has `actions.escalate=True`. The cleanest way to trigger this is a minimal LlmAgent that calls a tool which checks state and sets `escalate`. This keeps the exit logic in a testable tool function rather than buried in callback code.
  - **Alternatives considered:** Using `before_model_callback` on the LoopAgent to check exit conditions. Rejected because callbacks run before the LLM call, not after the sub-agent completes, so timing is wrong.

- **Decision:** Combined Tasks 5.0 and 6.0 into a single implementation pass.
  - **Why:** The `build_orchestrator()` function needs to import and assemble the submission agent. Building them separately would have required a stub import in the orchestrator. Building both at once produces a complete, working hierarchy.

- **Decision:** Submission Agent uses a SequentialAgent (review → submit) rather than an LlmAgent with tools.
  - **Why:** The review step requires a full conversation turn (present summary, wait for confirmation). A SequentialAgent naturally handles this: the review agent gets one turn to present and collect confirmation, then the submitter agent gets one turn to call tools. An LlmAgent with both review and submit responsibilities would be harder to control.

- **Decision:** Safety `max_iterations` on both LoopAgents.
  - **Why:** LoopAgents loop until escalate. If the completion checker fails to escalate (e.g., LLM doesn't call the tool), the loop would run forever. max_iterations=5 for the question cycle (3 attempts + buffer) and max_iterations=20 for the intake loop (typical intakes have 5-15 questions) prevents this.

## Key Insights

- The user's name flows through the system via `state["user_name"]` — set by the Greeter, read by Ask Agent (personalized question presentation), Assist Agent (warm help messages), Review Agent (addressed by name), Submitter Agent (result delivery), and Root Orchestrator.
- ADK LoopAgent's escalate mechanism is event-based — a tool sets `tool_context.actions.escalate = True`, which propagates through the event to the LoopAgent, which breaks the loop. This is clean but requires an extra "checker" agent to call the tool after each iteration.
- The question cycle's `_check_question_complete` tool checks multiple exit conditions: validated, max attempts, skipped, and index-already-advanced. The last check is a safety net — if the validation agent already called `advance_question`, the index will have moved past the current question.

## Key Outcomes

- Complete agent hierarchy: 15 named agents assembled into a tree
- Greeter Agent with `_store_user_identity` tool for personalization
- Question Cycle: LoopAgent wrapping Ask → Router → Checker sequence
- Intake Loop: LoopAgent wrapping Question Cycle → Intake Checker sequence
- Submission pipeline: SequentialAgent with Review Agent → Submitter Agent
- `build_orchestrator()` single entry point for the FastAPI chat endpoint
- Name personalization across Ask, Assist, Review, Submitter, and Root agents
- `user_name` and `user_email` added to session state initialization
- 47 new tests (34 orchestrator + 13 submission pipeline)
- Full suite: 246 tests pass with no regressions

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `backend/app/agents/orchestrator.py` | Created | Full agent hierarchy: greeter, question cycle, intake loop, root orchestrator, build_orchestrator() |
| `backend/app/agents/submission_agent.py` | Created | Submission pipeline: review agent + submitter agent as SequentialAgent |
| `backend/app/agents/ask_agent.py` | Modified | Added user_name personalization to instruction provider |
| `backend/app/agents/assist_agent.py` | Modified | Added user_name personalization to instruction provider |
| `backend/app/routes/sessions.py` | Modified | Added user_name and user_email to initial session state |
| `backend/tests/test_orchestrator.py` | Created | 34 tests for hierarchy assembly, tools, and personalization |
| `backend/tests/test_submission_pipeline.py` | Created | 13 tests for submission agent, tools, and instructions |

## Dependencies and Impact

- Depends on google-adk (LlmAgent, LoopAgent, SequentialAgent, FunctionTool) — already installed.
- Depends on all Task 3.0 tools and Task 4.0 agents.
- The FastAPI chat endpoint (FastAPI track) will call `build_orchestrator()` to get the root agent.
- The YAML configs (Task 8.0) define the questions the intake loop iterates over.
- The session endpoint now includes `user_name` and `user_email` in initial state — existing session tests may need to account for these new fields.

## Open Issues or TODOs

- GEMINI_MODEL constant is duplicated across 6+ agent files. Should be extracted to `agents/constants.py`.
- The review agent currently just presents the summary. Task 6.0's spec mentions allowing edits if the user rejects — this would require routing back to specific questions, which is complex for MVP1. The current implementation asks for confirmation and proceeds.
- The completion checker agents are minimal LlmAgents that only call a tool. These could be replaced with custom BaseAgent subclasses that don't use the LLM at all, reducing latency and cost. This optimization can be done post-MVP1.
- Integration testing with the actual Gemini model is needed to verify the agents behave correctly in a real conversation flow.
