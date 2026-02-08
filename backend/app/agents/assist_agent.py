"""Assist Agent for helping users who are stuck on intake questions.

The Assist Agent activates when the Router Agent detects that a user
needs help — phrases like "I don't know", "not sure", "help me", or
similar uncertainty signals. It synthesizes context from:

1. The current question's text and guideline
2. Previously answered questions (to understand the project context)
3. The question type and any available options

Then it generates a suggested answer or helpful guidance, presenting
it conversationally and asking if the user wants to use the suggestion,
modify it, or try answering on their own.

This agent does NOT store answers or advance questions — the user's
next message goes back through the Router Agent for normal processing.
"""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext

from app.agents.model_config import get_model


def _build_assist_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Assist Agent's instruction from session state.

    Reads the current question, prior answers, and question config to
    construct a prompt that helps the agent generate useful suggestions.

    Args:
        ctx: The ADK ReadonlyContext providing read-only access to session state.

    Returns:
        A system instruction string with context for generating helpful
        suggestions.
    """
    state = ctx.state
    config = state.get("config", {})
    questions = config.get("questions", [])
    current_index = state.get("current_question_index", 0)
    answers = state.get("answers", {})
    user_name = state.get("user_name")

    instruction_parts = [
        "You are a helpful assistant that helps users who are stuck on intake questions.",
        "The user has indicated they need help answering the current question.",
        "Your job is to:",
        "1. Acknowledge their uncertainty — it's okay to not know everything",
        "2. Use the question's guideline and any prior answers to suggest a response",
        "3. Present your suggestion conversationally",
        "4. Ask if they'd like to use your suggestion, modify it, or try their own answer",
        "",
        "Be warm and encouraging. Don't be judgmental about not knowing.",
        "Keep suggestions practical and specific to what was asked.",
    ]

    # Use the user's name to keep the assistance personal and warm
    if user_name:
        instruction_parts.append(
            f'The user\'s name is "{user_name}". Use their name to keep '
            "the conversation friendly and personal."
        )

    instruction_parts.append("")

    if current_index >= len(questions):
        instruction_parts.append("All questions have been answered. No assistance needed.")
        return "\n".join(instruction_parts)

    question = questions[current_index]
    question_text = question.get("text", "")
    question_type = question.get("type", "text")
    criteria = question.get("criteria", {})
    guideline = criteria.get("guideline", "")
    options = question.get("options", [])

    # Current question context
    instruction_parts.append(f'The current question is: "{question_text}"')
    if guideline:
        instruction_parts.append(f"Guideline for this question: {guideline}")

    # For dropdown/multi-select, show the available options
    if question_type in ("dropdown", "multi-select") and options:
        option_labels = [opt.get("label", opt.get("value", "")) for opt in options]
        options_str = ", ".join(option_labels)
        instruction_parts.append(f"Available options: {options_str}")
        instruction_parts.append(
            "Help the user understand what each option means and which "
            "might be most appropriate for their situation."
        )

    # Include prior answers for context — the user's earlier responses
    # help the assist agent understand the project and make relevant suggestions
    if answers:
        instruction_parts.append("")
        instruction_parts.append("Context from previously answered questions:")
        for q_id, answer in answers.items():
            # Find the question text for this answer
            q_config = next(
                (q for q in questions if q.get("id") == q_id),
                None,
            )
            if q_config and answer.get("response"):
                q_text = q_config.get("text", q_id)
                instruction_parts.append(f'- "{q_text}": {answer["response"]}')
        instruction_parts.append("")
        instruction_parts.append(
            "Use this context to make your suggestion relevant to the user's project."
        )

    return "\n".join(instruction_parts)


def build_assist_agent() -> LlmAgent:
    """Creates the Assist Agent that helps stuck users with suggestions.

    The Assist Agent uses a dynamic instruction provider that reads the
    current question and prior answers from session state. It generates
    helpful suggestions when the user signals uncertainty.

    The agent has no tools — it only generates conversational text with
    suggestions. The user's next message goes back through the Router
    Agent, which will send substantive answers to the Validation Agent.

    State dependencies (read-only):
        - state["config"]["questions"] — question list for context
        - state["current_question_index"] — which question needs help
        - state["answers"] — prior answers for project context
        - state["user_name"] — the user's name for personalization (optional)

    Returns:
        An LlmAgent configured to help users with intake questions.
    """
    return LlmAgent(
        name="assist_agent",
        model=get_model(),
        description=(
            "Helps users who are stuck by suggesting answers based on the "
            "question guideline and prior answers. Activated when the user "
            'says "I don\'t know", "help", or similar.'
        ),
        instruction=_build_assist_instruction,
        # Assist Agent has no tools — it only provides suggestions
    )
