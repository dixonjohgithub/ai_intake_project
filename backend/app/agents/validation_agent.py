"""Validation Agent for evaluating user responses against intake criteria.

The Validation Agent receives the user's answer and evaluates it against
the quality criteria defined in the YAML config for the current question.
Criteria can include minimum length, required keywords, format patterns,
justification requirements, and a general guideline.

After evaluation, the agent calls state tools to either:
- Store a validated answer and advance to the next question
- Increment the attempt counter, set guidance feedback, and signal retry

This agent does NOT re-ask the question — the Ask Agent handles that on
the next iteration of the question cycle.
"""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools import FunctionTool

from app.agents.model_config import get_model
from app.agents.tools.state_tools import (
    advance_question,
    increment_attempts,
    set_guidance,
    store_answer,
)
from app.audit_logger import current_audit_logger

# Maximum validation attempts before accepting the best available answer
MAX_ATTEMPTS = 3


def _store_answer_tool(
    question_id: str,
    response: str,
    validated: bool,
    tool_context: "ToolContext",
) -> dict:
    """Saves the user's answer to session state.

    Wraps the state_tools.store_answer function to work with ADK's
    ToolContext. The LLM provides the question_id, response text, and
    whether the answer passed validation.

    Also logs the validation decision to the audit logger if one is
    available in the request-scoped context variable. The audit logger
    is set by the FastAPI endpoint and propagated through the async
    call chain via contextvars — no signature changes needed.

    Args:
        question_id: The question's unique ID (e.g., "q1").
        response: The user's response text.
        validated: Whether the response passed validation criteria.
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A status dict confirming the answer was stored.
    """
    result = store_answer(tool_context.state, question_id, response, validated)

    # Log the validation decision if an audit logger is available
    audit = current_audit_logger.get(None)
    if audit:
        state = tool_context.state
        config = state.get("config", {})
        questions = config.get("questions", [])
        current_index = state.get("current_question_index", 0)

        # Look up the criteria from the current question's config
        criteria = {}
        if current_index < len(questions):
            criteria = questions[current_index].get("criteria", {})

        audit.validation_decision(
            question_id=question_id,
            user_response=response,
            result="pass" if validated else "fail",
            attempt=state.get("current_question_attempts", 0) + 1,
            criteria_evaluated=criteria,
            guidance=state.get("current_guidance"),
        )

    return result


def _advance_question_tool(tool_context: "ToolContext") -> dict:
    """Moves to the next question after storing an answer.

    Wraps the state_tools.advance_question function. Called after
    store_answer when the answer is validated or max retries reached.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A status dict with the new question index.
    """
    return advance_question(tool_context.state)


def _increment_attempts_tool(tool_context: "ToolContext") -> dict:
    """Increments the validation attempt counter.

    Called when validation fails and the user should retry. The question
    cycle loop checks the attempt count to decide whether to retry or
    accept the best available answer.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A status dict with the current attempt count and max allowed.
    """
    return increment_attempts(tool_context.state)


def _set_guidance_tool(guidance: str, tool_context: "ToolContext") -> dict:
    """Stores retry guidance for the Ask Agent to include on re-ask.

    Called alongside increment_attempts when validation fails. The guidance
    explains what was missing and how to improve the answer.

    Args:
        guidance: Human-readable feedback explaining what needs to improve.
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A status dict confirming the guidance was set.
    """
    return set_guidance(tool_context.state, guidance)


