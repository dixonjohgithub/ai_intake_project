"""Tests for session management endpoints.

Covers POST /api/sessions (session creation) and GET /api/sessions/{id}/status
(session progress). Uses mock config and session services to test endpoint
logic in isolation.
"""

import pytest
import pytest_asyncio
from google.adk.sessions import InMemorySessionService
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.routes.sessions import APP_NAME


def _make_full_config(
    product: str = "Test Product",
    config_id: str = "test_product",
    num_questions: int = 3,
    num_required: int = 2,
    with_steps: bool = True,
) -> dict:
    """Builds a full config dict matching what FileConfigService.get_config returns.

    Args:
        product: Product display name.
        config_id: Config identifier.
        num_questions: Total number of questions to generate.
        num_required: How many of those questions are required.
        with_steps: Whether to include step definitions.

    Returns:
        A full config dict with id, product, questions, steps, and platform.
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

    steps = []
    if with_steps and num_questions > 0:
        # Put first half of questions in step 1, rest in step 2
        mid = max(1, num_questions // 2)
        steps = [
            {
                "id": "basics",
                "name": "Basic Info",
                "question_ids": [f"q{i + 1}" for i in range(mid)],
            },
            {
                "id": "details",
                "name": "Details",
                "question_ids": [f"q{i + 1}" for i in range(mid, num_questions)],
            },
        ]

    return {
        "id": config_id,
        "product": product,
        "description": f"{product} intake form",
        "icon": "sparkles",
        "enabled": True,
        "platform": {"type": "test", "config": {}},
        "questions": questions,
        "steps": steps,
    }


class MockConfigService:
    """Fake config service that returns canned configs for testing.

    Args:
        configs: Dict mapping config_id to full config dicts.
    """

    def __init__(self, configs: dict[str, dict] | None = None) -> None:
        self.configs = configs or {}

    async def list_configs(self) -> list[dict]:
        """Returns empty list — not used by session endpoints.

        Returns:
            An empty list.
        """
        return []

    async def get_config(self, config_id: str) -> dict | None:
        """Returns the config for the given ID, or None if not found.

        Args:
            config_id: The config identifier to look up.

        Returns:
            The full config dict or None.
        """
        return self.configs.get(config_id)


@pytest_asyncio.fixture
async def _setup_services():
    """Fixture that sets up fresh mock services for each test.

    Saves and restores original app state after each test to avoid
    cross-test contamination.
    """
    original_config = getattr(app.state, "config_service", None)
    original_session = getattr(app.state, "session_service", None)
    original_lookup = getattr(app.state, "session_lookup", None)

    app.state.session_service = InMemorySessionService()
    app.state.session_lookup = {}

    yield

    if original_config is not None:
        app.state.config_service = original_config
    if original_session is not None:
        app.state.session_service = original_session
    if original_lookup is not None:
        app.state.session_lookup = original_lookup


# =============================================================================
# POST /api/sessions tests
# =============================================================================


@pytest.mark.asyncio
async def test_create_session_returns_201(_setup_services) -> None:
    """POST /api/sessions returns 201 with session info."""
    config = _make_full_config()
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )

    assert response.status_code == 201
    data = response.json()
    assert "session_id" in data
    assert data["product"] == "Test Product"
    assert data["total_questions"] == 3
    assert data["required_questions"] == 2
    assert data["optional_questions"] == 1


@pytest.mark.asyncio
async def test_create_session_returns_404_for_unknown_product(
    _setup_services,
) -> None:
    """POST /api/sessions returns 404 when the product config doesn't exist."""
    app.state.config_service = MockConfigService({})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "nonexistent"},
        )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_create_session_initializes_state_correctly(
    _setup_services,
) -> None:
    """Session state is initialized with correct default values."""
    config = _make_full_config(num_questions=4, num_required=3)
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )

    session_id = response.json()["session_id"]

    # Retrieve the session and check its state
    session = await app.state.session_service.get_session(
        app_name=APP_NAME,
        user_id="user1",
        session_id=session_id,
    )

    assert session is not None
    state = session.state
    assert state["product"] == "Test Product"
    assert state["current_question_index"] == 0
    assert state["total_questions"] == 4
    assert state["current_question_validated"] is False
    assert state["current_question_attempts"] == 0
    assert state["current_guidance"] is None
    assert state["answers"] == {}
    assert state["status"] == "in_progress"
    assert state["ticket_id"] is None
    assert state["ticket_url"] is None


@pytest.mark.asyncio
async def test_create_session_includes_steps(_setup_services) -> None:
    """Session creation response includes step summaries from the config."""
    config = _make_full_config(with_steps=True)
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )

    data = response.json()
    assert len(data["steps"]) == 2
    assert data["steps"][0]["id"] == "basics"
    assert data["steps"][1]["name"] == "Details"


