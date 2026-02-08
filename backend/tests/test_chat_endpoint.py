"""Tests for the POST /api/chat/{session_id} SSE streaming endpoint.

Verifies SSE stream format, message event emission, error handling,
ui_control events for dropdown questions, progress events after question
advance, step_change events, and the [DONE] terminator.
"""

import json
import os

import pytest
import pytest_asyncio
from google.adk.sessions import InMemorySessionService
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.routes.sessions import APP_NAME


def _make_full_config(
    num_questions: int = 3,
    num_required: int = 2,
    with_steps: bool = True,
    with_dropdown: bool = False,
) -> dict:
    """Builds a full config dict for chat endpoint testing.

    Args:
        num_questions: Total number of questions.
        num_required: How many are required.
        with_steps: Whether to include step definitions.
        with_dropdown: Whether to make the second question a dropdown.

    Returns:
        A full config dict.
    """
    questions = []
    for i in range(num_questions):
        is_required = i < num_required
        question = {
            "id": f"q{i + 1}",
            "text": f"Question {i + 1}?",
            "type": "text",
            "required": is_required,
            "platform_field": f"field_{i + 1}",
            "criteria": {"guideline": f"Answer question {i + 1} clearly."},
        }
        if not is_required:
            question["skip_default"] = "N/A"
        questions.append(question)

    # Optionally make q2 a dropdown
    if with_dropdown and num_questions >= 2:
        questions[1] = {
            "id": "q2",
            "text": "Select a priority level:",
            "type": "dropdown",
            "required": True,
            "platform_field": "priority",
            "criteria": {"guideline": "Select the appropriate priority."},
            "options": [
                {"label": "High", "value": "high"},
                {"label": "Medium", "value": "medium"},
                {"label": "Low", "value": "low"},
            ],
        }

    steps = []
    if with_steps and num_questions > 1:
        mid = max(1, num_questions // 2)
        steps = [
            {
                "id": "step_a",
                "name": "Step A",
                "description": "First step",
                "question_ids": [f"q{i + 1}" for i in range(mid)],
            },
            {
                "id": "step_b",
                "name": "Step B",
                "description": "Second step",
                "question_ids": [f"q{i + 1}" for i in range(mid, num_questions)],
            },
        ]

    return {
        "id": "test_product",
        "product": "Test Product",
        "description": "Test intake",
        "platform": {"type": "test", "config": {}},
        "questions": questions,
        "steps": steps,
    }


class MockConfigService:
    """Fake config service for chat endpoint tests.

    Args:
        configs: Dict mapping config_id to full config dicts.
    """

    def __init__(self, configs: dict[str, dict] | None = None) -> None:
        self.configs = configs or {}

    async def list_configs(self) -> list[dict]:
        """Returns empty list.

        Returns:
            Empty list.
        """
        return []

    async def get_config(self, config_id: str) -> dict | None:
        """Returns the config for the given ID.

        Args:
            config_id: The config identifier.

        Returns:
            Full config dict or None.
        """
        return self.configs.get(config_id)


def _parse_sse_events(content: str) -> list[dict | str]:
    """Parses SSE stream content into a list of event dicts and raw strings.

    Args:
        content: The raw SSE stream content.

    Returns:
        A list where each item is either a parsed JSON dict or the raw
        string "[DONE]" for the terminator.
    """
    events = []
    for line in content.strip().split("\n"):
        line = line.strip()
        if line.startswith("data: "):
            payload = line[6:]
            if payload == "[DONE]":
                events.append("[DONE]")
            else:
                events.append(json.loads(payload))
    return events


@pytest_asyncio.fixture
async def _setup_chat_services():
    """Sets up fresh services with a session pre-created for chat testing."""
    original_config = getattr(app.state, "config_service", None)
    original_session = getattr(app.state, "session_service", None)
    original_lookup = getattr(app.state, "session_lookup", None)
    original_env = os.environ.get("USE_MOCK_AGENT")

    # Force mock agent mode for tests
    os.environ["USE_MOCK_AGENT"] = "true"

    app.state.session_service = InMemorySessionService()
    app.state.session_lookup = {}

    yield

    if original_config is not None:
        app.state.config_service = original_config
    if original_session is not None:
        app.state.session_service = original_session
    if original_lookup is not None:
        app.state.session_lookup = original_lookup
    if original_env is not None:
        os.environ["USE_MOCK_AGENT"] = original_env
    elif "USE_MOCK_AGENT" in os.environ:
        del os.environ["USE_MOCK_AGENT"]


async def _create_session_for_test(
    config: dict,
    user_id: str = "user1",
) -> str:
    """Helper to create a session via the API for chat testing.

    Args:
        config: The full config dict to use.
        user_id: The user ID for the session.

    Returns:
        The session_id string.
    """
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/sessions",
            json={"user_id": user_id, "product": "test_product"},
        )

    return resp.json()["session_id"]


# =============================================================================
# SSE stream format tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_returns_sse_stream(_setup_chat_services) -> None:
    """POST /api/chat/{id} returns a streaming SSE response."""
    config = _make_full_config()
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "My answer", "user_id": "user1"},
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")


@pytest.mark.asyncio
async def test_chat_stream_ends_with_done(_setup_chat_services) -> None:
    """SSE stream always ends with data: [DONE]."""
    config = _make_full_config()
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "My answer", "user_id": "user1"},
        )

    events = _parse_sse_events(response.text)
    assert events[-1] == "[DONE]"


