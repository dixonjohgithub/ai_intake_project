"""Single conversational intake agent — root orchestrator.

This module builds a single LlmAgent that handles the entire intake
conversation: greeting, question asking, validation, assistance, skipping,
and submission. Each call to ``runner.run_async()`` processes ONE user
message and generates ONE response.

Why a single agent?
    The previous multi-agent hierarchy (LoopAgent / SequentialAgent) ran
    ALL sub-agents within a single ``run_async()`` call without pausing
    for user input between agents. This caused an infinite loop where the
    Ask Agent would present a question and the Router Agent would immediately
    try to classify the original user message as an answer. A single agent
    with a dynamic instruction avoids this by naturally pausing after each
    response to wait for the next user message.

The dynamic instruction adapts to four phases based on session state:
    1. **Greeting** — collect name and email
    2. **Questioning** — present questions, validate answers, help users
    3. **Review & Submit** — summarize answers, submit to platform
    4. **Complete** — intake already submitted

Agent hierarchy (flat):
    Intake Agent (LlmAgent)
        Tools: store_user_identity, store_answer, advance_question,
               increment_attempts, set_guidance, skip_question,
               aggregate_fields, submit_intake
"""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools import FunctionTool, ToolContext

from app.agents.logging_callbacks import attach_logging_callbacks
from app.agents.model_config import get_model
from app.agents.tools.aggregation_tool import aggregate_fields
from app.agents.tools.skip_tool import skip_question
from app.agents.tools.state_tools import (
    advance_question,
    increment_attempts,
    set_guidance,
    store_answer,
)
from app.agents.tools.submit_tool import submit_intake
from app.audit_logger import current_audit_logger

# Maximum validation attempts before accepting the best available answer
MAX_ATTEMPTS = 3


# ---------------------------------------------------------------------------
# Tool wrappers — thin functions that bridge ADK ToolContext to state tools
# ---------------------------------------------------------------------------


def _store_user_identity(
    user_name: str,
    user_email: str,
    tool_context: ToolContext,
) -> dict:
    """Stores the user's name and email in session state.

    Called by the agent after collecting the user's identity at the
    start of the conversation.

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


def _store_answer_tool(
    question_id: str,
    response: str,
    validated: bool,
    tool_context: ToolContext,
) -> dict:
    """Saves the user's answer to session state and logs the decision.

    Wraps the state_tools.store_answer function. Also logs the validation
    decision to the audit logger if one is available in the request-scoped
    context variable.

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


def _advance_question_tool(tool_context: ToolContext) -> dict:
    """Moves to the next question after storing an answer.

    Wraps the state_tools.advance_question function. Called after
    store_answer when the answer is validated or max retries reached.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A status dict with the new question index.
    """
    return advance_question(tool_context.state)


def _increment_attempts_tool(tool_context: ToolContext) -> dict:
    """Increments the validation attempt counter.

    Called when validation fails and the user should retry.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A status dict with the current attempt count and max allowed.
    """
    return increment_attempts(tool_context.state)


def _set_guidance_tool(guidance: str, tool_context: ToolContext) -> dict:
    """Stores retry guidance for the next re-ask.

    Called alongside increment_attempts when validation fails. The guidance
    explains what was missing and how to improve the answer.

    Args:
        guidance: Human-readable feedback explaining what needs to improve.
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        A status dict confirming the guidance was set.
    """
    return set_guidance(tool_context.state, guidance)


def _skip_question_tool(tool_context: ToolContext) -> dict:
    """Skips the current optional question.

    Wraps the skip_tool.skip_question function. Stores the configured
    skip_default value and advances to the next question.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        On success: {"status": "skipped", "question_id": "...", "next_index": N}
        On error: {"error": "Cannot skip a required question."}
    """
    return skip_question(tool_context.state)


def _aggregate_fields_tool(tool_context: ToolContext) -> dict:
    """Aggregates all answers into a platform submission payload.

    Maps validated answers to platform fields using the config's
    field_aggregation rules.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        The aggregated payload dict mapping platform fields to values.
    """
    payload = aggregate_fields(tool_context.state)
    tool_context.state["submission_payload"] = payload
    return {"status": "aggregated", "payload": payload}


async def _submit_intake_tool(tool_context: ToolContext) -> dict:
    """Submits the aggregated payload to the configured platform.

    Dispatches to the correct adapter based on platform type in config.

    Args:
        tool_context: Injected by ADK — provides access to session state.

    Returns:
        On success: {"status": "submitted", "ticket_id": "...", "ticket_url": "..."}
        On failure: {"status": "error", "error": "..."}
    """
    result = await submit_intake(tool_context.state)

    if result.get("status") == "submitted":
        tool_context.state["status"] = "submitted"

    return result


