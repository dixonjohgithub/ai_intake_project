"""Submission Agent pipeline for aggregating answers and submitting to platform.

The Submission Agent handles the final phase of the intake conversation:
aggregating all validated answers into a platform payload, presenting a
review summary to the user, and dispatching to the configured platform
adapter.

This module will be fully built out in Task 6.0 (Submission Agent Pipeline).
The current implementation provides the basic submission flow that the
orchestrator needs to assemble the full agent hierarchy.
"""

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools import FunctionTool

from app.agents.model_config import get_model
from app.agents.tools.aggregation_tool import aggregate_fields
from app.agents.tools.submit_tool import submit_intake


def _aggregate_fields_tool(tool_context: "ToolContext") -> dict:
    """Aggregates all answers into a platform submission payload.

    Wraps the aggregation_tool.aggregate_fields function to work with
    ADK's ToolContext. Reads answers and config from session state,
    maps them to platform fields, and stores the payload in state.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        The aggregated payload dict mapping platform fields to values.
    """
    payload = aggregate_fields(tool_context.state)

    # Store the payload in state so the review agent can read it
    tool_context.state["submission_payload"] = payload

    return {"status": "aggregated", "payload": payload}


async def _submit_intake_tool(tool_context: "ToolContext") -> dict:
    """Submits the aggregated payload to the configured platform.

    Wraps the submit_tool.submit_intake function to work with ADK's
    ToolContext. Dispatches to the correct adapter based on platform
    type in config.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        On success: {"status": "submitted", "ticket_id": "...", "ticket_url": "..."}
        On failure: {"status": "error", "error": "..."}
    """
    result = await submit_intake(tool_context.state)

    # Update session status on successful submission
    if result.get("status") == "submitted":
        tool_context.state["status"] = "submitted"

    return result


def _build_review_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Review Agent's instruction from session state.

    Reads all answers and the submission payload to construct a review
    prompt. The agent presents a formatted summary and asks for confirmation.

    Args:
        ctx: The ADK ReadonlyContext providing read-only access to session state.

    Returns:
        A system instruction string for the review step.
    """
    state = ctx.state
    config = state.get("config", {})
    questions = config.get("questions", [])
    answers = state.get("answers", {})
    user_name = state.get("user_name")

    instruction_parts = [
        "You are a review agent. Present a clear summary of all the user's answers "
        "before submission. Format each answer with the question text followed by "
        "the response.",
        "",
    ]

    if user_name:
        instruction_parts.append(
            f'The user\'s name is "{user_name}". Address them by name.'
        )
        instruction_parts.append("")

    instruction_parts.append("Here are the answers to summarize:")
    instruction_parts.append("")

    for question in questions:
        q_id = question.get("id", "")
        q_text = question.get("text", "")
        answer = answers.get(q_id, {})
        response = answer.get("response", "Not answered")
        skipped = answer.get("skipped", False)

        if skipped and response is None:
            display = "Skipped"
        elif skipped:
            display = f"{response} (skipped — default value)"
        else:
            display = response or "Not answered"

        instruction_parts.append(f"- {q_text}: {display}")

    instruction_parts.append("")
    instruction_parts.append(
        'After presenting the summary, ask the user to confirm by saying "yes" or '
        '"submit", or to tell you what they\'d like to change. Keep it brief and clear.'
    )

    return "\n".join(instruction_parts)


def _build_submitter_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Submitter Agent's instruction.

    This agent calls the submit tool after the user confirms.

    Args:
        ctx: The ADK ReadonlyContext.

    Returns:
        A system instruction string.
    """
    state = ctx.state
    user_name = state.get("user_name")

    instruction_parts = [
        "You are the submission agent. The user has confirmed their answers.",
        "Your ONLY job is to:",
        "1. Call the aggregate_fields_tool to prepare the submission payload",
        "2. Call the submit_intake_tool to submit to the platform",
        "3. Report the result to the user",
        "",
        "If submission succeeds, let the user know their ticket was created "
        "and provide the ticket ID.",
        "If submission fails, let the user know there was an error and "
        "share the error message.",
    ]

    if user_name:
        instruction_parts.append(
            f'\nThe user\'s name is "{user_name}". Address them by name '
            "when delivering the result."
        )

    return "\n".join(instruction_parts)


def build_submission_agent() -> SequentialAgent:
    """Creates the Submission Agent pipeline.

    The Submission Agent runs as a sequential pipeline:
    1. Review Agent — presents answer summary, asks for confirmation
    2. Submitter Agent — aggregates fields and submits to platform

    The review step gives the user a chance to verify their answers
    before the irreversible submission step.

    Returns:
        A SequentialAgent containing the review and submit steps.
    """
    review_agent = LlmAgent(
        name="review_agent",
        model=get_model(),
        description=(
            "Presents a formatted summary of all answers for user "
            "confirmation before submission."
        ),
        instruction=_build_review_instruction,
    )

    submitter_agent = LlmAgent(
        name="submitter_agent",
        model=get_model(),
        description="Aggregates answers and submits to the platform.",
        instruction=_build_submitter_instruction,
        tools=[
            FunctionTool(func=_aggregate_fields_tool),
            FunctionTool(func=_submit_intake_tool),
        ],
    )

    return SequentialAgent(
        name="submission_agent",
        description=(
            "Reviews answers with the user, then aggregates and submits "
            "to the configured platform."
        ),
        sub_agents=[review_agent, submitter_agent],
    )
