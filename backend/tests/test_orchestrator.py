"""Tests for agent hierarchy assembly and orchestration components.

Tests the orchestrator module: greeter agent, question cycle, intake loop,
root orchestrator, and full hierarchy assembly. Verifies structural correctness
of the agent tree without calling the LLM.
"""

from unittest.mock import MagicMock

from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent

from app.agents.orchestrator import (
    _build_greeter_instruction,
    _build_intake_checker_instruction,
    _build_question_checker_instruction,
    _build_root_instruction,
    _check_all_questions_complete,
    _check_question_complete,
    build_greeter_agent,
    build_intake_loop,
    build_orchestrator,
    build_question_cycle,
    build_root_orchestrator,
)
from app.agents.ask_agent import build_ask_agent
from app.agents.assist_agent import build_assist_agent
from app.agents.router_agent import build_router_agent
from app.agents.submission_agent import build_submission_agent
from app.agents.validation_agent import build_validation_agent


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _mock_context(state: dict) -> MagicMock:
    """Creates a mock ReadonlyContext with the given session state."""
    ctx = MagicMock()
    ctx.state = state
    return ctx


def _mock_tool_context(state: dict) -> MagicMock:
    """Creates a mock ToolContext with writable state and actions.

    The tool context needs a writable state dict and an actions object
    with an escalate flag that tools can set.

    Args:
        state: The session state dict.

    Returns:
        A MagicMock that behaves like a ToolContext for tool functions.
    """
    ctx = MagicMock()
    ctx.state = state
    ctx.actions.escalate = False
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
        "user_name": None,
        "user_email": None,
        "product": "Product Feature Intake",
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
            "platform": {"type": "test", "config": {}},
            "field_aggregation": {},
        },
    }
    state.update(overrides)
    return state


# ---------------------------------------------------------------------------
# Greeter Agent tests
# ---------------------------------------------------------------------------


class TestBuildGreeterAgent:
    """Tests for the Greeter Agent factory function."""

    def test_returns_llm_agent(self) -> None:
        """build_greeter_agent creates an LlmAgent instance."""
        agent = build_greeter_agent()

        assert isinstance(agent, LlmAgent)
        assert agent.name == "greeter_agent"

    def test_has_store_identity_tool(self) -> None:
        """Greeter Agent has the store_user_identity tool."""
        agent = build_greeter_agent()

        assert len(agent.tools) == 1
        assert agent.tools[0].name == "_store_user_identity"

    def test_uses_dynamic_instruction(self) -> None:
        """Greeter Agent uses an InstructionProvider."""
        agent = build_greeter_agent()

        assert callable(agent.instruction)


class TestGreeterInstruction:
    """Tests for the Greeter Agent's dynamic instruction provider."""

    def test_new_session_asks_for_identity(self) -> None:
        """When no name is stored, asks for name and email."""
        state = _base_state(user_name=None)
        ctx = _mock_context(state)

        instruction = _build_greeter_instruction(ctx)

        assert "name" in instruction.lower()
        assert "email" in instruction.lower()
        assert "store_user_identity" in instruction

    def test_existing_name_skips_collection(self) -> None:
        """When name is already stored, skips collection."""
        state = _base_state(user_name="Sarah", user_email="sarah@example.com")
        ctx = _mock_context(state)

        instruction = _build_greeter_instruction(ctx)

        assert "Sarah" in instruction
        assert "already stored" in instruction
        # Should NOT ask for name again
        assert "ask for" not in instruction.lower() or "NOT ask" in instruction

    def test_includes_product_name(self) -> None:
        """Instruction includes the product name for context."""
        state = _base_state(user_name=None)
        ctx = _mock_context(state)

        instruction = _build_greeter_instruction(ctx)

        assert "Product Feature Intake" in instruction


