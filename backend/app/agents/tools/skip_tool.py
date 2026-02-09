"""Skip tool for optional intake questions.

Allows users to skip optional questions during the conversation. When
a question is skipped, the configured skip_default value is stored as
the answer. If skip_default is None, the field is omitted entirely
from the platform submission.

Required questions cannot be skipped — the tool returns an error if
the user tries to skip one.
"""


def skip_question(state: dict) -> dict:
    """Skips the current optional question, applying the default value if configured.

    Reads the current question from the config, checks if it's optional,
    and stores the skip_default value as the answer. Required questions
    are rejected with an error message that the agent relays to the user.

    Args:
        state: The ADK session state dict (mutated in place). Must contain
            "config" with a "questions" list and "current_question_index".

    Returns:
        On success: {"status": "skipped", "next_index": <new index>}
        On error: {"error": "Cannot skip a required question."}
    """
    config = state["config"]
    idx = state.get("current_question_index", 0)
    questions = config["questions"]

    if idx >= len(questions):
        return {"error": "No more questions to skip."}

    question = questions[idx]

    if question["required"]:
        return {"error": "Cannot skip a required question."}

    # Store the skip with the configured default value.
    # When skip_default is None, the aggregation tool will omit this
    # field from the submission payload entirely.
    if "answers" not in state:
        state["answers"] = {}

    answers = state["answers"]
    answers[question["id"]] = {
        "response": question.get("skip_default"),
        "validated": True,
        "skipped": True,
        "attempts": 0,
    }
    # Re-assign the top-level key so ADK's State class captures the
    # nested mutation in its _delta dict. Without this, append_event
    # won't propagate answer changes to the storage session.
    state["answers"] = answers

    # Advance to the next question and reset tracking fields
    state["current_question_index"] = idx + 1
    state["current_question_validated"] = True
    state["current_question_attempts"] = 0
    state["current_guidance"] = None

    return {
        "status": "skipped",
        "question_id": question["id"],
        "next_index": state["current_question_index"],
    }
