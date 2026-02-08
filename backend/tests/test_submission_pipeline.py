"""Tests for the submission agent pipeline.

Tests the submission agent assembly, tool wrappers, review agent
instruction, and submitter agent instruction. Uses mock contexts
to verify structural correctness without calling the LLM.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from google.adk.agents import LlmAgent, SequentialAgent

from app.agents.submission_agent import (
    _aggregate_fields_tool,
    _build_review_instruction,
    _build_submitter_instruction,
    _submit_intake_tool,
    build_submission_agent,
)
from app.adapters.base import SubmissionResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mock_context(state: dict) -> MagicMock:
    """Creates a mock ReadonlyContext."""
    ctx = MagicMock()
    ctx.state = state
    return ctx


def _mock_tool_context(state: dict) -> MagicMock:
    """Creates a mock ToolContext with writable state."""
    ctx = MagicMock()
    ctx.state = state
    return ctx


def _base_state(**overrides) -> dict:
    """Returns a session state with answers ready for submission."""
    state = {
        "current_question_index": 2,
        "total_questions": 2,
        "user_name": "Sarah",
        "user_email": "sarah@example.com",
        "answers": {
            "q1": {
                "response": "Checkout conversion dropping.",
                "validated": True,
                "skipped": False,
                "attempts": 1,
            },
            "q2": {
                "response": "Need payment gateway.",
                "validated": True,
                "skipped": False,
                "attempts": 1,
            },
        },
        "config": {
            "questions": [
                {
                    "id": "q1",
                    "text": "Business problem?",
                    "type": "text",
                    "required": True,
                    "platform_field": "description",
                    "criteria": {"guideline": "Describe the problem."},
                },
                {
                    "id": "q2",
                    "text": "Technical requirements?",
                    "type": "text",
                    "required": True,
                    "platform_field": "tech_requirements",
                    "criteria": {"guideline": "Describe requirements."},
                },
            ],
            "platform": {"type": "test", "config": {}},
            "field_aggregation": {},
        },
    }
    state.update(overrides)
    return state


# ---------------------------------------------------------------------------
# Build tests
# ---------------------------------------------------------------------------


class TestBuildSubmissionAgent:
    """Tests for the submission agent factory function."""

    def test_returns_sequential_agent(self) -> None:
        """build_submission_agent creates a SequentialAgent."""
        agent = build_submission_agent()

        assert isinstance(agent, SequentialAgent)
        assert agent.name == "submission_agent"

    def test_has_two_sub_agents(self) -> None:
        """Submission agent has review and submitter sub-agents."""
        agent = build_submission_agent()

        assert len(agent.sub_agents) == 2
        names = [a.name for a in agent.sub_agents]
        assert names[0] == "review_agent"
        assert names[1] == "submitter_agent"

    def test_submitter_has_tools(self) -> None:
        """Submitter agent has aggregation and submit tools."""
        agent = build_submission_agent()
        submitter = agent.sub_agents[1]

        assert len(submitter.tools) == 2
        tool_names = [t.name for t in submitter.tools]
        assert "_aggregate_fields_tool" in tool_names
        assert "_submit_intake_tool" in tool_names


# ---------------------------------------------------------------------------
# Tool wrapper tests
# ---------------------------------------------------------------------------


class TestAggregateFieldsTool:
    """Tests for the aggregation tool wrapper."""

    def test_aggregates_and_stores_payload(self) -> None:
        """Wrapper aggregates fields and stores payload in state."""
        state = _base_state()
        ctx = _mock_tool_context(state)

        result = _aggregate_fields_tool(ctx)

        assert result["status"] == "aggregated"
        assert "payload" in result
        assert "submission_payload" in state
        assert state["submission_payload"]["description"] == "Checkout conversion dropping."


class TestSubmitIntakeTool:
    """Tests for the submit tool wrapper."""

    @pytest.mark.asyncio
    async def test_successful_submission(self) -> None:
        """Wrapper submits and updates session status on success."""
        state = _base_state()
        ctx = _mock_tool_context(state)

        mock_result = SubmissionResult(
            success=True,
            ticket_id="TEST-42",
            ticket_url="https://test.example.com/TEST-42",
        )
        mock_adapter = AsyncMock()
        mock_adapter.submit.return_value = mock_result

        with patch(
            "app.agents.tools.submit_tool.get_adapter",
            return_value=mock_adapter,
        ):
            result = await _submit_intake_tool(ctx)

        assert result["status"] == "submitted"
        assert result["ticket_id"] == "TEST-42"
        assert state["status"] == "submitted"

    @pytest.mark.asyncio
    async def test_failed_submission(self) -> None:
        """Wrapper returns error and does not update status on failure."""
        state = _base_state()
        ctx = _mock_tool_context(state)

        mock_result = SubmissionResult(
            success=False,
            ticket_id=None,
            ticket_url=None,
            error="Connection refused",
        )
        mock_adapter = AsyncMock()
        mock_adapter.submit.return_value = mock_result

        with patch(
            "app.agents.tools.submit_tool.get_adapter",
            return_value=mock_adapter,
        ):
            result = await _submit_intake_tool(ctx)

        assert result["status"] == "error"
        assert state.get("status") != "submitted"


# ---------------------------------------------------------------------------
# Instruction tests
# ---------------------------------------------------------------------------


class TestReviewInstruction:
    """Tests for the Review Agent instruction provider."""

    def test_includes_all_answers(self) -> None:
        """Review instruction includes all question answers."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_review_instruction(ctx)

        assert "Checkout conversion dropping" in instruction
        assert "Need payment gateway" in instruction

    def test_includes_question_text(self) -> None:
        """Review instruction includes question text for context."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_review_instruction(ctx)

        assert "Business problem?" in instruction
        assert "Technical requirements?" in instruction

    def test_includes_user_name(self) -> None:
        """Review instruction includes the user's name."""
        state = _base_state(user_name="Sarah")
        ctx = _mock_context(state)

        instruction = _build_review_instruction(ctx)

        assert "Sarah" in instruction

    def test_skipped_with_default_shown(self) -> None:
        """Skipped questions with default values show the default."""
        state = _base_state()
        state["answers"]["q2"]["skipped"] = True
        state["answers"]["q2"]["response"] = "None specified"
        ctx = _mock_context(state)

        instruction = _build_review_instruction(ctx)

        assert "None specified" in instruction
        assert "skipped" in instruction.lower()

    def test_skipped_with_none_shows_skipped(self) -> None:
        """Skipped questions with None response show 'Skipped'."""
        state = _base_state()
        state["answers"]["q2"]["skipped"] = True
        state["answers"]["q2"]["response"] = None
        ctx = _mock_context(state)

        instruction = _build_review_instruction(ctx)

        assert "Skipped" in instruction


class TestSubmitterInstruction:
    """Tests for the Submitter Agent instruction provider."""

    def test_describes_submission_flow(self) -> None:
        """Submitter instruction describes the tool calling flow."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_submitter_instruction(ctx)

        assert "aggregate_fields_tool" in instruction
        assert "submit_intake_tool" in instruction

    def test_includes_user_name(self) -> None:
        """Submitter instruction includes the user's name."""
        state = _base_state(user_name="Sarah")
        ctx = _mock_context(state)

        instruction = _build_submitter_instruction(ctx)

        assert "Sarah" in instruction