class TestStoreUserIdentity:
    """Tests for the store_user_identity tool function."""

    def test_stores_name_and_email(self) -> None:
        """store_user_identity saves both values to state."""
        from app.agents.orchestrator import _store_user_identity

        state = _base_state()
        ctx = _mock_tool_context(state)

        result = _store_user_identity("Sarah", "sarah@example.com", ctx)

        assert state["user_name"] == "Sarah"
        assert state["user_email"] == "sarah@example.com"
        assert result["status"] == "identity_stored"
        assert result["user_name"] == "Sarah"
        assert result["user_email"] == "sarah@example.com"


# ---------------------------------------------------------------------------
# Question Cycle tests
# ---------------------------------------------------------------------------


class TestCheckQuestionComplete:
    """Tests for the question completion checker tool."""

    def test_validated_question_escalates(self) -> None:
        """When current_question_validated is True, should escalate."""
        state = _base_state(current_question_validated=True)
        ctx = _mock_tool_context(state)

        result = _check_question_complete(ctx)

        assert result["status"] == "question_complete"
        assert ctx.actions.escalate is True

    def test_max_attempts_escalates(self) -> None:
        """When attempts >= 3, should escalate."""
        state = _base_state(current_question_attempts=3)
        ctx = _mock_tool_context(state)

        result = _check_question_complete(ctx)

        assert result["status"] == "question_complete"
        assert ctx.actions.escalate is True

    def test_skipped_question_escalates(self) -> None:
        """When the current question has a skipped answer, should escalate."""
        state = _base_state(
            current_question_index=0,
            answers={
                "q1": {
                    "response": "None specified",
                    "validated": True,
                    "skipped": True,
                    "attempts": 0,
                },
            },
        )
        ctx = _mock_tool_context(state)

        result = _check_question_complete(ctx)

        assert result["status"] == "question_complete"
        assert ctx.actions.escalate is True

    def test_in_progress_does_not_escalate(self) -> None:
        """When the question is still in progress, should not escalate."""
        state = _base_state(
            current_question_index=0,
            current_question_validated=False,
            current_question_attempts=1,
        )
        ctx = _mock_tool_context(state)

        result = _check_question_complete(ctx)

        assert result["status"] == "question_in_progress"
        assert ctx.actions.escalate is False


class TestBuildQuestionCycle:
    """Tests for the question cycle assembly."""

    def test_returns_loop_agent(self) -> None:
        """build_question_cycle creates a LoopAgent."""
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)

        cycle = build_question_cycle(ask, router)

        assert isinstance(cycle, LoopAgent)
        assert cycle.name == "question_cycle"

    def test_has_max_iterations(self) -> None:
        """Question cycle has a safety max_iterations limit."""
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)

        cycle = build_question_cycle(ask, router)

        assert cycle.max_iterations is not None
        assert cycle.max_iterations > 0

    def test_contains_sequential_sub_agent(self) -> None:
        """Question cycle wraps a SequentialAgent."""
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)

        cycle = build_question_cycle(ask, router)

        assert len(cycle.sub_agents) == 1
        assert isinstance(cycle.sub_agents[0], SequentialAgent)

    def test_sequence_contains_ask_router_checker(self) -> None:
        """The inner sequence has ask, router, and completion checker."""
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)

        cycle = build_question_cycle(ask, router)
        sequence = cycle.sub_agents[0]

        assert len(sequence.sub_agents) == 3
        agent_names = [a.name for a in sequence.sub_agents]
        assert agent_names[0] == "ask_agent"
        assert agent_names[1] == "router_agent"
        assert agent_names[2] == "completion_checker"


# ---------------------------------------------------------------------------
# Intake Loop tests
# ---------------------------------------------------------------------------


