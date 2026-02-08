"""Tests for FileConfigService.

Verifies that the filesystem-based config service correctly loads YAML configs,
validates them against the IntakeConfig Pydantic model, handles missing
directories and invalid files gracefully, and includes disabled configs in
the catalog.
"""

import os
import tempfile

import pytest
import yaml

from app.services.config_service import FileConfigService


def _make_valid_config(
    product: str = "Test Product",
    enabled: bool = True,
    platform_type: str = "jira",
) -> dict:
    """Builds a minimal valid intake config dict for testing.

    Args:
        product: The product display name.
        enabled: Whether the config is enabled.
        platform_type: The platform type ("jira", "servicenow", "webhook", "test").

    Returns:
        A dict that passes IntakeConfig Pydantic validation.
    """
    platform_configs = {
        "jira": {
            "project_key": "TEST",
            "issue_type": "Task",
            "base_url": "https://test.atlassian.net",
        },
        "servicenow": {"instance": "test.service-now.com", "table": "sc_request"},
        "webhook": {"url": "https://example.com/webhook"},
        "test": {},
    }

    return {
        "product": product,
        "enabled": enabled,
        "platform": {
            "type": platform_type,
            "config": platform_configs.get(platform_type, {}),
        },
        "questions": [
            {
                "id": "q1",
                "text": "What is the business problem?",
                "type": "text",
                "required": True,
                "platform_field": "description",
                "criteria": {
                    "guideline": "Describe the business problem clearly.",
                },
            },
            {
                "id": "q2",
                "text": "Any additional notes?",
                "type": "text",
                "required": False,
                "platform_field": "custom_field_001",
                "skip_default": "None provided",
                "criteria": {
                    "guideline": "Optional additional context.",
                },
            },
        ],
        "steps": [
            {
                "id": "main",
                "name": "Main Questions",
                "question_ids": ["q1", "q2"],
            },
        ],
    }


def _write_yaml(directory: str, filename: str, data: dict) -> str:
    """Writes a dict as a YAML file in the given directory.

    Args:
        directory: Path to the directory to write into.
        filename: Name of the YAML file to create.
        data: Dict to serialize as YAML.

    Returns:
        The full path to the created file.
    """
    filepath = os.path.join(directory, filename)
    with open(filepath, "w") as f:
        yaml.dump(data, f)
    return filepath


@pytest.mark.asyncio
async def test_list_configs_with_valid_yaml() -> None:
    """Valid YAML config returns correct summary fields."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_data = _make_valid_config(product="Alpha Product")
        _write_yaml(tmpdir, "product_alpha.yaml", config_data)

        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        assert len(configs) == 1
        config = configs[0]
        assert config["id"] == "product_alpha"
        assert config["product"] == "Alpha Product"
        assert config["enabled"] is True
        assert config["platform_type"] == "jira"
        assert config["question_count"] == 2
        assert config["required_count"] == 1
        assert config["optional_count"] == 1
        assert len(config["steps"]) == 1
        assert config["steps"][0]["id"] == "main"
        assert config["steps"][0]["name"] == "Main Questions"


@pytest.mark.asyncio
async def test_list_configs_missing_directory() -> None:
    """Missing config directory returns empty list without crashing."""
    service = FileConfigService(config_dir="/nonexistent/path/configs")
    configs = await service.list_configs()

    assert configs == []


@pytest.mark.asyncio
async def test_list_configs_invalid_yaml_excluded() -> None:
    """Invalid YAML file is excluded from results and does not crash."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Write a valid config
        valid_data = _make_valid_config(product="Good Config")
        _write_yaml(tmpdir, "good_config.yaml", valid_data)

        # Write an invalid YAML file (not a dict)
        invalid_path = os.path.join(tmpdir, "bad_config.yaml")
        with open(invalid_path, "w") as f:
            f.write("just a string, not a yaml dict")

        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        # Only the valid config should be returned
        assert len(configs) == 1
        assert configs[0]["product"] == "Good Config"