def _build_validation_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Validation Agent's instruction from session state.

    Reads the current question's validation criteria and constructs a
    prompt that tells the agent exactly how to evaluate the user's response.

    Args:
        ctx: The ADK ReadonlyContext providing read-only access to session state.

    Returns:
        A system instruction string with the evaluation criteria and
        expected tool-calling behavior.
    """
    state = ctx.state
    config = state.get("config", {})
    questions = config.get("questions", [])
    current_index = state.get("current_question_index", 0)
    attempts = state.get("current_question_attempts", 0)

    instruction_parts = [
        "You are a validation agent that evaluates user responses against quality criteria.",
        "You do NOT interact with the user directly. You evaluate their most recent message",
        "and call tools to update the session state based on your evaluation.",
        "",
        "IMPORTANT: You must ALWAYS call tools. Never just reply with text.",
        "",
    ]

    if current_index >= len(questions):
        instruction_parts.append("All questions have been answered. No validation needed.")
        return "\n".join(instruction_parts)

    question = questions[current_index]
    question_id = question.get("id", "")
    question_text = question.get("text", "")
    criteria = question.get("criteria", {})

    # Add question context
    instruction_parts.append(f'Current question (ID: {question_id}): "{question_text}"')
    instruction_parts.append("")

    # Add validation criteria
    instruction_parts.append("Evaluate the user's response against these criteria:")

    guideline = criteria.get("guideline", "")
    if guideline:
        instruction_parts.append(f"- Guideline: {guideline}")

    min_length = criteria.get("min_length")
    if min_length:
        instruction_parts.append(
            f"- Minimum length: {min_length} characters"
        )

    must_include = criteria.get("must_include_keywords")
    if must_include:
        keywords_str = ", ".join(must_include)
        instruction_parts.append(
            f"- Must include keywords/concepts: {keywords_str}"
        )

    format_pattern = criteria.get("format")
    if format_pattern:
        instruction_parts.append(f"- Expected format: {format_pattern}")

    requires_justification = criteria.get("requires_justification", False)
    if requires_justification:
        instruction_parts.append(
            "- Requires justification: The user must explain their reasoning"
        )

    allowed_values = criteria.get("allowed_values")
    if allowed_values:
        values_str = ", ".join(allowed_values)
        instruction_parts.append(f"- Allowed values: {values_str}")

    instruction_parts.append("")

    # Add decision logic
    instruction_parts.append("Based on your evaluation, do ONE of the following:")
    instruction_parts.append("")

    instruction_parts.append("IF the response meets the criteria:")
    instruction_parts.append(
        f'1. Call store_answer_tool with question_id="{question_id}", '
        "response=<the user's response>, validated=True"
    )
    instruction_parts.append("2. Call advance_question_tool to move to the next question")
    instruction_parts.append("")

    # After max attempts, accept whatever we have
    if attempts >= MAX_ATTEMPTS - 1:
        instruction_parts.append(
            f"IF the response does NOT meet criteria (this is attempt {attempts + 1} of {MAX_ATTEMPTS}, "
            "the FINAL attempt):"
        )
        instruction_parts.append(
            f'1. Call store_answer_tool with question_id="{question_id}", '
            "response=<the user's response>, validated=False"
        )
        instruction_parts.append("2. Call advance_question_tool to move on anyway")
        instruction_parts.append(
            "   (We accept the best available answer after max retries)"
        )
    else:
        instruction_parts.append(
            f"IF the response does NOT meet criteria (attempt {attempts + 1} of {MAX_ATTEMPTS}):"
        )
        instruction_parts.append(
            "1. Call increment_attempts_tool to record the failed attempt"
        )
        instruction_parts.append(
            "2. Call set_guidance_tool with specific, helpful feedback explaining "
            "what's missing and how to improve. Be constructive, not critical."
        )

    return "\n".join(instruction_parts)


def build_validation_agent() -> LlmAgent:
    """Creates the Validation Agent that evaluates user responses.

    The Validation Agent uses a dynamic instruction provider that reads the
    current question's criteria from session state. It has tools to update
    the session state based on its evaluation:

    - store_answer_tool: saves the answer (validated or not)
    - advance_question_tool: moves to the next question
    - increment_attempts_tool: records a failed validation attempt
    - set_guidance_tool: stores feedback for the Ask Agent's retry message

    The agent never replies to the user directly — it only calls tools.
    The question cycle loop then decides what happens next based on the
    updated state.

    State dependencies (read via instruction):
        - state["config"]["questions"][current_index]["criteria"]
        - state["current_question_index"]
        - state["current_question_attempts"]

    State mutations (via tools):
        - state["answers"][question_id] — stores the answer record
        - state["current_question_index"] — advances on success/max retries
        - state["current_question_attempts"] — increments on failure
        - state["current_guidance"] — sets retry feedback on failure

    Returns:
        An LlmAgent configured to evaluate responses and update state.
    """
    return LlmAgent(
        name="validation_agent",
        model=get_model(),
        description=(
            "Evaluates the user's response against the current question's "
            "validation criteria. Stores answers and manages retry flow."
        ),
        instruction=_build_validation_instruction,
        tools=[
            FunctionTool(func=_store_answer_tool),
            FunctionTool(func=_advance_question_tool),
            FunctionTool(func=_increment_attempts_tool),
            FunctionTool(func=_set_guidance_tool),
        ],
    )
