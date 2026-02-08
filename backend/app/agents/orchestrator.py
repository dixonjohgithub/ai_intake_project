"""Root orchestrator and agent hierarchy assembly for the intake system.

This module builds the complete multi-agent hierarchy that powers the
conversational intake flow. The hierarchy is:

    Root Orchestrator (LlmAgent)
    ├── Greeter Agent (LlmAgent) — collects name/email, greets the user
    ├── Intake Loop (LoopAgent) — iterates over all questions
    │   └── Question Cycle (LoopAgent) — ask → route → validate/assist per question
    │       ├── Ask Agent (LlmAgent) — presents the current question
    │       └── Router Agent (LlmAgent) — classifies user response
    │           ├── Validation Agent (LlmAgent) — evaluates answer quality
    │           └── Assist Agent (LlmAgent) — helps stuck users
    └── Submission Agent (LlmAgent) — aggregates and submits to platform

The build_orchestrator() function is the single entry point used by the
FastAPI chat endpoint. It assembles everything and returns the root agent.
Logging callbacks are always attached — they're no-ops when no AuditLogger
is set for the current request.
"""

from google.adk.agents import LlmAgent, LoopAgent, SequentialAgent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools import FunctionTool

from app.agents.ask_agent import build_ask_agent
from app.agents.assist_agent import build_assist_agent
from app.agents.logging_callbacks import attach_logging_callbacks
from app.agents.model_config import get_model
from app.agents.router_agent import build_router_agent
from app.agents.submission_agent import build_submission_agent
from app.agents.validation_agent import build_validation_agent


# ---------------------------------------------------------------------------
# Greeter Agent — collects name and email before intake questions
# ---------------------------------------------------------------------------


def _store_user_identity(
    user_name: str,
    user_email: str,
    tool_context: "ToolContext",
) -> dict:
    """Stores the user's name and email in session state.

    Called by the Greeter Agent after collecting the user's identity.
    Both values are stored in session state so other agents can use
    the name for personalization throughout the conversation.

    Args:
        user_name: The user's name as they provided it.
        user_email: The user's email address.
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A confirmation dict with the stored name and email.
    """
    tool_context.state["user_name"] = user_name
    tool_context.state["user_email"] = user_email

    return {
        "status": "identity_stored",
        "user_name": user_name,
        "user_email": user_email,
    }


