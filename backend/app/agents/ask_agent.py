"""Ask Agent for presenting intake questions to the user.

The Ask Agent is responsible for presenting the current question in a
conversational tone. It reads the question config, type, and any retry
guidance from session state, then generates a natural-language prompt
for the user. On retry attempts it includes specific feedback about
what the user should improve.

This agent does not validate answers or manage state — it only presents
questions. The Router Agent handles what happens after the user responds.
"""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext

from app.agents.model_config import get_model


def _build_ask_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Ask Agent's system instruction dynamically from session state.

    Reads the current question config, question type, attempt count, and
    retry guidance from the session state. Constructs a prompt that tells
    the agent exactly how to present the question to the user.

    Args:
        ctx: The ADK ReadonlyContext providing read-only access to session state.

    Returns:
        A system instruction string tailored to the current question and
        attempt context.
    """
    state = ctx.state
    config = state.get("config", {})
    questions = config.get("questions", [])
    current_index = state.get("current_question_index", 0)
    attempts = state.get("current_question_attempts", 0)
    guidance = state.get("current_guidance")
    total_questions = state.get("total_questions", len(questions))
    user_name = state.get("user_name")

    # Build the base instruction
    instruction_parts = [
        "You are a friendly intake assistant helping the user complete a product intake form.",
        "Your job is to present ONE question at a time in a conversational, helpful tone.",
        "Do NOT ask multiple questions. Do NOT validate the user's answer.",
        "Just present the question and wait for the user to respond.",
    ]

    # Use the user's name throughout the conversation to be personable
    if user_name:
        instruction_parts.append(
            f'The user\'s name is "{user_name}". Use their name occasionally '
            "to keep the conversation warm and personable, but don't overuse it "
            "— once or twice per message is enough."
        )

    instruction_parts.append("")

    # If we're past the last question, signal completion
    if current_index >= len(questions):
        instruction_parts.append(
            "All questions have been answered. Let the user know you're ready "
            "to submit their intake."
        )
        return "\n".join(instruction_parts)

    question = questions[current_index]
    question_text = question.get("text", "")
    question_type = question.get("type", "text")
    is_required = question.get("required", True)
    options = question.get("options", [])

    # Add question context
    instruction_parts.append(
        f"You are presenting question {current_index + 1} of {total_questions}."
    )
    instruction_parts.append(f'The question is: "{question_text}"')
    instruction_parts.append("")

    # Adapt presentation based on question type
    if question_type == "text":
        instruction_parts.append(
            "This is a free-text question. Ask it conversationally and "
            "let the user respond in their own words."
        )
    elif question_type == "dropdown":
        option_labels = [opt.get("label", opt.get("value", "")) for opt in options]
        options_str = ", ".join(option_labels)
        instruction_parts.append(
            f"This is a dropdown question with these options: {options_str}. "
            "Present the question and let the user know the available choices. "
            "The UI will show a dropdown selector."
        )
    elif question_type == "multi-select":
        option_labels = [opt.get("label", opt.get("value", "")) for opt in options]
        options_str = ", ".join(option_labels)
        instruction_parts.append(
            f"This is a multi-select question with these options: {options_str}. "
            "Present the question and let the user know they can select multiple options. "
            "The UI will show checkboxes."
        )

    # Note if the question is optional
    if not is_required:
        instruction_parts.append(
            'This question is optional. Let the user know they can say "skip" '
            "if they'd prefer not to answer."
        )

    # Include retry guidance if this is a retry attempt
    if attempts > 0 and guidance:
        instruction_parts.append("")
        instruction_parts.append(
            f"IMPORTANT: This is attempt {attempts + 1}. The user's previous "
            "answer needs improvement. Include this feedback in your message:"
        )
        instruction_parts.append(f"Feedback: {guidance}")
        instruction_parts.append(
            "Be encouraging — acknowledge what the user provided and gently "
            "explain what additional detail would help."
        )

    return "\n".join(instruction_parts)


def build_ask_agent() -> LlmAgent:
    """Creates the Ask Agent that presents intake questions to users.

    The Ask Agent uses a dynamic instruction provider that reads the current
    question from session state on each invocation. This means the same agent
    instance adapts its behavior as the user progresses through questions.

    The agent has no tools — it only generates conversational text. The Router
    Agent (a sibling in the question cycle) handles what happens after the
    user responds.

    State dependencies (read-only):
        - state["config"]["questions"] — the full question list
        - state["current_question_index"] — which question to present
        - state["current_question_attempts"] — retry count (0 = first ask)
        - state["current_guidance"] — feedback from validation on retries
        - state["total_questions"] — total question count
        - state["user_name"] — the user's name for personalization (optional)

    Returns:
        An LlmAgent configured to present intake questions conversationally.
    """
    return LlmAgent(
        name="ask_agent",
        model=get_model(),
        description=(
            "Presents the current intake question to the user in a "
            "conversational tone. Includes retry guidance on re-asks."
        ),
        instruction=_build_ask_instruction,
        # Ask Agent has no tools — it only presents questions
    )
