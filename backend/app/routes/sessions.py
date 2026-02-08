"""Route handlers for session management endpoints.

Provides POST /api/sessions for creating new intake sessions and
GET /api/sessions/{session_id}/status for checking session progress.
Sessions are backed by the Google ADK InMemorySessionService, which stores
session state (question progress, answers, submission status) in memory.
"""

import logging
import uuid

from fastapi import APIRouter, HTTPException, Request

from app.models.schemas import (
    CreateSessionRequest,
    CurrentStep,
    SessionInfo,
    SessionStatus,
    StepStatusInfo,
    StepSummary,
)

router = APIRouter(tags=["sessions"])

logger = logging.getLogger("app")

# Consistent app name used for all ADK session operations
APP_NAME = "intake_system"


@router.post("/sessions", status_code=201, response_model=SessionInfo)
async def create_session(
    body: CreateSessionRequest,
    request: Request,
) -> SessionInfo:
    """Creates a new intake session for a specific product.

    Loads the product config from the config service, initializes an ADK session
    with default state (question index at 0, empty answers dict), and returns
    session details to the frontend for initial UI setup.

    Args:
        body: The session creation request containing user_id and product
            (config ID).
        request: The incoming FastAPI request, used to access app state.

    Returns:
        A SessionInfo with the session ID, product metadata, and question counts.

    Raises:
        HTTPException: 404 if the product config is not found.
    """
    config_service = request.app.state.config_service
    session_service = request.app.state.session_service

    config = await config_service.get_config(body.product)
    if config is None:
        raise HTTPException(
            status_code=404,
            detail=f"Product config '{body.product}' not found.",
        )

    questions = config.get("questions", [])
    total_questions = len(questions)
    required_count = sum(1 for q in questions if q.get("required", False))
    optional_count = total_questions - required_count

    steps_raw = config.get("steps", [])
    steps = [
        StepSummary(id=s["id"], name=s["name"])
        for s in steps_raw
    ]

    session_id = str(uuid.uuid4())

    # Initialize session state with all fields the chat endpoint and status
    # endpoint will read from during the conversation
    initial_state = {
        "product": config.get("product", body.product),
        "description": config.get("description", ""),
        "config_id": body.product,
        "config": config,
        "current_question_index": 0,
        "total_questions": total_questions,
        "current_question_validated": False,
        "current_question_attempts": 0,
        "current_guidance": None,
        "answers": {},
        "status": "in_progress",
        "ticket_id": None,
        "ticket_url": None,
        # User identity — collected by the greeter agent before intake questions
        "user_name": None,
        "user_email": None,
    }

    await session_service.create_session(
        app_name=APP_NAME,
        user_id=body.user_id,
        state=initial_state,
        session_id=session_id,
    )

    # Store session_id → user_id mapping so the status endpoint can look up
    # sessions without requiring user_id in the URL
    session_lookup = request.app.state.session_lookup
    session_lookup[session_id] = body.user_id

    logger.info(
        "",
        extra={
            "event_data": {
                "event": "session.created",
                "session_id": session_id,
                "user_id": body.user_id,
                "product": config.get("product", body.product),
                "config_id": body.product,
                "total_questions": total_questions,
            }
        },
    )

    return SessionInfo(
        session_id=session_id,
        product=config.get("product", body.product),
        description=config.get("description", ""),
        total_questions=total_questions,
        required_questions=required_count,
        optional_questions=optional_count,
        steps=steps,
    )