# ---------------------------------------------------------------------------
# Dynamic instruction — adapts based on conversation phase
# ---------------------------------------------------------------------------


def _build_intake_instruction(ctx: ReadonlyContext) -> str:
    """Builds the agent instruction based on current session state.

    The instruction adapts to four conversation phases:
    1. Greeting — collect name and email, then present first question
    2. Questioning — present questions, validate answers, offer help
    3. Review & Submit — summarize answers and submit on confirmation
    4. Complete — intake already submitted

    Args:
        ctx: ADK ReadonlyContext with read-only access to session state.

    Returns:
        A system instruction string tailored to the current phase.
    """
    state = ctx.state
    config = state.get("config", {})
    questions = config.get("questions", [])
    current_index = state.get("current_question_index", 0)
    total_questions = state.get("total_questions", len(questions))
    user_name = state.get("user_name")
    user_email = state.get("user_email")
    answers = state.get("answers", {})
    attempts = state.get("current_question_attempts", 0)
    guidance = state.get("current_guidance")
    status = state.get("status", "in_progress")
    product = state.get("product", "intake")

    parts = [
        f'You are a friendly intake assistant for "{product}".',
        "You guide users through intake questions one at a time in a "
        "conversational tone.",
        "",
        "RULES:",
        "- Handle ONE user message per turn",
        "- Present ONE question at a time",
        "- ALWAYS call the required tools to update state — never skip "
        "tool calls",
        "- After calling tools that advance state (store_answer + advance, "
        "skip), present the next question in the same response",
        "- NEVER expose raw metadata in your responses — do not say "
        "'Type: dropdown', 'Options:', 'REQUIRED', or any internal "
        "field names. Present questions naturally and conversationally",
        "- For choice questions, present options as a formatted numbered "
        "list (1. Option A, 2. Option B, etc.). Clickable buttons will "
        "appear below your message for the user to select from",
        "",
    ]

    # --- Phase 4: Already submitted ---
    if status == "submitted":
        if user_name:
            parts.append(f'The user is "{user_name}".')
        parts.append(
            "The intake has been submitted successfully. Let the user know "
            "and offer to help with anything else."
        )
        return "\n".join(parts)

    # --- Phase 1: Greeting (no identity yet) ---
    if not user_name:
        parts.extend([
            "CURRENT PHASE: Greeting",
            "",
            "The user has not provided their name and email yet.",
            "1. Introduce yourself warmly and explain you'll help with "
            "their intake",
            "2. Ask for their name and email address",
            "3. Once you have BOTH, call store_user_identity("
            "user_name=..., user_email=...)",
            "4. After storing, greet them by name",
        ])

        # Include first question so the agent can present it after storing
        if questions:
            first_q = questions[0]
            parts.extend([
                "",
                "5. Then present the first intake question:",
                f'   "{first_q.get("text", "")}"',
            ])
            _append_question_type_info(parts, first_q, indent="   ")
            if not first_q.get("required", True):
                parts.append(
                    '   (This question is optional — user can say "skip")'
                )

        parts.extend([
            "",
            "If they provide both name and email in one message, store "
            "immediately.",
            "If they only provide one, ask for the other.",
        ])
        return "\n".join(parts)

    # --- At this point, user_name is set ---
    parts.append(f'User: "{user_name}" ({user_email})')
    parts.append("")

    # --- Phase 3: Review & Submit (all questions answered) ---
    if current_index >= total_questions:
        parts.extend([
            "CURRENT PHASE: Review & Submit",
            "",
            "All questions have been answered. Present the review in "
            "this EXACT format using markdown:",
            "",
            f"1. Start with a markdown heading: ## {product} — Review Summary",
            "",
            "2. Write a brief 2-3 sentence overview summarizing what the "
            "user is requesting based on their responses. This should read "
            "like an executive summary — capture the key intent, not every "
            "detail.",
            "",
            "3. Add a blank line, then a subheading: ### Detailed Responses",
            "",
            "4. Below the subheading, show ALL questions and responses in "
            "a markdown table with two columns: **Question** and "
            "**Response**. Use this exact format:",
            "",
            "| Question | Response |",
            "| --- | --- |",
            "| Question text here? | Answer text here |",
            "",
            "Here are the questions and answers to include in the table:",
            "",
        ])

        for idx, question in enumerate(questions, 1):
            q_id = question.get("id", "")
            q_text = question.get("text", "")
            answer = answers.get(q_id, {})
            response_val = answer.get("response", "Not answered")
            skipped = answer.get("skipped", False)

            if skipped and response_val is None:
                display = "Skipped"
            elif skipped:
                display = f"{response_val} (default)"
            else:
                display = str(response_val) if response_val else "Not answered"

            parts.append(f"  {idx}. {q_text}: {display}")

        parts.extend([
            "",
            "4. After the table, tell the user to review their answers "
            "and use the Submit button below to confirm, or the Save "
            "button to download their responses. If anything needs to "
            "be changed, they can let you know.",
            "",
            "When they confirm:",
            "  1. Call aggregate_fields_tool()",
            "  2. Call submit_intake_tool()",
            "  3. Report the result (ticket ID on success, error on failure)",
            "",
            "If they want to change something, acknowledge their request.",
        ])
        return "\n".join(parts)

    # --- Phase 2: Questioning (ask, validate, help, skip) ---
    question = questions[current_index]
    q_id = question.get("id", "")
    q_text = question.get("text", "")
    q_type = question.get("type", "text")
    is_required = question.get("required", True)
    options = question.get("options", [])
    criteria = question.get("criteria", {})

    parts.extend([
        f"CURRENT PHASE: Question {current_index + 1} of {total_questions}",
        "",
        f'Question ID: "{q_id}"',
        f'Question: "{q_text}"',
    ])

    # Tell the agent how to present each question type conversationally
    if q_type in ("dropdown", "multi-select") and options:
        labels = [
            opt.get("label", opt.get("value", "")) for opt in options
        ]
        numbered = "\n".join(
            f"   {i}. {label}" for i, label in enumerate(labels, 1)
        )
        if q_type == "dropdown":
            parts.extend([
                "",
                "PRESENTATION: This is a single-choice question. Present the "
                "question text conversationally, then say "
                '"Please select one of the following:" and list the choices '
                "as a numbered list:",
                numbered,
                "",
                "Do NOT say 'Type: dropdown' or 'Options:' — just ask the "
                "question naturally with the numbered choices.",
            ])
        else:
            parts.extend([
                "",
                "PRESENTATION: This is a multi-select question. Present the "
                "question text conversationally, then say "
                '"Please select one or more of the following:" and list the '
                "choices as a numbered list:",
                numbered,
                "",
                "After the list, tell the user they can select more than "
                "one option from the choices below.",
                "",
                "Do NOT say 'Type: multi-select' or 'Options:' — just ask the "
                "question naturally with the numbered choices.",
            ])
    elif q_type == "text":
        parts.append(
            "PRESENTATION: This is a free-text question. Ask it "
            "conversationally."
        )

    if not is_required:
        parts.append(
            'This question is OPTIONAL — user can say "skip", "pass", '
            'or "next".'
        )
    else:
        parts.append("This question is REQUIRED — do not mention this to "
                      "the user, just ensure you collect an answer.")

    parts.append("")

    # Retry context — re-ask with feedback from previous failed validation
    if attempts > 0 and guidance:
        parts.extend([
            f"RETRY: This is attempt {attempts + 1} of {MAX_ATTEMPTS}.",
            f"Previous feedback: {guidance}",
            "Re-ask the question with constructive feedback about what "
            "to improve.",
            "",
        ])

    # Classification and handling rules
    parts.extend([
        "Based on the user's message, do ONE of these:",
        "",
        "A) SUBSTANTIVE ANSWER — The user is providing a response to the "
        "question.",
        "   Evaluate against these criteria:",
    ])

    # Validation criteria
    _append_criteria(parts, criteria)

    parts.extend([
        "",
        "   IF the answer PASSES validation:",
        f'     1. store_answer_tool(question_id="{q_id}", '
        "response=<answer>, validated=True)",
        "     2. advance_question_tool()",
        "     3. Present the next question (see NEXT QUESTION below)",
        "",
    ])

    if attempts >= MAX_ATTEMPTS - 1:
        parts.extend([
            f"   IF the answer FAILS validation (attempt {attempts + 1}/"
            f"{MAX_ATTEMPTS}, FINAL):",
            f'     1. store_answer_tool(question_id="{q_id}", '
            "response=<answer>, validated=False)",
            "     2. advance_question_tool()",
            "     3. Let the user know you're accepting and moving on",
            "     4. Present the next question",
        ])
    else:
        parts.extend([
            f"   IF the answer FAILS validation (attempt {attempts + 1}/"
            f"{MAX_ATTEMPTS}):",
            "     1. increment_attempts_tool()",
            '     2. set_guidance_tool(guidance="<specific, constructive '
            'feedback>")',
            "     3. Re-ask the question with helpful feedback about what "
            "to improve",
        ])

    parts.extend([
        "",
        'B) HELP REQUEST — The user is stuck ("I don\'t know", "help", '
        '"not sure", "what should I put?")',
        "   Provide helpful suggestions based on the guideline and prior "
        "answers.",
        "   Be encouraging — acknowledge that uncertainty is OK.",
        "   Do NOT call any tools — just give suggestions and let them "
        "try again.",
        "",
        'C) SKIP REQUEST — The user wants to skip ("skip", "pass", "next")',
        "   Call skip_question_tool(), then present the next question.",
    ])

    # Next question info for transitions
    _append_next_question_info(
        parts, questions, current_index, total_questions, answers,
    )

    # Prior answers for context (useful for help requests and suggestions)
    _append_prior_answers(parts, questions, current_index, answers)

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Instruction builder helpers — keep the main function readable
# ---------------------------------------------------------------------------


