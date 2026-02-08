"""Tests for question flow agents: ask, validation, assist, and router.

Tests agent construction, dynamic instruction generation, tool wiring,
and sub-agent configuration. Does NOT test LLM responses — these tests
verify the structural correctness of agents by checking their instruction
providers produce the right prompts and their tools are properly wired.
"""

from unittest.mock import MagicMock

from google.adk.agents import LlmAgent

from app.agents.ask_agent import build_ask_agent, _build_ask_instruction
from app.agents.assist_agent import build_assist_agent, _build_assist_instruction
from app.agents.router_agent import build_router_agent, _build_router_instruction
from app.agents.validation_agent import (
    build_validation_agent,
    _build_validation_instruction,
)


# ---------------------------------------------------------------------------
# Helpers — mock ReadonlyContext backed by session state
# ---------------------------------------------------------------------------


def _mock_context(state: dict) -> MagicMock:
    """Creates a mock ReadonlyContext with the given session state.

    The ReadonlyContext.state property returns a read-only view of the
    session state. For testing, we use a MagicMock with the state dict
    directly accessible via the .state property.

    Args:
        state: The session state dict to expose through the context.

    Returns:
        A MagicMock that behaves like a ReadonlyContext for instruction
        providers.
    """
    ctx = MagicMock()
    ctx.state = state
    return ctx


def _base_state(**overrides) -> dict:
    """Returns a minimal valid session state dict with optional overrides.

    Matches the state shape created by the session endpoint and used by
    all agent tools and instruction providers.

    Args:
        **overrides: Key-value pairs to override in the base state.

    Returns:
        A session state dict ready for testing.
    """
    state = {
        "current_question_index": 0,
        "current_question_validated": False,
        "current_question_attempts": 0,
        "current_guidance": None,
        "total_questions": 3,
        "answers": {},
        "config": {
            "questions": [
                {
                    "id": "q1",
                    "text": "What is the business problem you're trying to solve?",
                    "type": "text",
                    "required": True,
                    "platform_field": "description",
                    "criteria": {
                        "guideline": "Describe the problem clearly.",
                        "min_length": 20,
                    },
                },
                {
                    "id": "q2",
                    "text": "What priority level?",
                    "type": "dropdown",
                    "required": True,
                    "platform_field": "priority",
                    "criteria": {"guideline": "Select priority."},
                    "options": [
                        {"label": "High", "value": "high"},
                        {"label": "Medium", "value": "medium"},
                        {"label": "Low", "value": "low"},
                    ],
                },
                {
                    "id": "q3",
                    "text": "Any accessibility requirements?",
                    "type": "text",
                    "required": False,
                    "platform_field": "custom_field_10045",
                    "criteria": {"guideline": "WCAG requirements."},
                    "skip_default": "None specified",
                },
            ],
            "platform": {"type": "test", "config": {}},
            "field_aggregation": {},
        },
    }
    state.update(overrides)
    return state


# ---------------------------------------------------------------------------
# Ask Agent tests
# ---------------------------------------------------------------------------


class TestBuildAskAgent:
    """Tests for the Ask Agent factory function."""

    def test_returns_llm_agent(self) -> None:
        """build_ask_agent creates an LlmAgent instance."""
        agent = build_ask_agent()

        assert isinstance(agent, LlmAgent)
        assert agent.name == "ask_agent"

    def test_has_no_tools(self) -> None:
        """Ask Agent should have no tools — it only presents questions."""
        agent = build_ask_agent()

        assert agent.tools is None or len(agent.tools) == 0

    def test_uses_dynamic_instruction(self) -> None:
        """Ask Agent uses an InstructionProvider, not a static string."""
        agent = build_ask_agent()

        assert callable(agent.instruction)


