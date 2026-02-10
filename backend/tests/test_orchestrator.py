"""Tests for the single conversational intake agent (orchestrator).

Tests the orchestrator module: agent construction, dynamic instruction
generation for each phase, and tool wiring. Verifies structural
correctness without calling the LLM.
"""

from unittest.mock import MagicMock

from google.adk.agents import LlmAgent

from app.agents.orchestrator import (
    _build_intake_instruction,
    build_orchestrator,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mock_context(state: dict) -> MagicMock:
    """Creates a mock ReadonlyContext with the given session state."""
    ctx = MagicMock()
    ctx.state = state
    return ctx


def _base_state(**overrides) -> dict:
    """Returns a minimal valid session state dict with optional overrides."""
    state = {
        "current_question_index": 0,
        "current_question_validated": False,
        "current_question_attempts": 0,
        "current_guidance": None,
        "total_questions": 3,
        "answers": {},
        "status": "in_progress",
        "product": "Product Feature Intake",
        "config": {
            "questions": [
                {
                    "id": "q1",
                    "text": "Business problem?",
                    "type": "text",
                    "required": True,
                    "platform_field": "description",
                    "criteria": {
                        "guideline": "Describe the problem.",
                        "min_length": 20,
                    },
                },
                {
                    "id": "q2",
                    "text": "Priority level?",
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
                    "text": "Accessibility needs?",
                    "type": "text",
                    "required": False,
                    "platform_field": "custom_field_10045",
                    "criteria": {"guideline": "WCAG needs."},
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
# Agent construction tests
# ---------------------------------------------------------------------------


class TestBuildOrchestrator:
    """Tests for the build_orchestrator factory function."""

    def test_returns_llm_agent(self) -> None:
        """build_orchestrator returns a single LlmAgent."""
        agent = build_orchestrator()

        assert isinstance(agent, LlmAgent)
        assert agent.name == "intake_agent"

    def test_has_all_tools(self) -> None:
        """Agent has all 7 required tools."""
        agent = build_orchestrator()

        assert len(agent.tools) == 7
        tool_names = [t.name for t in agent.tools]
        assert "_store_answer_tool" in tool_names
        assert "_advance_question_tool" in tool_names
        assert "_increment_attempts_tool" in tool_names
        assert "_set_guidance_tool" in tool_names
        assert "_skip_question_tool" in tool_names
        assert "_aggregate_fields_tool" in tool_names
        assert "_submit_intake_tool" in tool_names

    def test_has_no_sub_agents(self) -> None:
        """Agent has no sub-agents — it's a flat single agent."""
        agent = build_orchestrator()

        assert agent.sub_agents is None or len(agent.sub_agents) == 0

    def test_uses_dynamic_instruction(self) -> None:
        """Agent uses a callable instruction provider."""
        agent = build_orchestrator()

        assert callable(agent.instruction)

    def test_logging_callbacks_attached(self) -> None:
        """Agent has logging callbacks attached."""
        agent = build_orchestrator()

        assert agent.before_model_callback is not None
        assert agent.after_model_callback is not None
        assert agent.before_tool_callback is not None
        assert agent.after_tool_callback is not None


# ---------------------------------------------------------------------------
# Phase 1: Questioning instruction tests
# ---------------------------------------------------------------------------


class TestQuestioningPhase:
    """Tests for the instruction when asking/validating questions."""

    def test_includes_question_text(self) -> None:
        """Instruction includes the current question text."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Business problem?" in instruction
        assert "Question 1 of 3" in instruction

    def test_includes_question_id(self) -> None:
        """Instruction includes the question ID for tool calls."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "q1" in instruction

    def test_includes_validation_criteria(self) -> None:
        """Instruction includes the question's validation criteria."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Describe the problem" in instruction
        assert "Minimum length: 20" in instruction

    def test_includes_store_and_advance_tools(self) -> None:
        """Instruction references the store and advance tool flow."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "store_answer_tool" in instruction
        assert "advance_question_tool" in instruction

    def test_includes_retry_tools(self) -> None:
        """Instruction references the increment and guidance tools."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "increment_attempts_tool" in instruction
        assert "set_guidance_tool" in instruction

    def test_dropdown_question_shows_options(self) -> None:
        """Dropdown questions include their options."""
        state = _base_state(current_question_index=1)
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "High" in instruction
        assert "Medium" in instruction
        assert "Low" in instruction

    def test_optional_question_mentions_skip(self) -> None:
        """Optional questions mention the skip option."""
        state = _base_state(current_question_index=2)
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "OPTIONAL" in instruction
        assert "skip" in instruction.lower()

    def test_required_question_noted(self) -> None:
        """Required questions are marked as required."""
        state = _base_state(current_question_index=0)
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "REQUIRED" in instruction

    def test_retry_includes_guidance(self) -> None:
        """On retry attempts, the instruction includes guidance feedback."""
        state = _base_state(
            current_question_attempts=1,
            current_guidance="Please include the affected user group.",
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Please include the affected user group." in instruction
        assert "attempt 2 of 3" in instruction

    def test_final_attempt_accepts_answer(self) -> None:
        """On the final attempt, instruction says to accept the answer."""
        state = _base_state(
            current_question_attempts=2,
            current_guidance="Need more detail.",
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "FINAL" in instruction
        assert "accepting" in instruction.lower() or "accept" in instruction.lower()

    def test_includes_next_question(self) -> None:
        """Instruction includes the next question for transitions."""
        state = _base_state(current_question_index=0)
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "NEXT QUESTION" in instruction
        assert "Priority level?" in instruction

    def test_last_question_notes_review(self) -> None:
        """When on the last question, instruction notes review phase."""
        state = _base_state(current_question_index=2)
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "LAST question" in instruction

    def test_includes_prior_answers(self) -> None:
        """Instruction includes previously answered questions for context."""
        state = _base_state(
            current_question_index=1,
            answers={
                "q1": {
                    "response": "Checkout conversion dropping.",
                    "validated": True,
                    "skipped": False,
                    "attempts": 1,
                },
            },
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Checkout conversion dropping" in instruction
        assert "Prior answers" in instruction

    def test_includes_help_request_handling(self) -> None:
        """Instruction includes help request classification."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "HELP REQUEST" in instruction

    def test_includes_skip_request_handling(self) -> None:
        """Instruction includes skip request classification."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "SKIP REQUEST" in instruction
        assert "skip_question_tool" in instruction

    def test_includes_product_name(self) -> None:
        """Instruction includes the product name."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Product Feature Intake" in instruction


# ---------------------------------------------------------------------------
# Phase 2: Review & Submit instruction tests
# ---------------------------------------------------------------------------


class TestReviewPhase:
    """Tests for the instruction when all questions are answered."""

    def test_shows_review_phase(self) -> None:
        """When all questions answered, instruction enters review phase."""
        state = _base_state(
            current_question_index=3,
            total_questions=3,
            answers={
                "q1": {"response": "Problem A", "validated": True, "skipped": False},
                "q2": {"response": "High", "validated": True, "skipped": False},
                "q3": {"response": "WCAG AA", "validated": True, "skipped": False},
            },
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Review & Submit" in instruction

    def test_includes_all_answers(self) -> None:
        """Review instruction includes all question answers."""
        state = _base_state(
            current_question_index=3,
            total_questions=3,
            answers={
                "q1": {"response": "Problem A", "validated": True, "skipped": False},
                "q2": {"response": "High", "validated": True, "skipped": False},
                "q3": {"response": "WCAG AA", "validated": True, "skipped": False},
            },
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Problem A" in instruction
        assert "High" in instruction
        assert "WCAG AA" in instruction

    def test_includes_question_text(self) -> None:
        """Review instruction includes question text for context."""
        state = _base_state(
            current_question_index=3,
            total_questions=3,
            answers={
                "q1": {"response": "Problem A", "validated": True, "skipped": False},
                "q2": {"response": "High", "validated": True, "skipped": False},
                "q3": {"response": "WCAG AA", "validated": True, "skipped": False},
            },
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Business problem?" in instruction
        assert "Priority level?" in instruction
        assert "Accessibility needs?" in instruction

    def test_references_submission_tools(self) -> None:
        """Review instruction references aggregate and submit tools."""
        state = _base_state(
            current_question_index=3,
            total_questions=3,
            answers={
                "q1": {"response": "A", "validated": True, "skipped": False},
                "q2": {"response": "B", "validated": True, "skipped": False},
                "q3": {"response": "C", "validated": True, "skipped": False},
            },
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "aggregate_fields_tool" in instruction
        assert "submit_intake_tool" in instruction

    def test_skipped_with_default_shown(self) -> None:
        """Skipped questions with default values show the default."""
        state = _base_state(
            current_question_index=3,
            total_questions=3,
            answers={
                "q1": {"response": "Problem A", "validated": True, "skipped": False},
                "q2": {"response": "High", "validated": True, "skipped": False},
                "q3": {
                    "response": "None specified",
                    "validated": True,
                    "skipped": True,
                },
            },
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "None specified" in instruction
        assert "default" in instruction.lower()

    def test_skipped_with_none_shows_skipped(self) -> None:
        """Skipped questions with None response show 'Skipped'."""
        state = _base_state(
            current_question_index=3,
            total_questions=3,
            answers={
                "q1": {"response": "Problem A", "validated": True, "skipped": False},
                "q2": {"response": "High", "validated": True, "skipped": False},
                "q3": {"response": None, "validated": True, "skipped": True},
            },
        )
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "Skipped" in instruction


# ---------------------------------------------------------------------------
# Phase 3: Submitted instruction tests
# ---------------------------------------------------------------------------


class TestSubmittedPhase:
    """Tests for the instruction when the intake is already submitted."""

    def test_notes_submission(self) -> None:
        """When status is submitted, instruction notes it."""
        state = _base_state(status="submitted")
        ctx = _mock_context(state)

        instruction = _build_intake_instruction(ctx)

        assert "submitted" in instruction.lower()
