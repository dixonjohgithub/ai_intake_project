"""Router Agent for classifying user messages and dispatching to sub-agents.

The Router Agent sits between the user and the specialized agents in the
question cycle. It classifies each user message into one of three categories:

1. **Substantive answer** — the user is providing an answer to the question.
   Transfers to the Validation Agent for evaluation.

2. **Help request** — the user is stuck or uncertain ("I don't know",
   "not sure", "help me", etc.). Transfers to the Assist Agent for
   suggestions.

3. **Skip request** — the user wants to skip the question ("skip", "pass",
   "next"). Invokes the skip_question tool directly.

The key challenge is distinguishing between help requests and substantive
answers. "I don't know the priority" is a help request, while "The priority
is low" is an answer. The Router Agent uses the LLM's understanding of
intent to make this distinction.
"""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools import FunctionTool

from app.agents.model_config import get_model
from app.agents.tools.skip_tool import skip_question


def _skip_question_tool(tool_context: "ToolContext") -> dict:
    """Skips the current optional question.

    Wraps the skip_tool.skip_question function to work with ADK's
    ToolContext. Called when the Router Agent classifies the user's
    message as a skip request.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        On success: {"status": "skipped", "question_id": "...", "next_index": N}
        On error: {"error": "Cannot skip a required question."}
    """
    return skip_question(tool_context.state)


def _build_router_instruction(ctx: ReadonlyContext) -> str:
    """Builds the Router Agent's instruction from session state.

    Reads the current question to provide context for classification.
    The instruction tells the agent how to distinguish between answers,
    help requests, and skip requests.

    Args:
        ctx: The ADK ReadonlyContext providing read-only access to session state.

    Returns:
        A system instruction string with classification rules and
        examples.
    """
    state = ctx.state
    config = state.get("config", {})
    questions = config.get("questions", [])
    current_index = state.get("current_question_index", 0)

    instruction_parts = [
        "You are a router agent that classifies the user's message and dispatches to the right handler.",
        "You do NOT answer questions or interact with the user directly.",
        "You MUST take exactly ONE action based on the user's message.",
        "",
        "Classify the user's message into one of three categories:",
        "",
        "1. SUBSTANTIVE ANSWER — The user is providing a response to the question.",
        '   Action: Transfer to the "validation_agent" to evaluate the answer.',
        "   Examples: any text that attempts to answer the question, even if brief or imperfect.",
        "",
        "2. HELP REQUEST — The user is stuck, uncertain, or asking for help.",
        '   Action: Transfer to the "assist_agent" for suggestions.',
        '   Examples: "I don\'t know", "not sure", "help me", "what should I put here?",',
        '   "I\'m not sure what to say", "can you help?", "I need help with this"',
        "",
        "3. SKIP REQUEST — The user wants to skip this question.",
        "   Action: Call the skip_question_tool.",
        '   Examples: "skip", "pass", "next", "skip this one", "I\'ll skip this"',
        "",
        "IMPORTANT DISTINCTIONS:",
        '- "I don\'t know the priority" → HELP REQUEST (user is uncertain)',
        '- "The priority is low" → SUBSTANTIVE ANSWER (user is answering)',
        '- "I\'m not sure, maybe high?" → SUBSTANTIVE ANSWER (user is attempting an answer)',
        '- "What does this mean?" → HELP REQUEST (user needs clarification)',
        '- "skip" → SKIP REQUEST',
        "",
    ]

    # Add current question context to help with classification
    if current_index < len(questions):
        question = questions[current_index]
        question_text = question.get("text", "")
        is_required = question.get("required", True)

        instruction_parts.append(f'Current question: "{question_text}"')

        if is_required:
            instruction_parts.append(
                "This question is REQUIRED. If the user tries to skip, "
                "the skip tool will return an error. In that case, let them know "
                "the question is required and transfer to assist_agent for help."
            )
        else:
            instruction_parts.append(
                "This question is optional. The user can skip it."
            )

    return "\n".join(instruction_parts)


def build_router_agent(
    validation_agent: LlmAgent,
    assist_agent: LlmAgent,
) -> LlmAgent:
    """Creates the Router Agent that classifies messages and dispatches.

    The Router Agent uses the LLM to classify user messages by intent,
    then either transfers to a sub-agent or calls a tool. It has:

    - Sub-agents: validation_agent, assist_agent (for transfer_to_agent)
    - Tools: skip_question_tool (for handling skip requests directly)

    The ADK automatically provides a transfer_to_agent tool when the agent
    has sub_agents defined. The Router Agent's instruction tells the LLM
    when to transfer vs when to call skip.

    Args:
        validation_agent: The Validation Agent to transfer substantive answers to.
        assist_agent: The Assist Agent to transfer help requests to.

    State dependencies (read via instruction):
        - state["config"]["questions"] — for current question context
        - state["current_question_index"] — which question is active

    State mutations (via skip_question_tool):
        - state["answers"][question_id] — stores skip answer
        - state["current_question_index"] — advances past skipped question

    Returns:
        An LlmAgent configured to classify and route user messages.
    """
    return LlmAgent(
        name="router_agent",
        model=get_model(),
        description=(
            "Classifies user messages as answers, help requests, or skip "
            "requests, then dispatches to the appropriate handler."
        ),
        instruction=_build_router_instruction,
        tools=[
            FunctionTool(func=_skip_question_tool),
        ],
        sub_agents=[validation_agent, assist_agent],
    )
