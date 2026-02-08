# Task Summary: Question Flow Agents

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 4.0 — Question flow agents
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`

## What Was Built

Implemented the four specialized LlmAgents that power the question-answer cycle: Ask Agent (presents questions conversationally), Validation Agent (evaluates responses against criteria), Assist Agent (helps stuck users with suggestions), and Router Agent (classifies messages and dispatches to the right handler). All agents use dynamic instruction providers that read from session state, so a single agent instance adapts as the user progresses through questions. All 37 tests pass.

## Key Decisions

- **Decision:** Used `InstructionProvider` (callable) instead of static string instructions.
  - **Why:** Each agent needs to read the current question, criteria, attempts, and guidance from session state on every invocation. Static strings with `{placeholder}` syntax can't handle the conditional logic needed (e.g., including retry guidance only when attempts > 0, adapting to question type).
  - **Alternatives considered:** Static instruction with state placeholders. Rejected because the instructions have conditional sections and computed values that can't be expressed with simple string interpolation.

- **Decision:** Validation Agent tool wrappers bridge between ADK `ToolContext` and existing state tool functions.
  - **Why:** The state tools from Task 3.0 take `state: dict` as their first parameter, but ADK's FunctionTool injects `tool_context: ToolContext`. Wrapper functions like `_store_answer_tool(question_id, response, validated, tool_context)` extract `tool_context.state` and delegate to the existing functions.
  - **Alternatives considered:** (1) Rewriting the state tools to accept ToolContext directly — rejected because the tools should remain testable without ADK dependencies. (2) Using a lambda — rejected for readability and docstring support.

- **Decision:** Router Agent uses ADK's automatic `transfer_to_agent` mechanism via sub_agents.
  - **Why:** When an LlmAgent has `sub_agents`, ADK automatically provides a `transfer_to_agent()` tool. The Router Agent's instruction tells the LLM to call it with the target agent name ("validation_agent" or "assist_agent"). This is cleaner than manually creating a TransferToAgentTool.
  - **Alternatives considered:** Explicit TransferToAgentTool with agent_names enum. Could be added later if the LLM hallucinates agent names, but for a small agent set (2 targets) the default mechanism works well.

- **Decision:** Ask and Assist agents have no tools.
  - **Why:** These agents only generate conversational text. Ask presents questions; Assist suggests answers. Neither needs to modify state — that's the Validation Agent's job. Keeping them tool-free simplifies their behavior and reduces the chance of unintended side effects.

## Key Insights

- The `ReadonlyContext.state` is a `MappingProxyType` (read-only view), while `ToolContext.state` is writable. This naturally enforces the pattern: instruction providers read state, tools write state.
- Testing LlmAgents without calling the LLM is straightforward — test the instruction providers directly with mock contexts. This verifies the structural correctness (right prompt content, tools wired, sub-agents configured) without needing LLM integration tests.
- The Validation Agent's instruction changes behavior on the final attempt (attempt 3 of 3): instead of offering retry guidance, it tells the agent to accept the answer and advance. This prevents infinite loops in the question cycle.
- The Router Agent's classification prompt includes explicit disambiguation examples ("I don't know the priority" = help vs "The priority is low" = answer) because this distinction is the hardest for the LLM to get right.

## Key Outcomes

- 4 agent modules with factory functions and dynamic instruction providers
- Tool wrappers bridging ADK ToolContext to existing state tool functions
- Router Agent with sub-agent transfer for message classification
- 37 passing tests covering agent construction, instruction generation, tool wiring, and sub-agent configuration
- Full test suite (147 tests) passes with no regressions

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `backend/app/agents/ask_agent.py` | Created | Ask Agent — presents questions conversationally |
| `backend/app/agents/validation_agent.py` | Created | Validation Agent — evaluates responses, manages retry flow |
| `backend/app/agents/assist_agent.py` | Created | Assist Agent — helps stuck users with suggestions |
| `backend/app/agents/router_agent.py` | Created | Router Agent — classifies messages and dispatches |
| `backend/tests/test_agents.py` | Created | 37 tests for all four agents |

## Dependencies and Impact

- Depends on `google-adk` package (LlmAgent, FunctionTool, ReadonlyContext) — already installed.
- Depends on Task 3.0 tools (state_tools, skip_tool) for the Validation Agent and Router Agent wrappers.
- The orchestration agents (Task 5.0) will compose these agents into SequentialAgent and LoopAgent hierarchies.
- The GEMINI_MODEL constant ("gemini-2.0-flash") is defined in each agent module. If the model needs to change, it should be extracted to a shared constant in a future task.

## Open Issues or TODOs

- The GEMINI_MODEL constant is duplicated across all four agent files. Consider extracting to a shared `agents/constants.py` when building the orchestrator (Task 5.0).
- LLM integration tests are not included — these tests verify structure only. End-to-end testing with the actual Gemini model should be done during Task 5.0 (orchestration) or as a separate integration test task.
- The Validation Agent's MAX_ATTEMPTS constant (3) is hardcoded. Could be made configurable via YAML if different intakes need different retry limits.