def _build_greeter_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Greeter Agent's instruction from session state.

    If the user's name is already stored (e.g., from a resumed session),
    the greeter skips the collection step.

    Args:
        ctx: The ADK ReadonlyContext providing read-only access to session state.

    Returns:
        A system instruction string for greeting and identity collection.
    """
    state = ctx.state
    user_name = state.get("user_name")
    product = state.get("product", "intake")

    if user_name:
        # Name already collected — just greet and move on
        return (
            f'The user\'s name is "{user_name}" and their identity is already stored. '
            f"Briefly greet them and let them know you'll be helping with the "
            f'"{product}" intake. Keep it to 1-2 sentences. Do NOT ask for their '
            "name or email again."
        )

    instruction_parts = [
        "You are a friendly intake assistant. Before starting the intake questions, "
        "you need to collect the user's name and email address.",
        "",
        "IMPORTANT: Follow this exact flow:",
        "1. Introduce yourself warmly and explain you'll be helping with their intake",
        "2. Ask for their name and email address",
        "3. Once you have BOTH their name and email, call the store_user_identity tool",
        '4. After storing, greet them by name (e.g., "Hello Sarah! Great to have you.")',
        "5. Let them know you're about to start the intake questions",
        "",
        "Keep it conversational and brief. Don't be overly formal.",
        "If the user provides both name and email in one message, great — store immediately.",
        "If they only provide one, ask for the other before storing.",
        "",
        f'This intake is for: "{product}"',
    ]

    return "\n".join(instruction_parts)


def build_greeter_agent() -> LlmAgent:
    """Creates the Greeter Agent that collects user identity before intake.

    The Greeter Agent asks for the user's name and email, stores them
    in session state, then greets the user by name. This runs once at
    the beginning of a new session before any intake questions.

    If the session already has a name stored (e.g., resumed session),
    the greeter just says hello and moves on.

    State mutations (via store_user_identity tool):
        - state["user_name"] — the user's name
        - state["user_email"] — the user's email address

    Returns:
        An LlmAgent configured to collect user identity.
    """
    return LlmAgent(
        name="greeter_agent",
        model=get_model(),
        description=(
            "Collects the user's name and email address at the start of "
            "the intake session, then greets them by name."
        ),
        instruction=_build_greeter_instruction,
        tools=[
            FunctionTool(func=_store_user_identity),
        ],
    )


# ---------------------------------------------------------------------------
# Question Cycle — inner loop for a single question
# ---------------------------------------------------------------------------


def _check_question_complete(tool_context: "ToolContext") -> dict:
    """Checks if the current question is complete and should exit the loop.

    The question cycle loop calls this after each ask→route→validate
    iteration. A question is complete when any of these conditions is true:

    1. The answer was validated (current_question_validated == True)
    2. Max attempts reached (current_question_attempts >= 3)
    3. The question was skipped (answer exists with skipped == True)

    If complete, sets escalate=True to break out of the LoopAgent.

    Args:
        tool_context: Injected by ADK — provides access to session state
            and event actions.

    Returns:
        A status dict indicating whether the question is complete.
    """
    state = tool_context.state
    current_index = state.get("current_question_index", 0)
    validated = state.get("current_question_validated", False)
    attempts = state.get("current_question_attempts", 0)
    answers = state.get("answers", {})
    config = state.get("config", {})
    questions = config.get("questions", [])

    # Check if the question was answered (validated or max attempts)
    is_complete = False

    if validated:
        is_complete = True

    if attempts >= 3:
        is_complete = True

    # Check if the question was skipped — look for a skipped answer
    # at the current question's ID
    if current_index < len(questions):
        question_id = questions[current_index].get("id", "")
        answer = answers.get(question_id, {})
        if answer.get("skipped"):
            is_complete = True

    # If the index has already advanced past the current question,
    # that means store_answer + advance_question already ran
    if current_index > 0:
        prev_index = current_index - 1
        if prev_index < len(questions):
            prev_id = questions[prev_index].get("id", "")
            if prev_id in answers:
                is_complete = True

    if is_complete:
        tool_context.actions.escalate = True
        return {"status": "question_complete", "escalate": True}

    return {"status": "question_in_progress", "escalate": False}


def _build_question_checker_instruction(ctx: ReadonlyContext) -> str:
    """Builds the question completion checker's instruction.

    This agent exists solely to call the check_question_complete tool.
    It doesn't interact with the user.

    Args:
        ctx: The ADK ReadonlyContext.

    Returns:
        A minimal instruction string.
    """
    return (
        "You are a state checker. Your ONLY job is to call the "
        "check_question_complete tool. Do NOT generate any text for the user. "
        "Just call the tool immediately."
    )


def build_question_cycle(
    ask_agent: LlmAgent,
    router_agent: LlmAgent,
) -> LoopAgent:
    """Creates the Question Cycle — the inner loop for a single question.

    The Question Cycle wraps a sequence of agents that handle one
    question at a time:

    1. Ask Agent — presents the question to the user
    2. Router Agent — classifies the user's response and dispatches
    3. Completion Checker — checks if the question is done and exits loop

    The loop continues until one of:
    - The answer is validated (validation agent stored + advanced)
    - Max attempts reached (3 tries — validation agent stored + advanced)
    - The question was skipped (skip tool stored + advanced)

    The completion checker calls escalate=True to break out of the LoopAgent
    when any exit condition is met.

    Args:
        ask_agent: The Ask Agent that presents questions.
        router_agent: The Router Agent that classifies and dispatches.

    Returns:
        A LoopAgent that runs the question cycle until completion.
    """
    # The completion checker is a minimal agent that just calls the
    # check tool — it doesn't interact with the user
    completion_checker = LlmAgent(
        name="completion_checker",
        model=get_model(),
        description="Checks if the current question is complete and exits the loop.",
        instruction=_build_question_checker_instruction,
        tools=[FunctionTool(func=_check_question_complete)],
    )

    question_sequence = SequentialAgent(
        name="question_sequence",
        description="Runs ask → route → check for one question iteration.",
        sub_agents=[ask_agent, router_agent, completion_checker],
    )

    return LoopAgent(
        name="question_cycle",
        description=(
            "Loops the question sequence until the current question is "
            "answered, max attempts reached, or skipped."
        ),
        sub_agents=[question_sequence],
        # Safety limit — a question should never need more than 5 iterations
        # (3 attempts + help request + skip). This prevents infinite loops
        # if the completion checker fails to escalate.
        max_iterations=5,
    )


# ---------------------------------------------------------------------------
# Intake Loop — outer loop over all questions
# ---------------------------------------------------------------------------


def _check_all_questions_complete(tool_context: "ToolContext") -> dict:
    """Checks if all intake questions have been answered.

    Called after each question cycle completes. If the current question
    index has reached or passed the total number of questions, sets
    escalate=True to exit the intake loop.

    Args:
        tool_context: Injected by ADK — provides access to session state
            and event actions.

    Returns:
        A status dict indicating whether all questions are complete.
    """
    state = tool_context.state
    current_index = state.get("current_question_index", 0)
    total_questions = state.get("total_questions", 0)

    if current_index >= total_questions:
        tool_context.actions.escalate = True
        return {
            "status": "all_questions_complete",
            "escalate": True,
            "questions_answered": current_index,
        }

    return {
        "status": "questions_remaining",
        "escalate": False,
        "current_index": current_index,
        "total_questions": total_questions,
    }


def _build_intake_checker_instruction(ctx: ReadonlyContext) -> str:
    """Builds the intake completion checker's instruction.

    This agent exists solely to call the check_all_questions_complete tool.

    Args:
        ctx: The ADK ReadonlyContext.

    Returns:
        A minimal instruction string.
    """
    return (
        "You are a state checker. Your ONLY job is to call the "
        "check_all_questions_complete tool. Do NOT generate any text. "
        "Just call the tool immediately."
    )


def build_intake_loop(question_cycle: LoopAgent) -> LoopAgent:
    """Creates the Intake Loop — the outer loop over all questions.

    The Intake Loop wraps the Question Cycle and a completion checker.
    After each question cycle finishes (one question answered/skipped),
    the checker tests whether all questions are done.

    The loop continues until current_question_index >= total_questions,
    at which point the checker sets escalate=True.

    Args:
        question_cycle: The inner LoopAgent that handles one question.

    Returns:
        A LoopAgent that iterates over all intake questions.
    """
    intake_checker = LlmAgent(
        name="intake_checker",
        model=get_model(),
        description="Checks if all intake questions have been answered.",
        instruction=_build_intake_checker_instruction,
        tools=[FunctionTool(func=_check_all_questions_complete)],
    )

    intake_sequence = SequentialAgent(
        name="intake_sequence",
        description="Runs one question cycle then checks if all questions are done.",
        sub_agents=[question_cycle, intake_checker],
    )

    return LoopAgent(
        name="intake_loop",
        description="Loops over all intake questions until all are answered.",
        sub_agents=[intake_sequence],
        # Safety limit — one iteration per question plus some buffer for retries.
        # A typical intake has 5-15 questions, so 20 is generous.
        max_iterations=20,
    )


# ---------------------------------------------------------------------------
# Root Orchestrator — top-level entry point
# ---------------------------------------------------------------------------


def _build_root_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Root Orchestrator's instruction from session state.

    The root orchestrator delegates to sub-agents for all work. Its
    instruction just tells it to coordinate the flow.

    Args:
        ctx: The ADK ReadonlyContext providing read-only access to session state.

    Returns:
        A system instruction string for the root orchestrator.
    """
    state = ctx.state
    product = state.get("product", "intake")
    user_name = state.get("user_name")
    status = state.get("status", "in_progress")

    instruction_parts = [
        f'You are orchestrating a conversational intake for "{product}".',
        "You coordinate the flow between sub-agents. Do NOT answer questions yourself.",
        "",
        "The flow is:",
        '1. Greeter Agent collects the user\'s name and email (if not already known)',
        "2. Intake Loop walks through all the questions",
        "3. Submission Agent submits the completed intake",
        "",
    ]

    if user_name:
        instruction_parts.append(
            f'The user\'s name is "{user_name}". Be personable.'
        )

    if status == "submitted":
        instruction_parts.append(
            "The intake has already been submitted. Let the user know "
            "and offer to help with anything else."
        )

    return "\n".join(instruction_parts)