@pytest.mark.asyncio
async def test_chat_stream_all_events_are_data_lines(
    _setup_chat_services,
) -> None:
    """Every line in the SSE stream starts with 'data: '."""
    config = _make_full_config()
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "My answer", "user_id": "user1"},
        )

    for line in response.text.strip().split("\n"):
        line = line.strip()
        if line:
            assert line.startswith("data: "), f"Line does not start with 'data: ': {line}"


# =============================================================================
# Message event tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_emits_message_events(_setup_chat_services) -> None:
    """Chat stream includes message events with text content."""
    config = _make_full_config()
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "My answer", "user_id": "user1"},
        )

    events = _parse_sse_events(response.text)
    message_events = [e for e in events if isinstance(e, dict) and e.get("type") == "message"]
    assert len(message_events) >= 1

    # All message events should have content
    for msg in message_events:
        assert "content" in msg
        assert isinstance(msg["content"], str)
        assert len(msg["content"]) > 0


# =============================================================================
# Error handling tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_returns_404_for_invalid_session(
    _setup_chat_services,
) -> None:
    """POST /api/chat/{id} returns 404 for a nonexistent session."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/chat/nonexistent-session-id",
            json={"message": "Hello", "user_id": "user1"},
        )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# =============================================================================
# Progress event tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_emits_progress_event(_setup_chat_services) -> None:
    """Chat stream includes a progress event after question advance."""
    config = _make_full_config(num_questions=3)
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "My answer", "user_id": "user1"},
        )

    events = _parse_sse_events(response.text)
    progress_events = [e for e in events if isinstance(e, dict) and e.get("type") == "progress"]

    assert len(progress_events) == 1
    progress = progress_events[0]
    assert progress["current_question_index"] == 1
    assert progress["total_questions"] == 3
    assert progress["questions_answered"] == 1
    assert progress["questions_remaining"] == 2


@pytest.mark.asyncio
async def test_chat_progress_advances_across_turns(
    _setup_chat_services,
) -> None:
    """Multiple chat turns advance progress correctly."""
    config = _make_full_config(num_questions=3, num_required=3)
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Answer first question
        resp1 = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "Answer 1", "user_id": "user1"},
        )
        # Answer second question
        resp2 = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "Answer 2", "user_id": "user1"},
        )

    events2 = _parse_sse_events(resp2.text)
    progress_events = [e for e in events2 if isinstance(e, dict) and e.get("type") == "progress"]

    assert len(progress_events) == 1
    assert progress_events[0]["questions_answered"] == 2
    assert progress_events[0]["questions_remaining"] == 1


# =============================================================================
# UI control event tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_emits_ui_control_for_dropdown(
    _setup_chat_services,
) -> None:
    """Chat stream emits ui_control event when next question is a dropdown."""
    config = _make_full_config(num_questions=3, with_dropdown=True)
    session_id = await _create_session_for_test(config)

    # Answer q1 — this should advance to q2 which is a dropdown
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "Answer to q1", "user_id": "user1"},
        )

    events = _parse_sse_events(response.text)
    ui_events = [e for e in events if isinstance(e, dict) and e.get("type") == "ui_control"]

    assert len(ui_events) == 1
    ui_event = ui_events[0]
    assert ui_event["control"] == "dropdown"
    assert len(ui_event["options"]) == 3
    assert ui_event["options"][0]["label"] == "High"
    assert ui_event["options"][0]["value"] == "high"
    assert ui_event["required"] is True


# =============================================================================
# Step change event tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_emits_step_change_event(_setup_chat_services) -> None:
    """Chat stream emits step_change when question moves to a new step."""
    # Config with 2 questions: q1 in step_a, q2 in step_b
    config = _make_full_config(
        num_questions=2, num_required=2, with_steps=True,
    )
    session_id = await _create_session_for_test(config)

    # Answer q1 — should advance to q2 which is in step_b
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "Answer 1", "user_id": "user1"},
        )

    events = _parse_sse_events(response.text)
    step_events = [e for e in events if isinstance(e, dict) and e.get("type") == "step_change"]

    assert len(step_events) == 1
    step_event = step_events[0]
    assert step_event["step_id"] == "step_b"
    assert step_event["step_name"] == "Step B"
    assert step_event["step_index"] == 1


# =============================================================================
# Tool call event tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_emits_tool_call_events(_setup_chat_services) -> None:
    """Mock agent emits tool_call events for store_answer and advance_question."""
    config = _make_full_config()
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "Answer", "user_id": "user1"},
        )

    events = _parse_sse_events(response.text)
    tool_events = [e for e in events if isinstance(e, dict) and e.get("type") == "tool_call"]

    tool_names = [e["name"] for e in tool_events]
    assert "store_answer" in tool_names
    assert "advance_question" in tool_names


# =============================================================================
# Trace ID tests
# =============================================================================


@pytest.mark.asyncio
async def test_chat_returns_trace_id_header(_setup_chat_services) -> None:
    """Response includes an X-Trace-Id header."""
    config = _make_full_config()
    session_id = await _create_session_for_test(config)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/api/chat/{session_id}",
            json={"message": "Answer", "user_id": "user1"},
        )

    trace_id = response.headers.get("x-trace-id")
    assert trace_id is not None
    assert trace_id.startswith("tr-")
    assert len(trace_id) == 15  # "tr-" + 12 hex chars