@pytest.mark.asyncio
async def test_create_session_no_steps(_setup_services) -> None:
    """Session creation works when config has no steps defined."""
    config = _make_full_config(with_steps=False)
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )

    assert response.status_code == 201
    assert response.json()["steps"] == []


@pytest.mark.asyncio
async def test_create_session_populates_lookup(_setup_services) -> None:
    """Session creation adds the session to the lookup map."""
    config = _make_full_config()
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )

    session_id = response.json()["session_id"]
    assert app.state.session_lookup[session_id] == "user1"


# =============================================================================
# GET /api/sessions/{session_id}/status tests
# =============================================================================


@pytest.mark.asyncio
async def test_get_status_returns_correct_progress(_setup_services) -> None:
    """GET /api/sessions/{id}/status returns correct initial progress."""
    config = _make_full_config(num_questions=3, num_required=2)
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Create session first
        create_resp = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )
        session_id = create_resp.json()["session_id"]

        # Get status
        status_resp = await client.get(f"/api/sessions/{session_id}/status")

    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["session_id"] == session_id
    assert data["product"] == "Test Product"
    assert data["current_question_index"] == 0
    assert data["total_questions"] == 3
    assert data["questions_answered"] == 0
    assert data["questions_remaining"] == 3
    assert data["status"] == "in_progress"
    assert data["ticket_id"] is None
    assert data["ticket_url"] is None


@pytest.mark.asyncio
async def test_get_status_returns_404_for_invalid_session(
    _setup_services,
) -> None:
    """GET /api/sessions/{id}/status returns 404 for a nonexistent session."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/sessions/nonexistent-id/status")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_status_step_statuses_computed_correctly(
    _setup_services,
) -> None:
    """Step statuses are correctly computed based on answer progress."""
    config = _make_full_config(num_questions=4, num_required=4, with_steps=True)
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Create session
        create_resp = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )
        session_id = create_resp.json()["session_id"]

    # Modify internal storage directly — get_session returns a merged copy,
    # so mutations on the returned object don't persist
    internal = app.state.session_service.sessions[APP_NAME]["user1"][session_id]
    internal.state["answers"] = {
        "q1": {"value": "Answer 1", "validated": True},
        "q2": {"value": "Answer 2", "validated": True},
    }
    # Move to q3 (first question in step "details")
    internal.state["current_question_index"] = 2

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        status_resp = await client.get(f"/api/sessions/{session_id}/status")

    data = status_resp.json()
    assert data["questions_answered"] == 2
    assert data["questions_remaining"] == 2

    # Step "basics" should be completed (q1, q2 both answered)
    basics_step = next(s for s in data["steps"] if s["id"] == "basics")
    assert basics_step["status"] == "completed"

    # Step "details" should be active (q3 is the current question)
    details_step = next(s for s in data["steps"] if s["id"] == "details")
    assert details_step["status"] == "active"

    # Current step should be "details"
    assert data["current_step"] is not None
    assert data["current_step"]["id"] == "details"
    assert data["current_step"]["index"] == 1


@pytest.mark.asyncio
async def test_get_status_no_steps_returns_empty(_setup_services) -> None:
    """Status response has empty steps when config has no steps."""
    config = _make_full_config(with_steps=False)
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_resp = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )
        session_id = create_resp.json()["session_id"]
        status_resp = await client.get(f"/api/sessions/{session_id}/status")

    data = status_resp.json()
    assert data["steps"] == []
    assert data["current_step"] is None


@pytest.mark.asyncio
async def test_get_status_submitted_session(_setup_services) -> None:
    """Status response reflects submitted state with ticket info."""
    config = _make_full_config(num_questions=2, num_required=2)
    app.state.config_service = MockConfigService({"test_product": config})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_resp = await client.post(
            "/api/sessions",
            json={"user_id": "user1", "product": "test_product"},
        )
        session_id = create_resp.json()["session_id"]

    # Modify internal storage directly to simulate a submitted session
    internal = app.state.session_service.sessions[APP_NAME]["user1"][session_id]
    internal.state["answers"] = {
        "q1": {"value": "Answer 1", "validated": True},
        "q2": {"value": "Answer 2", "validated": True},
    }
    internal.state["status"] = "submitted"
    internal.state["ticket_id"] = "TEST-123"
    internal.state["ticket_url"] = "https://test.atlassian.net/browse/TEST-123"

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        status_resp = await client.get(f"/api/sessions/{session_id}/status")

    data = status_resp.json()
    assert data["status"] == "submitted"
    assert data["ticket_id"] == "TEST-123"
    assert data["ticket_url"] == "https://test.atlassian.net/browse/TEST-123"
    assert data["questions_answered"] == 2
    assert data["questions_remaining"] == 0