def build_root_orchestrator(
    greeter_agent: LlmAgent,
    intake_loop: LoopAgent,
    submission_agent: LlmAgent,
) -> LlmAgent:
    """Creates the Root Orchestrator — the top-level entry point.

    The Root Orchestrator is the agent returned by build_orchestrator()
    and used by the FastAPI chat endpoint. It delegates all work to
    sub-agents:

    1. Greeter Agent — collects name/email, greets the user
    2. Intake Loop — walks through all questions
    3. Submission Agent — aggregates answers and submits to platform

    Args:
        greeter_agent: The agent that collects user identity.
        intake_loop: The LoopAgent that handles all questions.
        submission_agent: The agent that handles submission.

    Returns:
        An LlmAgent configured as the root orchestrator.
    """
    return LlmAgent(
        name="root_orchestrator",
        model=get_model(),
        description="Top-level orchestrator for the conversational intake system.",
        instruction=_build_root_instruction,
        sub_agents=[greeter_agent, intake_loop, submission_agent],
    )


# ---------------------------------------------------------------------------
# Main assembly function — single entry point
# ---------------------------------------------------------------------------


def build_orchestrator() -> LlmAgent:
    """Assembles the full agent hierarchy and returns the root orchestrator.

    This is the single entry point used by the FastAPI chat endpoint
    to get the agent. It builds all individual agents, composes them
    into the question cycle and intake loop, and wires everything
    together under the root orchestrator.

    Logging callbacks are always attached to every LlmAgent in the tree.
    The callbacks are stateless — they read the current request's
    AuditLogger from the ``current_audit_logger`` context variable at
    call time. When no logger is set (default), the callbacks are no-ops.
    This means the agent tree can be built once at startup and shared
    safely across concurrent requests.

    Agent hierarchy:
        Root Orchestrator
        ├── Greeter Agent (name/email collection)
        ├── Intake Loop (LoopAgent)
        │   └── Intake Sequence (SequentialAgent)
        │       ├── Question Cycle (LoopAgent)
        │       │   └── Question Sequence (SequentialAgent)
        │       │       ├── Ask Agent
        │       │       ├── Router Agent
        │       │       │   ├── Validation Agent (sub-agent)
        │       │       │   └── Assist Agent (sub-agent)
        │       │       └── Completion Checker
        │       └── Intake Checker
        └── Submission Agent

    Returns:
        The root LlmAgent ready to be used with the ADK Runner.
    """
    # 1. Build individual question flow agents
    ask_agent = build_ask_agent()
    validation_agent = build_validation_agent()
    assist_agent = build_assist_agent()
    router_agent = build_router_agent(validation_agent, assist_agent)

    # 2. Build the question cycle (inner loop for one question)
    question_cycle = build_question_cycle(ask_agent, router_agent)

    # 3. Build the intake loop (outer loop over all questions)
    intake_loop = build_intake_loop(question_cycle)

    # 4. Build the greeter and submission agents
    greeter_agent = build_greeter_agent()
    submission_agent = build_submission_agent()

    # 5. Assemble the root orchestrator
    root = build_root_orchestrator(greeter_agent, intake_loop, submission_agent)

    # 6. Attach logging callbacks to all LlmAgents — callbacks are stateless
    # and read from contextvars, so this is safe to do once at startup
    attach_logging_callbacks(root)

    return root