@router.get(
    "/sessions/{session_id}/status",
    response_model=SessionStatus,
)
async def get_session_status(
    session_id: str,
    request: Request,
) -> SessionStatus:
    """Returns current session progress for the given session.

    Computes question progress, step statuses, and submission state from the
    ADK session state. The frontend uses this for progress bars, step indicators,
    and reconnection after page refresh.

    Step status logic:
    - "completed" if all questions in the step are answered
    - "active" if the current question belongs to this step
    - "upcoming" if no questions in this step have been reached yet

    Args:
        session_id: The unique session identifier from the URL path.
        request: The incoming FastAPI request, used to access app state.

    Returns:
        A SessionStatus with full progress details.

    Raises:
        HTTPException: 404 if the session is not found.
    """
    session_service = request.app.state.session_service

    # The ADK session service requires user_id to look up a session, but our
    # API contract only provides session_id. Use the lookup map stored on
    # app state to resolve the user_id for this session.
    session_lookup = request.app.state.session_lookup
    user_id = session_lookup.get(session_id)

    if user_id is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )

    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=user_id,
        session_id=session_id,
    )

    if session is None:
        raise HTTPException(
            status_code=404,
            detail=f"Session '{session_id}' not found.",
        )

    state = session.state
    answers = state.get("answers", {})
    config = state.get("config", {})
    questions = config.get("questions", [])
    steps_config = config.get("steps", [])

    current_question_index = state.get("current_question_index", 0)
    total_questions = state.get("total_questions", len(questions))

    # Count answered questions — either validated or skipped
    questions_answered = _count_answered(answers)
    questions_remaining = total_questions - questions_answered

    session_status = state.get("status", "in_progress")

    # Build step statuses and identify the current step
    current_step = None
    step_statuses = []

    if steps_config:
        current_question_id = _get_question_id_at_index(
            questions, current_question_index
        )

        for step_index, step in enumerate(steps_config):
            step_question_ids = step.get("question_ids", [])
            step_status = _compute_step_status(
                step_question_ids, answers, current_question_id
            )

            step_statuses.append(
                StepStatusInfo(
                    id=step["id"],
                    name=step["name"],
                    status=step_status,
                )
            )

            if step_status == "active":
                current_step = CurrentStep(
                    index=step_index,
                    id=step["id"],
                    name=step["name"],
                )

    return SessionStatus(
        session_id=session_id,
        product=state.get("product", ""),
        description=state.get("description", ""),
        current_question_index=current_question_index,
        total_questions=total_questions,
        questions_answered=questions_answered,
        questions_remaining=questions_remaining,
        status=session_status,
        current_step=current_step,
        steps=step_statuses,
        ticket_id=state.get("ticket_id"),
        ticket_url=state.get("ticket_url"),
    )


# =============================================================================
# Helper functions
# =============================================================================


def _count_answered(answers: dict) -> int:
    """Counts the number of answered questions from the answers state dict.

    A question is considered answered if its entry has validated=True or
    skipped=True. Raw entries without either flag are not counted.

    Args:
        answers: The session state answers dict. Keys are question IDs,
            values are dicts with answer metadata.

    Returns:
        The number of answered questions.
    """
    count = 0
    for answer in answers.values():
        if isinstance(answer, dict):
            if answer.get("validated") or answer.get("skipped"):
                count += 1
        else:
            # Simple value means the question was answered directly
            count += 1
    return count


def _get_question_id_at_index(
    questions: list[dict],
    index: int,
) -> str | None:
    """Returns the question ID at the given index, or None if out of range.

    Args:
        questions: The list of question dicts from the config.
        index: Zero-based question index.

    Returns:
        The question ID string, or None if the index is out of bounds.
    """
    if 0 <= index < len(questions):
        return questions[index].get("id")
    return None


def _compute_step_status(
    step_question_ids: list[str],
    answers: dict,
    current_question_id: str | None,
) -> str:
    """Computes the status of a step based on answer progress.

    A step is "completed" if all its questions have been answered, "active" if
    the current question belongs to it, and "upcoming" otherwise.

    Args:
        step_question_ids: Question IDs that belong to this step.
        answers: The session answers dict.
        current_question_id: The ID of the question the user is currently on.

    Returns:
        One of "completed", "active", or "upcoming".
    """
    if not step_question_ids:
        return "upcoming"

    # Check if the current question is in this step
    is_active = current_question_id in step_question_ids

    # Check if all questions in this step are answered
    all_answered = all(
        _is_question_answered(qid, answers) for qid in step_question_ids
    )

    if all_answered:
        return "completed"
    if is_active:
        return "active"
    return "upcoming"


def _is_question_answered(question_id: str, answers: dict) -> bool:
    """Checks whether a specific question has been answered.

    Args:
        question_id: The question ID to check.
        answers: The session answers dict.

    Returns:
        True if the question has a validated or skipped answer.
    """
    answer = answers.get(question_id)
    if answer is None:
        return False
    if isinstance(answer, dict):
        return bool(answer.get("validated") or answer.get("skipped"))
    return True