class TestAskInstruction:
    """Tests for the Ask Agent's dynamic instruction provider."""

    def test_includes_question_text(self) -> None:
        """Instruction includes the current question text."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "What is the business problem" in instruction

    def test_includes_question_number(self) -> None:
        """Instruction includes the question number context."""
        state = _base_state(current_question_index=1)
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "question 2 of 3" in instruction

    def test_text_question_presentation(self) -> None:
        """Text questions are presented as free-text."""
        state = _base_state(current_question_index=0)
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "free-text" in instruction

    def test_dropdown_question_shows_options(self) -> None:
        """Dropdown questions include the available options."""
        state = _base_state(current_question_index=1)
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "High" in instruction
        assert "Medium" in instruction
        assert "Low" in instruction
        assert "dropdown" in instruction

    def test_optional_question_mentions_skip(self) -> None:
        """Optional questions mention the skip option."""
        state = _base_state(current_question_index=2)
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "skip" in instruction.lower()
        assert "optional" in instruction.lower()

    def test_retry_includes_guidance(self) -> None:
        """On retry attempts, the instruction includes guidance feedback."""
        state = _base_state(
            current_question_attempts=1,
            current_guidance="Please include the affected user group.",
        )
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "Please include the affected user group." in instruction
        assert "attempt 2" in instruction

    def test_first_attempt_no_guidance(self) -> None:
        """On the first attempt, no retry guidance is included."""
        state = _base_state(current_question_attempts=0, current_guidance=None)
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "attempt" not in instruction.lower() or "attempt 1" not in instruction.lower()
        assert "Feedback:" not in instruction

    def test_past_last_question(self) -> None:
        """When past the last question, instruction signals completion."""
        state = _base_state(current_question_index=5)
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "submit" in instruction.lower() or "answered" in instruction.lower()


# ---------------------------------------------------------------------------
# Validation Agent tests
# ---------------------------------------------------------------------------


class TestBuildValidationAgent:
    """Tests for the Validation Agent factory function."""

    def test_returns_llm_agent(self) -> None:
        """build_validation_agent creates an LlmAgent instance."""
        agent = build_validation_agent()

        assert isinstance(agent, LlmAgent)
        assert agent.name == "validation_agent"

    def test_has_four_tools(self) -> None:
        """Validation Agent has 4 tools: store, advance, increment, guidance."""
        agent = build_validation_agent()

        assert len(agent.tools) == 4
        tool_names = [t.name for t in agent.tools]
        assert "_store_answer_tool" in tool_names
        assert "_advance_question_tool" in tool_names
        assert "_increment_attempts_tool" in tool_names
        assert "_set_guidance_tool" in tool_names

    def test_uses_dynamic_instruction(self) -> None:
        """Validation Agent uses an InstructionProvider."""
        agent = build_validation_agent()

        assert callable(agent.instruction)


class TestValidationInstruction:
    """Tests for the Validation Agent's dynamic instruction provider."""

    def test_includes_question_criteria(self) -> None:
        """Instruction includes the question's validation criteria."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_validation_instruction(ctx)

        assert "Describe the problem clearly" in instruction
        assert "Minimum length: 20" in instruction

    def test_includes_question_id(self) -> None:
        """Instruction includes the question ID for tool calls."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_validation_instruction(ctx)

        assert "q1" in instruction

    def test_first_attempt_shows_retry_option(self) -> None:
        """On first attempts, instruction includes retry flow."""
        state = _base_state(current_question_attempts=0)
        ctx = _mock_context(state)

        instruction = _build_validation_instruction(ctx)

        assert "increment_attempts_tool" in instruction
        assert "set_guidance_tool" in instruction

    def test_final_attempt_accepts_answer(self) -> None:
        """On the final attempt, instruction says to accept the answer."""
        state = _base_state(current_question_attempts=2)
        ctx = _mock_context(state)

        instruction = _build_validation_instruction(ctx)

        # On final attempt, should tell agent to store and advance (not retry)
        assert "FINAL attempt" in instruction
        assert "accept" in instruction.lower() or "move on" in instruction.lower()

    def test_past_last_question(self) -> None:
        """When past the last question, no validation is needed."""
        state = _base_state(current_question_index=5)
        ctx = _mock_context(state)

        instruction = _build_validation_instruction(ctx)

        assert "No validation needed" in instruction


# ---------------------------------------------------------------------------
# Assist Agent tests
# ---------------------------------------------------------------------------


class TestBuildAssistAgent:
    """Tests for the Assist Agent factory function."""

    def test_returns_llm_agent(self) -> None:
        """build_assist_agent creates an LlmAgent instance."""
        agent = build_assist_agent()

        assert isinstance(agent, LlmAgent)
        assert agent.name == "assist_agent"

    def test_has_no_tools(self) -> None:
        """Assist Agent has no tools — it only generates suggestions."""
        agent = build_assist_agent()

        assert agent.tools is None or len(agent.tools) == 0

    def test_uses_dynamic_instruction(self) -> None:
        """Assist Agent uses an InstructionProvider."""
        agent = build_assist_agent()

        assert callable(agent.instruction)