def _append_question_type_info(
    parts: list[str],
    question: dict,
    indent: str = "",
) -> None:
    """Appends question presentation instructions for dropdown/multi-select.

    Tells the agent to present options as a numbered list rather than
    dumping raw metadata. For text questions, no extra info is needed.

    Args:
        parts: The instruction parts list to append to.
        question: The question config dict.
        indent: Prefix string for indentation.
    """
    q_type = question.get("type", "text")
    options = question.get("options", [])

    if q_type == "dropdown" and options:
        labels = [
            opt.get("label", opt.get("value", "")) for opt in options
        ]
        numbered = "\n".join(
            f"{indent}  {i}. {label}" for i, label in enumerate(labels, 1)
        )
        parts.append(
            f"{indent}Present as a single-choice question with numbered options:"
        )
        parts.append(numbered)
    elif q_type == "multi-select" and options:
        labels = [
            opt.get("label", opt.get("value", "")) for opt in options
        ]
        numbered = "\n".join(
            f"{indent}  {i}. {label}" for i, label in enumerate(labels, 1)
        )
        parts.append(
            f"{indent}Present as a multi-select question with numbered options."
        )
        parts.append(numbered)
        parts.append(
            f"{indent}Tell the user they can select more than one option "
            f"from the choices below."
        )


