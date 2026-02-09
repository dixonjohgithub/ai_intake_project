"""Session state management tools for the intake agent pipeline.

These functions read and write the ADK session state dict that tracks
question progress through the intake conversation. They are wrapped
as FunctionTools by the agent orchestrator and called by agents after
validation decisions, question advances, and retries.

All functions mutate the state dict in place AND return a status dict.
The ADK framework passes the session state as the first argument and
uses the return value as the tool result shown to the agent.

Session state schema (relevant fields):
    state["answers"]                    -> dict of question_id -> answer record
    state["current_question_index"]     -> int, 0-based index of current question
    state["current_question_validated"] -> bool, whether current question passed
    state["current_question_attempts"]  -> int, validation attempt count
    state["current_guidance"]           -> str | None, retry guidance from validator
"""


def store_answer(
    state: dict,
    question_id: str,
    response: str,
    validated: bool,
) -> dict:
    """Saves a user's answer to the session state.

    Called after validation passes or after max retries are reached.
    Stores the response text, validation status, and attempt count
    as a structured record keyed by question ID.

    Args:
        state: The ADK session state dict (mutated in place).
        question_id: The question's unique ID (e.g., "q1").
        response: The user's response text.
        validated: Whether the response passed validation.

    Returns:
        A status dict confirming the answer was stored, including
        the question_id and validated flag.
    """
    if "answers" not in state:
        state["answers"] = {}

    answers = state["answers"]
    answers[question_id] = {
        "response": response,
        "validated": validated,
        "skipped": False,
        "attempts": state.get("current_question_attempts", 0),
    }
    # Re-assign the top-level key so ADK's State class captures the
    # nested mutation in its _delta dict. Without this, append_event
    # won't propagate answer changes to the storage session.
    state["answers"] = answers

    return {
        "status": "answer_stored",
        "question_id": question_id,
        "validated": validated,
    }


def advance_question(state: dict) -> dict:
    """Moves to the next question by incrementing the index and resetting tracking fields.

    Called after an answer is stored (validated or max retries) or after
    a question is skipped. Resets the per-question tracking fields so
    the next question starts fresh.

    Args:
        state: The ADK session state dict (mutated in place).

    Returns:
        A status dict with the new question index and total count.
    """
    state["current_question_index"] = state.get("current_question_index", 0) + 1
    state["current_question_validated"] = False
    state["current_question_attempts"] = 0
    state["current_guidance"] = None

    return {
        "status": "advanced",
        "new_index": state["current_question_index"],
        "total_questions": state.get("total_questions", 0),
    }


def increment_attempts(state: dict) -> dict:
    """Increments the validation attempt counter for the current question.

    Called after a validation failure to track how many times the user
    has tried to answer. The question cycle loop uses this to decide
    whether to retry or accept the best available answer.

    Args:
        state: The ADK session state dict (mutated in place).

    Returns:
        A status dict with the updated attempt count and max allowed.
    """
    state["current_question_attempts"] = (
        state.get("current_question_attempts", 0) + 1
    )

    return {
        "status": "attempts_incremented",
        "current_attempts": state["current_question_attempts"],
        "max_attempts": 3,
    }


def set_guidance(state: dict, guidance: str) -> dict:
    """Sets retry guidance for the current question after a validation failure.

    The Ask Agent reads this guidance on retry attempts to give the user
    specific feedback about what was missing and how to improve their
    answer. Cleared when advancing to the next question.

    Args:
        state: The ADK session state dict (mutated in place).
        guidance: Human-readable feedback from the Validation Agent
            explaining what needs to improve.

    Returns:
        A status dict confirming the guidance was set.
    """
    state["current_guidance"] = guidance

    return {
        "status": "guidance_set",
        "guidance": guidance,
    }
