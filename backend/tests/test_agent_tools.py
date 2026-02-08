"""Tests for agent tools: state management, skip, aggregation, and submission.

Covers state_tools (store_answer, advance_question, increment_attempts,
set_guidance), skip_tool (skip_question), aggregation_tool (aggregate_fields,
get_question_by_id), and submit_tool (submit_intake).
"""

from unittest.mock import AsyncMock, patch

import pytest

from app.agents.tools.aggregation_tool import aggregate_fields, get_question_by_id
from app.agents.tools.skip_tool import skip_question
from app.agents.tools.state_tools import (
    advance_question,
    increment_attempts,
    set_guidance,
    store_answer,
)
from app.agents.tools.submit_tool import submit_intake
from app.adapters.base import SubmissionResult


# ---------------------------------------------------------------------------
# Fixtures — reusable test state
# ---------------------------------------------------------------------------


def _base_state(**overrides) -> dict:
    """Returns a minimal valid session state dict with optional overrides."""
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
                    "platform_field": "description",
                    "criteria": {"guideline": "Describe requirements."},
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
            "platform": {
                "type": "test",
                "config": {},
            },
            "field_aggregation": {
                "description": {
                    "separator": "\n\n---\n\n",
                    "template": "## Business Problem\n{q1}\n\n## Technical Requirements\n{q2}",
                }
            },
        },
    }
    state.update(overrides)
    return state


# ---------------------------------------------------------------------------
# state_tools tests
# ---------------------------------------------------------------------------


class TestStoreAnswer:
    """Tests for the store_answer function."""

    def test_stores_answer_correctly(self) -> None:
        """store_answer creates the correct answer entry in state."""
        state = _base_state(current_question_attempts=2)

        result = store_answer(state, "q1", "The problem is X.", True)

        assert state["answers"]["q1"]["response"] == "The problem is X."
        assert state["answers"]["q1"]["validated"] is True
        assert state["answers"]["q1"]["skipped"] is False
        assert state["answers"]["q1"]["attempts"] == 2
        assert result["status"] == "answer_stored"
        assert result["question_id"] == "q1"

    def test_creates_answers_dict_if_missing(self) -> None:
        """store_answer initializes the answers dict if it doesn't exist."""
        state = _base_state()
        del state["answers"]

        store_answer(state, "q1", "Answer.", True)

        assert "answers" in state
        assert "q1" in state["answers"]

    def test_stores_unvalidated_answer(self) -> None:
        """store_answer can store an answer that didn't pass validation."""
        state = _base_state(current_question_attempts=3)

        store_answer(state, "q1", "Weak answer.", False)

        assert state["answers"]["q1"]["validated"] is False
        assert state["answers"]["q1"]["attempts"] == 3


class TestAdvanceQuestion:
    """Tests for the advance_question function."""

    def test_increments_index(self) -> None:
        """advance_question moves to the next question index."""
        state = _base_state(current_question_index=1)

        result = advance_question(state)

        assert state["current_question_index"] == 2
        assert result["new_index"] == 2

    def test_resets_tracking_fields(self) -> None:
        """advance_question resets validated, attempts, and guidance."""
        state = _base_state(
            current_question_index=0,
            current_question_validated=True,
            current_question_attempts=2,
            current_guidance="Try again with more detail.",
        )

        advance_question(state)

        assert state["current_question_validated"] is False
        assert state["current_question_attempts"] == 0
        assert state["current_guidance"] is None


class TestIncrementAttempts:
    """Tests for the increment_attempts function."""

    def test_increments_counter(self) -> None:
        """increment_attempts increases attempt count by 1."""
        state = _base_state(current_question_attempts=1)

        result = increment_attempts(state)

        assert state["current_question_attempts"] == 2
        assert result["current_attempts"] == 2
        assert result["max_attempts"] == 3

    def test_starts_from_zero(self) -> None:
        """increment_attempts works when starting from 0."""
        state = _base_state(current_question_attempts=0)

        increment_attempts(state)

        assert state["current_question_attempts"] == 1