def _append_criteria(parts: list[str], criteria: dict) -> None:
    """Appends validation criteria to the instruction parts.

    Args:
        parts: The instruction parts list to append to.
        criteria: The criteria dict from the question config.
    """
    guideline = criteria.get("guideline", "")
    if guideline:
        parts.append(f"   - Guideline: {guideline}")

    min_length = criteria.get("min_length")
    if min_length:
        parts.append(f"   - Minimum length: {min_length} characters")

    keywords = criteria.get("must_include_keywords")
    if keywords:
        parts.append(f"   - Must include: {', '.join(keywords)}")

    format_pattern = criteria.get("format")
    if format_pattern:
        parts.append(f"   - Format: {format_pattern}")

    if criteria.get("requires_justification"):
        parts.append("   - Must include justification/reasoning")

    allowed = criteria.get("allowed_values")
    if allowed:
        parts.append(f"   - Allowed values: {', '.join(allowed)}")

    if not criteria:
        parts.append(
            "   - No specific criteria — accept any reasonable response"
        )


def _append_next_question_info(
    parts: list[str],
    questions: list[dict],
    current_index: int,
    total_questions: int,
    answers: dict,
) -> None:
    """Appends next question details so the agent can transition smoothly.

    After calling advance_question_tool, the agent needs to present the
    next question in the same response. This section provides the details.

    Args:
        parts: The instruction parts list to append to.
        questions: The full questions list from config.
        current_index: The current question index.
        total_questions: Total number of questions.
        answers: The current answers dict.
    """
    next_idx = current_index + 1

    if next_idx < total_questions:
        next_q = questions[next_idx]
        next_type = next_q.get("type", "text")
        parts.extend([
            "",
            "NEXT QUESTION (present after advancing):",
            f'  "{next_q.get("text", "")}"',
        ])

        # Tell the agent how to present the next question's options
        next_opts = next_q.get("options", [])
        if next_type in ("dropdown", "multi-select") and next_opts:
            labels = [
                opt.get("label", opt.get("value", "")) for opt in next_opts
            ]
            numbered = "\n".join(
                f"    {i}. {label}" for i, label in enumerate(labels, 1)
            )
            if next_type == "dropdown":
                parts.append(
                    "  Present as a single-choice question with "
                    "numbered options:"
                )
            else:
                parts.append(
                    "  Present as a multi-select question with "
                    "numbered options. Tell the user they can select "
                    "more than one from the choices below:"
                )
            parts.append(numbered)

        if not next_q.get("required", True):
            parts.append("  (Optional — user can skip)")

    elif next_idx >= total_questions:
        # This is the last question — after advancing, enter review phase
        parts.extend([
            "",
            "This is the LAST question. After storing the answer and "
            "advancing, present the review in this format:",
            "",
            "1. A markdown heading (##) with the product name and 'Review Summary'",
            "2. A brief 2-3 sentence executive summary of what the user "
            "is requesting based on all their responses",
            "3. A subheading (### Detailed Responses) followed by a "
            "markdown table with Question and Response columns "
            "containing ALL questions and answers",
            "",
            "Here are the answers to include:",
        ])
        for idx, question in enumerate(questions[:current_index], 1):
            q_id = question.get("id", "")
            answer = answers.get(q_id, {})
            resp = answer.get("response", "Not answered")
            skipped = answer.get("skipped", False)

            if skipped and resp is None:
                display = "Skipped"
            elif skipped:
                display = f"{resp} (default)"
            else:
                display = str(resp) if resp else "Not answered"

            parts.append(
                f'  {idx}. {question.get("text", "")}: {display}'
            )

        # The current question's answer will be whatever the agent just stored
        current_q = questions[current_index]
        parts.append(
            f'  {current_index + 1}. {current_q.get("text", "")}: '
            f'[the answer you just stored]'
        )

        parts.extend([
            "",
            "After the table, tell the user to review and use the "
            "buttons below to submit or save their responses.",
            "On confirmation: call aggregate_fields_tool() then "
            "submit_intake_tool().",
        ])