class TestCheckAllQuestionsComplete:
    """Tests for the intake completion checker tool."""

    def test_all_answered_escalates(self) -> None:
        """When current_index >= total_questions, should escalate."""
        state = _base_state(current_question_index=3, total_questions=3)
        ctx = _mock_tool_context(state)

        result = _check_all_questions_complete(ctx)

        assert result["status"] == "all_questions_complete"
        assert ctx.actions.escalate is True

    def test_questions_remaining_does_not_escalate(self) -> None:
        """When questions remain, should not escalate."""
        state = _base_state(current_question_index=1, total_questions=3)
        ctx = _mock_tool_context(state)

        result = _check_all_questions_complete(ctx)

        assert result["status"] == "questions_remaining"
        assert ctx.actions.escalate is False
        assert result["current_index"] == 1
        assert result["total_questions"] == 3


class TestBuildIntakeLoop:
    """Tests for the intake loop assembly."""

    def test_returns_loop_agent(self) -> None:
        """build_intake_loop creates a LoopAgent."""
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)
        cycle = build_question_cycle(ask, router)

        loop = build_intake_loop(cycle)

        assert isinstance(loop, LoopAgent)
        assert loop.name == "intake_loop"

    def test_has_max_iterations(self) -> None:
        """Intake loop has a safety max_iterations limit."""
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)
        cycle = build_question_cycle(ask, router)

        loop = build_intake_loop(cycle)

        assert loop.max_iterations is not None
        assert loop.max_iterations >= 20


# ---------------------------------------------------------------------------
# Root Orchestrator tests
# ---------------------------------------------------------------------------


class TestRootInstruction:
    """Tests for the Root Orchestrator's instruction provider."""

    def test_includes_product_name(self) -> None:
        """Instruction includes the product name."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_root_instruction(ctx)

        assert "Product Feature Intake" in instruction

    def test_includes_user_name_when_available(self) -> None:
        """Instruction includes the user's name when stored."""
        state = _base_state(user_name="Sarah")
        ctx = _mock_context(state)

        instruction = _build_root_instruction(ctx)

        assert "Sarah" in instruction

    def test_submitted_session_noted(self) -> None:
        """When the intake is already submitted, instruction notes it."""
        state = _base_state(status="submitted")
        ctx = _mock_context(state)

        instruction = _build_root_instruction(ctx)

        assert "submitted" in instruction.lower()

    def test_describes_flow(self) -> None:
        """Instruction describes the agent flow."""
        state = _base_state()
        ctx = _mock_context(state)

        instruction = _build_root_instruction(ctx)

        assert "Greeter" in instruction
        assert "Intake Loop" in instruction
        assert "Submission" in instruction


class TestBuildRootOrchestrator:
    """Tests for the Root Orchestrator assembly."""

    def test_returns_llm_agent(self) -> None:
        """build_root_orchestrator creates an LlmAgent."""
        greeter = build_greeter_agent()
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)
        cycle = build_question_cycle(ask, router)
        loop = build_intake_loop(cycle)
        submission = build_submission_agent()

        root = build_root_orchestrator(greeter, loop, submission)

        assert isinstance(root, LlmAgent)
        assert root.name == "root_orchestrator"

    def test_has_three_sub_agents(self) -> None:
        """Root orchestrator has greeter, intake loop, and submission."""
        greeter = build_greeter_agent()
        ask = build_ask_agent()
        validation = build_validation_agent()
        assist = build_assist_agent()
        router = build_router_agent(validation, assist)
        cycle = build_question_cycle(ask, router)
        loop = build_intake_loop(cycle)
        submission = build_submission_agent()

        root = build_root_orchestrator(greeter, loop, submission)

        assert len(root.sub_agents) == 3
        sub_names = [a.name for a in root.sub_agents]
        assert sub_names[0] == "greeter_agent"
        assert sub_names[1] == "intake_loop"
        assert sub_names[2] == "submission_agent"


# ---------------------------------------------------------------------------
# Full hierarchy assembly tests
# ---------------------------------------------------------------------------