@pytest.mark.asyncio
async def test_list_configs_pydantic_validation_failure_excluded() -> None:
    """Config that fails Pydantic validation is excluded from results."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Write a config missing required 'questions' field
        bad_data = {
            "product": "Bad Product",
            "platform": {"type": "jira", "config": {"project_key": "X", "issue_type": "Task", "base_url": "https://x.com"}},
            # No 'questions' field — Pydantic will reject this
        }
        _write_yaml(tmpdir, "bad_product.yaml", bad_data)

        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        assert len(configs) == 0


@pytest.mark.asyncio
async def test_list_configs_disabled_included() -> None:
    """Disabled configs are included in the catalog (frontend shows 'Coming Soon')."""
    with tempfile.TemporaryDirectory() as tmpdir:
        enabled_data = _make_valid_config(product="Enabled", enabled=True)
        disabled_data = _make_valid_config(product="Disabled", enabled=False)

        _write_yaml(tmpdir, "enabled.yaml", enabled_data)
        _write_yaml(tmpdir, "disabled.yaml", disabled_data)

        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        assert len(configs) == 2
        products = {c["product"] for c in configs}
        assert "Enabled" in products
        assert "Disabled" in products

        disabled_config = next(c for c in configs if c["product"] == "Disabled")
        assert disabled_config["enabled"] is False


@pytest.mark.asyncio
async def test_list_configs_sorted_by_filename() -> None:
    """Configs are returned in alphabetical order by filename."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _write_yaml(tmpdir, "zebra.yaml", _make_valid_config(product="Zebra"))
        _write_yaml(tmpdir, "alpha.yaml", _make_valid_config(product="Alpha"))

        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        assert len(configs) == 2
        assert configs[0]["id"] == "alpha"
        assert configs[1]["id"] == "zebra"


@pytest.mark.asyncio
async def test_get_config_existing() -> None:
    """get_config returns full config dict for an existing config ID."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_data = _make_valid_config(product="My Product")
        _write_yaml(tmpdir, "my_product.yaml", config_data)

        service = FileConfigService(config_dir=tmpdir)
        result = await service.get_config("my_product")

        assert result is not None
        assert result["id"] == "my_product"
        assert result["product"] == "My Product"
        assert "questions" in result
        assert "platform" in result


@pytest.mark.asyncio
async def test_get_config_nonexistent() -> None:
    """get_config returns None for a config ID that doesn't exist."""
    with tempfile.TemporaryDirectory() as tmpdir:
        service = FileConfigService(config_dir=tmpdir)
        result = await service.get_config("nonexistent")

        assert result is None


@pytest.mark.asyncio
async def test_get_config_yml_extension() -> None:
    """get_config supports .yml extension as well as .yaml."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_data = _make_valid_config(product="YML Product")
        _write_yaml(tmpdir, "yml_product.yml", config_data)

        service = FileConfigService(config_dir=tmpdir)
        result = await service.get_config("yml_product")

        assert result is not None
        assert result["product"] == "YML Product"


@pytest.mark.asyncio
async def test_list_configs_no_steps() -> None:
    """Config without steps returns empty steps list."""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_data = _make_valid_config(product="No Steps")
        del config_data["steps"]
        _write_yaml(tmpdir, "no_steps.yaml", config_data)

        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        assert len(configs) == 1
        assert configs[0]["steps"] == []


@pytest.mark.asyncio
async def test_list_configs_empty_directory() -> None:
    """Empty config directory returns empty list."""
    with tempfile.TemporaryDirectory() as tmpdir:
        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        assert configs == []


@pytest.mark.asyncio
async def test_list_configs_skips_non_yaml_files() -> None:
    """Non-YAML files in the config directory are ignored."""
    with tempfile.TemporaryDirectory() as tmpdir:
        _write_yaml(tmpdir, "valid.yaml", _make_valid_config())

        # Create a non-YAML file
        with open(os.path.join(tmpdir, "readme.txt"), "w") as f:
            f.write("This is not a config file")

        service = FileConfigService(config_dir=tmpdir)
        configs = await service.list_configs()

        assert len(configs) == 1