class TestSetGuidance:
    """Tests for the set_guidance function."""

    def test_sets_guidance_text(self) -> None:
        """set_guidance stores the feedback string in state."""
        state = _base_state()

        result = set_guidance(state, "Please include the affected user group.")

        assert state["current_guidance"] == "Please include the affected user group."
        assert result["status"] == "guidance_set"
        assert result["guidance"] == "Please include the affected user group."


# ---------------------------------------------------------------------------
# skip_tool tests
# ---------------------------------------------------------------------------


class TestSkipQuestion:
    """Tests for the skip_question function."""

    def test_skip_optional_with_default(self) -> None:
        """Skipping an optional question stores the skip_default value."""
        state = _base_state(current_question_index=2)

        result = skip_question(state)

        assert result["status"] == "skipped"
        assert result["question_id"] == "q3"
        assert state["answers"]["q3"]["response"] == "None specified"
        assert state["answers"]["q3"]["skipped"] is True
        assert state["answers"]["q3"]["validated"] is True
        assert state["current_question_index"] == 3

    def test_skip_optional_with_null_default(self) -> None:
        """Skipping a question with null skip_default stores None response."""
        state = _base_state(current_question_index=2)
        # Override skip_default to None
        state["config"]["questions"][2]["skip_default"] = None

        result = skip_question(state)

        assert result["status"] == "skipped"
        assert state["answers"]["q3"]["response"] is None

    def test_skip_required_returns_error(self) -> None:
        """Attempting to skip a required question returns an error."""
        state = _base_state(current_question_index=0)

        result = skip_question(state)

        assert "error" in result
        assert result["error"] == "Cannot skip a required question."
        # State should not be modified
        assert state["current_question_index"] == 0
        assert "q1" not in state["answers"]

    def test_skip_past_end_returns_error(self) -> None:
        """Skipping when past the last question returns an error."""
        state = _base_state(current_question_index=5)

        result = skip_question(state)

        assert "error" in result


# ---------------------------------------------------------------------------
# aggregation_tool tests
# ---------------------------------------------------------------------------


class TestGetQuestionById:
    """Tests for the get_question_by_id helper."""

    def test_finds_existing_question(self) -> None:
        """Returns the question config for a matching ID."""
        config = _base_state()["config"]

        question = get_question_by_id(config, "q2")

        assert question is not None
        assert question["id"] == "q2"
        assert question["platform_field"] == "description"

    def test_returns_none_for_missing_id(self) -> None:
        """Returns None when no question matches the ID."""
        config = _base_state()["config"]

        question = get_question_by_id(config, "q99")

        assert question is None


