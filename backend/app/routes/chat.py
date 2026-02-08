"""Route handler for the chat SSE streaming endpoint.

Provides POST /api/chat/{session_id} which accepts a user message and returns
a streaming SSE response with agent replies, UI control signals, progress
updates, and submission results.
"""

from fastapi import APIRouter

router = APIRouter(tags=["chat"])


@router.post("/chat/{session_id}")
async def chat(session_id: str) -> dict:
    """Sends a user message and receives a streaming SSE response.

    Accepts a user message, passes it through the ADK agent runner, and
    streams back SSE events as the agents process the message. Event types
    include: message, ui_control, progress, step_change, tool_call,
    submission_result, and error.

    Args:
        session_id: The unique session identifier.

    Returns:
        A StreamingResponse with media_type="text/event-stream".
        (Currently returns a placeholder dict until Task 4.0.)
    """
    # TODO(Task 4.0): Implement SSE streaming with ADK agent runner
    return {"session_id": session_id, "status": "placeholder"}