def _append_prior_answers(
    parts: list[str],
    questions: list[dict],
    current_index: int,
    answers: dict,
) -> None:
    """Appends previously answered questions for context.

    Prior answers help the agent make relevant suggestions when the user
    asks for help, and provide continuity in the conversation.

    Args:
        parts: The instruction parts list to append to.
        questions: The full questions list from config.
        current_index: The current question index.
        answers: The current answers dict.
    """
    prior = []
    for question in questions[:current_index]:
        q_id = question.get("id", "")
        answer = answers.get(q_id, {})
        resp = answer.get("response")
        if resp:
            prior.append(
                f'  - {question.get("text", "")}: {resp}'
            )

    if prior:
        parts.extend(["", "Prior answers (for context):"] + prior)


# ---------------------------------------------------------------------------
# Main assembly function — single entry point
# ---------------------------------------------------------------------------


def build_orchestrator() -> LlmAgent:
    """Builds the single conversational intake agent.

    Creates one LlmAgent with all tools and a dynamic instruction that
    adapts to the current conversation phase. This replaces the previous
    multi-agent hierarchy (LoopAgent / SequentialAgent) which ran all
    sub-agents in a single run_async() call without pausing for user input.

    The agent handles the complete intake flow:
    1. Greet the user and collect name/email
    2. Present questions one at a time
    3. Validate answers against criteria from the YAML config
    4. Help users who are stuck with suggestions
    5. Allow skipping optional questions
    6. Review all answers and submit to the platform

    Logging callbacks are always attached — they're no-ops when no
    AuditLogger is set for the current request.

    Returns:
        An LlmAgent ready for the ADK Runner.
    """
    agent = LlmAgent(
        name="intake_agent",
        model=get_model(),
        description=(
            "Conversational intake assistant that guides users through "
            "product intake questions, validates answers, and submits "
            "to the configured platform."
        ),
        instruction=_build_intake_instruction,
        tools=[
            FunctionTool(func=_store_user_identity),
            FunctionTool(func=_store_answer_tool),
            FunctionTool(func=_advance_question_tool),
            FunctionTool(func=_increment_attempts_tool),
            FunctionTool(func=_set_guidance_tool),
            FunctionTool(func=_skip_question_tool),
            FunctionTool(func=_aggregate_fields_tool),
            FunctionTool(func=_submit_intake_tool),
        ],
    )

    # Attach logging callbacks — stateless, safe to share across requests
    attach_logging_callbacks(agent)

    return agent
