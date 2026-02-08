"""Route handlers for session management endpoints.

Provides POST /api/sessions for creating new intake sessions and
GET /api/sessions/{session_id}/status for checking session progress.
"""

from fastapi import APIRouter

router = APIRouter(tags=["sessions"])


@router.post("/sessions", status_code=201)
async def create_session() -> dict:
    """Creates a new intake session for a specific product.

    Loads the product config, initializes an ADK session with default state,
    and returns session details to the frontend.

    Returns:
        A dict with session_id, product name, and question counts.
    """
    # TODO(Task 3.0): Implement session creation with ADK InMemorySessionService
    return {"session_id": "placeholder", "product": "placeholder"}


@router.get("/sessions/{session_id}/status")
async def get_session_status(session_id: str) -> dict:
    """Returns current session progress for the given session.

    Computes question progress, step statuses, and submission state from
    the backend session state. Used by the frontend for progress bars and
    reconnection.

    Args:
        session_id: The unique session identifier.

    Returns:
        A dict with session progress details including questions answered,
        current step, and submission status.
    """
    # TODO(Task 3.0): Implement session status from ADK session state
    return {"session_id": session_id, "status": "placeholder"}