class TestAssistInstruction:
    """Tests for the Assist Agent's dynamic instruction provider."""

    def test_includes_question_text(self) -> None:
        """Instruction includes the current question being asked."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_assist_instruction(ctx)

        assert "What is the business problem" in instruction

    def test_includes_guideline(self) -> None:
        """Instruction includes the question's guideline for context."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_assist_instruction(ctx)

        assert "Describe the problem clearly" in instruction

    def test_includes_prior_answers(self) -> None:
        """Instruction includes previously answered questions for context."""
        state = _base_state(
            current_question_index=1,
            answers={
                "q1": {
                    "response": "Checkout conversion is dropping.",
                    "validated": True,
                    "skipped": False,
                    "attempts": 1,
                },
            },
        )
        ctx = _mock_context(state)

        instruction = _build_assist_instruction(ctx)

        assert "Checkout conversion is dropping" in instruction
        assert "previously answered" in instruction.lower() or "Context from" in instruction

    def test_no_prior_answers_no_context_section(self) -> None:
        """When no prior answers exist, context section is omitted."""
        state = _base_state(answers={})
        ctx = _mock_context(state)

        instruction = _build_assist_instruction(ctx)

        assert "Context from" not in instruction

    def test_dropdown_question_shows_options(self) -> None:
        """For dropdown questions, the options are included."""
        state = _base_state(current_question_index=1)
        ctx = _mock_context(state)

        instruction = _build_assist_instruction(ctx)

        assert "High" in instruction
        assert "Medium" in instruction
        assert "Low" in instruction


# ---------------------------------------------------------------------------
# Router Agent tests
# ---------------------------------------------------------------------------


class TestBuildRouterAgent:
    """Tests for the Router Agent factory function."""

    def test_returns_llm_agent(self) -> None:
        """build_router_agent creates an LlmAgent instance."""
        validation_agent = build_validation_agent()
        assist_agent = build_assist_agent()

        agent = build_router_agent(validation_agent, assist_agent)

        assert isinstance(agent, LlmAgent)
        assert agent.name == "router_agent"

    def test_has_skip_tool(self) -> None:
        """Router Agent has the skip_question tool."""
        validation_agent = build_validation_agent()
        assist_agent = build_assist_agent()

        agent = build_router_agent(validation_agent, assist_agent)

        assert len(agent.tools) == 1
        assert agent.tools[0].name == "_skip_question_tool"

    def test_has_sub_agents(self) -> None:
        """Router Agent has validation and assist as sub-agents."""
        validation_agent = build_validation_agent()
        assist_agent = build_assist_agent()

        agent = build_router_agent(validation_agent, assist_agent)

        assert len(agent.sub_agents) == 2
        sub_agent_names = [a.name for a in agent.sub_agents]
        assert "validation_agent" in sub_agent_names
        assert "assist_agent" in sub_agent_names

    def test_uses_dynamic_instruction(self) -> None:
        """Router Agent uses an InstructionProvider."""
        validation_agent = build_validation_agent()
        assist_agent = build_assist_agent()

        agent = build_router_agent(validation_agent, assist_agent)

        assert callable(agent.instruction)


class TestRouterInstruction:
    """Tests for the Router Agent's dynamic instruction provider."""

    def test_includes_classification_categories(self) -> None:
        """Instruction includes all three classification categories."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_router_instruction(ctx)

        assert "SUBSTANTIVE ANSWER" in instruction
        assert "HELP REQUEST" in instruction
        assert "SKIP REQUEST" in instruction

    def test_includes_transfer_targets(self) -> None:
        """Instruction includes the agent names to transfer to."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_router_instruction(ctx)

        assert "validation_agent" in instruction
        assert "assist_agent" in instruction

    def test_includes_current_question(self) -> None:
        """Instruction includes the current question for context."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_router_instruction(ctx)

        assert "What is the business problem" in instruction

    def test_required_question_noted(self) -> None:
        """Instruction notes when a question is required (no skip)."""
        state = _base_state(current_question_index=0)
        ctx = _mock_context(state)

        instruction = _build_router_instruction(ctx)

        assert "REQUIRED" in instruction

    def test_optional_question_noted(self) -> None:
        """Instruction notes when a question is optional (can skip)."""
        state = _base_state(current_question_index=2)
        ctx = _mock_context(state)

        instruction = _build_router_instruction(ctx)

        assert "optional" in instruction.lower()

    def test_includes_distinction_examples(self) -> None:
        """Instruction includes examples to help distinguish categories."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_router_instruction(ctx)

        # Should include examples that show the tricky distinctions
        assert "I don't know the priority" in instruction
        assert "The priority is low" in instruction
