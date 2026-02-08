"""Tests for the GET /api/configs endpoint.

Verifies that the config endpoint returns the correct catalog format,
includes both enabled and disabled configs, handles empty catalogs,
and returns the correct response schema.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


class MockConfigService:
    """Fake config service that returns canned config lists for testing.

    Args:
        configs: The list of config summary dicts to return from list_configs().
    """

    def __init__(self, configs: list[dict] | None = None) -> None:
        self.configs = configs or []

    async def list_configs(self) -> list[dict]:
        """Returns the canned config list.

        Returns:
            The list of config dicts provided at construction.
        """
        return self.configs

    async def get_config(self, config_id: str) -> dict | None:
        """Returns None — not used by the configs endpoint.

        Args:
            config_id: Ignored.

        Returns:
            None.
        """
        return None


def _make_config_summary(
    config_id: str = "test_product",
    product: str = "Test Product",
    enabled: bool = True,
    platform_type: str = "jira",
    question_count: int = 3,
    required_count: int = 2,
    optional_count: int = 1,
) -> dict:
    """Builds a config summary dict matching what FileConfigService returns.

    Args:
        config_id: The config identifier.
        product: Product display name.
        enabled: Whether the config is active.
        platform_type: Target platform type.
        question_count: Total question count.
        required_count: Required question count.
        optional_count: Optional question count.

    Returns:
        A config summary dict.
    """
    return {
        "id": config_id,
        "product": product,
        "description": f"Description for {product}",
        "icon": "sparkles",
        "enabled": enabled,
        "platform_type": platform_type,
        "question_count": question_count,
        "required_count": required_count,
        "optional_count": optional_count,
        "steps": [
            {"id": "step1", "name": "Step One"},
            {"id": "step2", "name": "Step Two"},
        ],
    }


@pytest.fixture
def _setup_mock_config_service():
    """Fixture that saves and restores the original config service on app state."""
    original = getattr(app.state, "config_service", None)
    yield
    if original is not None:
        app.state.config_service = original


@pytest.mark.asyncio
async def test_list_configs_returns_200(_setup_mock_config_service) -> None:
    """GET /api/configs returns 200 with a configs list."""
    app.state.config_service = MockConfigService([_make_config_summary()])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/configs")

    assert response.status_code == 200
    data = response.json()
    assert "configs" in data
    assert len(data["configs"]) == 1


@pytest.mark.asyncio
async def test_list_configs_includes_all_fields(_setup_mock_config_service) -> None:
    """Response includes all ConfigSummary fields with correct values."""
    summary = _make_config_summary(
        config_id="alpha",
        product="Alpha Product",
        question_count=5,
        required_count=3,
        optional_count=2,
    )
    app.state.config_service = MockConfigService([summary])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/configs")

    config = response.json()["configs"][0]
    assert config["id"] == "alpha"
    assert config["product"] == "Alpha Product"
    assert config["description"] == "Description for Alpha Product"
    assert config["icon"] == "sparkles"
    assert config["enabled"] is True
    assert config["platform_type"] == "jira"
    assert config["question_count"] == 5
    assert config["required_count"] == 3
    assert config["optional_count"] == 2
    assert len(config["steps"]) == 2
    assert config["steps"][0]["id"] == "step1"
    assert config["steps"][1]["name"] == "Step Two"


@pytest.mark.asyncio
async def test_list_configs_includes_enabled_and_disabled(
    _setup_mock_config_service,
) -> None:
    """Both enabled and disabled configs appear in the response."""
    configs = [
        _make_config_summary(config_id="enabled", product="Enabled", enabled=True),
        _make_config_summary(config_id="disabled", product="Disabled", enabled=False),
    ]
    app.state.config_service = MockConfigService(configs)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/configs")

    data = response.json()
    assert len(data["configs"]) == 2

    enabled_config = next(c for c in data["configs"] if c["id"] == "enabled")
    disabled_config = next(c for c in data["configs"] if c["id"] == "disabled")
    assert enabled_config["enabled"] is True
    assert disabled_config["enabled"] is False


@pytest.mark.asyncio
async def test_list_configs_empty_catalog(_setup_mock_config_service) -> None:
    """Empty catalog returns 200 with an empty configs list."""
    app.state.config_service = MockConfigService([])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/configs")

    assert response.status_code == 200
    assert response.json()["configs"] == []


@pytest.mark.asyncio
async def test_list_configs_response_matches_schema(
    _setup_mock_config_service,
) -> None:
    """Response structure matches ConfigListResponse schema."""
    app.state.config_service = MockConfigService([_make_config_summary()])

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/configs")

    data = response.json()

    # Top level has exactly the "configs" key
    assert set(data.keys()) == {"configs"}

    # Each config has all expected fields
    expected_fields = {
        "id", "product", "description", "icon", "enabled",
        "platform_type", "question_count", "required_count",
        "optional_count", "steps",
    }
    for config in data["configs"]:
        assert set(config.keys()) == expected_fields