class TestAggregateFields:
    """Tests for the aggregate_fields function."""

    def test_single_field_mapping(self) -> None:
        """Single answer maps to its platform field correctly."""
        state = _base_state()
        state["answers"] = {
            "q3": {
                "response": "WCAG AA compliance needed",
                "validated": True,
                "skipped": False,
                "attempts": 1,
            },
        }
        # Remove field_aggregation to test simple case
        state["config"]["field_aggregation"] = {}

        payload = aggregate_fields(state)

        assert payload["custom_field_10045"] == "WCAG AA compliance needed"

    def test_two_questions_same_field_with_template(self) -> None:
        """Two answers mapping to the same field use the aggregation template."""
        state = _base_state()
        state["answers"] = {
            "q1": {
                "response": "Checkout conversion is dropping.",
                "validated": True,
                "skipped": False,
                "attempts": 1,
            },
            "q2": {
                "response": "Need payment gateway integration.",
                "validated": True,
                "skipped": False,
                "attempts": 1,
            },
        }

        payload = aggregate_fields(state)

        # Template should be applied: "## Business Problem\n{q1}\n\n## Technical Requirements\n{q2}"
        assert "## Business Problem" in payload["description"]
        assert "Checkout conversion is dropping." in payload["description"]
        assert "## Technical Requirements" in payload["description"]
        assert "Need payment gateway integration." in payload["description"]

    def test_skipped_with_null_response_omitted(self) -> None:
        """Skipped question with None response is omitted from payload."""
        state = _base_state()
        state["answers"] = {
            "q3": {
                "response": None,
                "validated": True,
                "skipped": True,
                "attempts": 0,
            },
        }
        state["config"]["field_aggregation"] = {}

        payload = aggregate_fields(state)

        assert "custom_field_10045" not in payload

    def test_skipped_with_default_value_included(self) -> None:
        """Skipped question with a default value IS included in payload."""
        state = _base_state()
        state["answers"] = {
            "q3": {
                "response": "None specified",
                "validated": True,
                "skipped": True,
                "attempts": 0,
            },
        }
        state["config"]["field_aggregation"] = {}

        payload = aggregate_fields(state)

        assert payload["custom_field_10045"] == "None specified"

    def test_template_placeholder_replacement(self) -> None:
        """Field aggregation template replaces {question_id} placeholders."""
        state = _base_state()
        state["answers"] = {
            "q1": {"response": "Problem A", "validated": True, "skipped": False, "attempts": 1},
            "q2": {"response": "Requirement B", "validated": True, "skipped": False, "attempts": 1},
        }

        payload = aggregate_fields(state)

        # Verify placeholders are replaced with actual responses
        assert "{q1}" not in payload["description"]
        assert "{q2}" not in payload["description"]
        assert "Problem A" in payload["description"]
        assert "Requirement B" in payload["description"]


# ---------------------------------------------------------------------------
# submit_tool tests
# ---------------------------------------------------------------------------


class TestSubmitIntake:
    """Tests for the submit_intake function."""

    @pytest.mark.asyncio
    async def test_successful_submission(self) -> None:
        """submit_intake updates state and returns success on successful submit."""
        state = _base_state()
        state["answers"] = {
            "q1": {"response": "Problem.", "validated": True, "skipped": False, "attempts": 1},
        }
        state["config"]["field_aggregation"] = {}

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
            result = await submit_intake(state)

        assert result["status"] == "submitted"
        assert result["ticket_id"] == "TEST-42"
        assert result["ticket_url"] == "https://test.example.com/TEST-42"
        assert state["ticket_id"] == "TEST-42"
        assert state["ticket_url"] == "https://test.example.com/TEST-42"

    @pytest.mark.asyncio
    async def test_failed_submission(self) -> None:
        """submit_intake returns error result on adapter failure."""
        state = _base_state()
        state["answers"] = {
            "q1": {"response": "Problem.", "validated": True, "skipped": False, "attempts": 1},
        }
        state["config"]["field_aggregation"] = {}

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
            result = await submit_intake(state)

        assert result["status"] == "error"
        assert result["error"] == "Connection refused"
        # State should NOT have ticket details
        assert "ticket_id" not in state or state.get("ticket_id") is None

    @pytest.mark.asyncio
    async def test_calls_correct_adapter(self) -> None:
        """submit_intake dispatches to the adapter matching the config platform type."""
        state = _base_state()
        state["answers"] = {
            "q1": {"response": "X", "validated": True, "skipped": False, "attempts": 1},
        }
        state["config"]["platform"]["type"] = "test"
        state["config"]["field_aggregation"] = {}

        mock_result = SubmissionResult(
            success=True, ticket_id="T-1", ticket_url=None
        )
        mock_adapter = AsyncMock()
        mock_adapter.submit.return_value = mock_result

        with patch(
            "app.agents.tools.submit_tool.get_adapter",
            return_value=mock_adapter,
        ) as mock_get:
            await submit_intake(state)

        mock_get.assert_called_once_with("test")