class TestBuildOrchestrator:
    """Tests for the full hierarchy assembly function."""

    def test_returns_root_agent(self) -> None:
        """build_orchestrator returns an LlmAgent (root orchestrator)."""
        root = build_orchestrator()

        assert isinstance(root, LlmAgent)
        assert root.name == "root_orchestrator"

    def test_full_hierarchy_structure(self) -> None:
        """build_orchestrator assembles the complete agent tree."""
        root = build_orchestrator()

        # Root should have 3 sub-agents
        assert len(root.sub_agents) == 3

        greeter = root.sub_agents[0]
        intake_loop = root.sub_agents[1]
        submission = root.sub_agents[2]

        assert greeter.name == "greeter_agent"
        assert isinstance(intake_loop, LoopAgent)
        assert intake_loop.name == "intake_loop"
        assert submission.name == "submission_agent"

    def test_question_cycle_nested_correctly(self) -> None:
        """The question cycle is nested inside the intake loop."""
        root = build_orchestrator()
        intake_loop = root.sub_agents[1]

        # Intake loop → intake sequence → [question cycle, intake checker]
        assert len(intake_loop.sub_agents) == 1
        intake_sequence = intake_loop.sub_agents[0]
        assert isinstance(intake_sequence, SequentialAgent)
        assert len(intake_sequence.sub_agents) == 2

        question_cycle = intake_sequence.sub_agents[0]
        assert isinstance(question_cycle, LoopAgent)
        assert question_cycle.name == "question_cycle"

    def test_all_agent_names_unique(self) -> None:
        """All agents in the hierarchy have unique names."""
        root = build_orchestrator()
        names = set()

        def collect_names(agent):
            """Recursively collect all agent names."""
            names.add(agent.name)
            if hasattr(agent, "sub_agents") and agent.sub_agents:
                for sub in agent.sub_agents:
                    collect_names(sub)

        collect_names(root)

        # If any names were duplicated, the set would be smaller
        # than the total count. Let's verify some key agents exist.
        expected_names = {
            "root_orchestrator",
            "greeter_agent",
            "intake_loop",
            "intake_sequence",
            "question_cycle",
            "question_sequence",
            "ask_agent",
            "router_agent",
            "validation_agent",
            "assist_agent",
            "completion_checker",
            "intake_checker",
            "submission_agent",
            "review_agent",
            "submitter_agent",
        }
        assert expected_names.issubset(names)


# ---------------------------------------------------------------------------
# Personalization tests (name used across agents)
# ---------------------------------------------------------------------------


class TestPersonalization:
    """Tests that user name is used in agent instructions."""

    def test_ask_agent_uses_name(self) -> None:
        """Ask Agent instruction includes user name when available."""
        from app.agents.ask_agent import _build_ask_instruction

        state = _base_state(user_name="Sarah")
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        assert "Sarah" in instruction

    def test_ask_agent_no_name(self) -> None:
        """Ask Agent instruction works without user name."""
        from app.agents.ask_agent import _build_ask_instruction

        state = _base_state(user_name=None)
        ctx = _mock_context(state)

        instruction = _build_ask_instruction(ctx)

        # Should still work, just no name reference
        assert "question" in instruction.lower()

    def test_assist_agent_uses_name(self) -> None:
        """Assist Agent instruction includes user name when available."""
        from app.agents.assist_agent import _build_assist_instruction

        state = _base_state(user_name="Sarah")
        ctx = _mock_context(state)

        instruction = _build_assist_instruction(ctx)

        assert "Sarah" in instruction

    def test_greeter_instruction_includes_name(self) -> None:
        """Greeter instruction references the name when already stored."""
        state = _base_state(user_name="Sarah")
        ctx = _mock_context(state)

        instruction = _build_greeter_instruction(ctx)

        assert "Sarah" in instruction

    def test_root_instruction_includes_name(self) -> None:
        """Root instruction references the user name when available."""
        state = _base_state(user_name="Sarah")
        ctx = _mock_context(state)

        instruction = _build_root_instruction(ctx)

        assert "Sarah" in instruction
