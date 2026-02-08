"""Tests for the actual YAML configuration files in backend/app/configs/.

Validates that all config files exist, parse correctly against the Pydantic
IntakeConfig model, and meet the expected structure: exactly 1 enabled config
with 8 questions and 11 disabled placeholder configs with empty question lists.
"""

import os

import pytest

from app.agents.tools.config_loader import load_all_configs, load_config
from app.models.intake_config import IntakeConfig

# Path to the real configs directory — resolved relative to this test file
CONFIGS_DIR = os.path.join(os.path.dirname(__file__), "..", "app", "configs")

# The single enabled config
ENABLED_CONFIG = "product_feature_intake"

# All 11 disabled placeholder configs
DISABLED_CONFIGS = [
    "analytics_support",
    "api_integration",
    "automation_intake",
    "cloud_infrastructure",
    "compliance_review",
    "data_engineering",
    "genai_idea",
    "performance_optimization",
    "request_support",
    "security_review",
    "ux_research",
]

ALL_CONFIGS = [ENABLED_CONFIG] + DISABLED_CONFIGS

TEMPLATE_FILE = "_template.yaml"


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------


def _load_enabled_config() -> IntakeConfig:
    """Loads and returns the single enabled config for reuse across tests."""
    filepath = os.path.join(CONFIGS_DIR, f"{ENABLED_CONFIG}.yaml")
    return load_config(filepath)


# ---------------------------------------------------------------------------
# File existence tests
# ---------------------------------------------------------------------------


class TestConfigFilesExist:
    """Verifies that all expected YAML files are present on disk."""

    @pytest.mark.parametrize("config_name", ALL_CONFIGS)
    def test_config_file_exists(self, config_name: str) -> None:
        """Each expected config file exists with a .yaml extension."""
        filepath = os.path.join(CONFIGS_DIR, f"{config_name}.yaml")
        assert os.path.isfile(filepath), f"Missing config file: {filepath}"

    def test_template_file_exists(self) -> None:
        """The _template.yaml reference file exists."""
        filepath = os.path.join(CONFIGS_DIR, TEMPLATE_FILE)
        assert os.path.isfile(filepath), f"Missing template file: {filepath}"


# ---------------------------------------------------------------------------
# Parsing and loading tests
# ---------------------------------------------------------------------------


class TestConfigsParse:
    """Verifies that all config files parse and validate successfully."""

    @pytest.mark.parametrize("config_name", ALL_CONFIGS)
    def test_config_parses_successfully(self, config_name: str) -> None:
        """Each config file passes Pydantic IntakeConfig validation."""
        filepath = os.path.join(CONFIGS_DIR, f"{config_name}.yaml")
        config = load_config(filepath)
        assert isinstance(config, IntakeConfig)

    def test_load_all_returns_twelve_configs(self) -> None:
        """load_all_configs() returns exactly 12 configs from the directory."""
        configs = load_all_configs(CONFIGS_DIR)
        assert len(configs) == 12

    def test_template_excluded_from_load_all(self) -> None:
        """The _template.yaml file is excluded from load_all_configs()."""
        configs = load_all_configs(CONFIGS_DIR)
        product_names = [c.product for c in configs]
        # The template's product name should not appear in the catalog
        assert "Your Product Name" not in product_names


# ---------------------------------------------------------------------------
# Enabled config tests
# ---------------------------------------------------------------------------


class TestEnabledConfig:
    """Validates the structure of the single enabled config."""

    def test_exactly_one_enabled(self) -> None:
        """Exactly one config has enabled=True across all 12 configs."""
        configs = load_all_configs(CONFIGS_DIR)
        enabled = [c for c in configs if c.enabled]
        assert len(enabled) == 1

    def test_enabled_config_is_product_feature_intake(self) -> None:
        """The enabled config is 'Product Feature Intake'."""
        config = _load_enabled_config()
        assert config.product == "Product Feature Intake"
        assert config.enabled is True

    def test_has_eight_questions(self) -> None:
        """The enabled config defines exactly 8 questions."""
        config = _load_enabled_config()
        assert len(config.questions) == 8

    def test_question_types(self) -> None:
        """Each question has the expected type in order."""
        config = _load_enabled_config()
        expected_types = [
            ("q1", "text"),
            ("q2", "text"),
            ("q3", "text"),
            ("q4", "dropdown"),
            ("q5", "dropdown"),
            ("q6", "multi-select"),
            ("q7", "text"),
            ("q8", "text"),
        ]
        actual = [(q.id, q.type) for q in config.questions]
        assert actual == expected_types

    def test_required_optional_split(self) -> None:
        """6 questions are required and 2 are optional."""
        config = _load_enabled_config()
        required = [q for q in config.questions if q.required]
        optional = [q for q in config.questions if not q.required]
        assert len(required) == 6
        assert len(optional) == 2

    def test_optional_questions_are_q7_and_q8(self) -> None:
        """q7 and q8 are the two optional questions."""
        config = _load_enabled_config()
        optional_ids = [q.id for q in config.questions if not q.required]
        assert optional_ids == ["q7", "q8"]

    def test_has_four_steps(self) -> None:
        """The enabled config groups questions into 4 steps."""
        config = _load_enabled_config()
        assert config.steps is not None
        assert len(config.steps) == 4

    def test_step_ids(self) -> None:
        """Steps have the expected IDs in order."""
        config = _load_enabled_config()
        step_ids = [s.id for s in config.steps]
        assert step_ids == ["business", "technical", "classification", "additional"]

    def test_platform_is_test(self) -> None:
        """The enabled config uses the test adapter for demo-safe submission."""
        config = _load_enabled_config()
        assert config.platform.type == "test"

    def test_field_aggregation_valid(self) -> None:
        """The field_aggregation for 'description' has separator and template."""
        config = _load_enabled_config()
        assert config.field_aggregation is not None
        assert "description" in config.field_aggregation

        agg = config.field_aggregation["description"]
        assert agg.separator
        assert agg.template
        assert "{q1}" in agg.template
        assert "{q2}" in agg.template

    def test_dropdown_questions_have_options(self) -> None:
        """Dropdown and multi-select questions have non-empty options lists."""
        config = _load_enabled_config()
        for q in config.questions:
            if q.type in ("dropdown", "multi-select"):
                assert q.options is not None and len(q.options) > 0, (
                    f"Question {q.id} is {q.type} but has no options"
                )

    def test_q7_has_skip_default(self) -> None:
        """q7 (optional) has a string skip_default value."""
        config = _load_enabled_config()
        q7 = next(q for q in config.questions if q.id == "q7")
        assert q7.skip_default == "None specified"

    def test_q8_has_null_skip_default(self) -> None:
        """q8 (optional) has no skip_default — field is omitted when skipped."""
        config = _load_enabled_config()
        q8 = next(q for q in config.questions if q.id == "q8")
        assert q8.skip_default is None


# ---------------------------------------------------------------------------
# Disabled config tests
# ---------------------------------------------------------------------------


class TestDisabledConfigs:
    """Validates the structure of all 11 disabled placeholder configs."""

    @pytest.mark.parametrize("config_name", DISABLED_CONFIGS)
    def test_is_disabled(self, config_name: str) -> None:
        """Each disabled config has enabled=False."""
        filepath = os.path.join(CONFIGS_DIR, f"{config_name}.yaml")
        config = load_config(filepath)
        assert config.enabled is False

    @pytest.mark.parametrize("config_name", DISABLED_CONFIGS)
    def test_has_empty_questions(self, config_name: str) -> None:
        """Each disabled config has an empty questions list."""
        filepath = os.path.join(CONFIGS_DIR, f"{config_name}.yaml")
        config = load_config(filepath)
        assert config.questions == []

    @pytest.mark.parametrize("config_name", DISABLED_CONFIGS)
    def test_has_jira_platform(self, config_name: str) -> None:
        """Each disabled config uses Jira as the placeholder platform."""
        filepath = os.path.join(CONFIGS_DIR, f"{config_name}.yaml")
        config = load_config(filepath)
        assert config.platform.type == "jira"

    @pytest.mark.parametrize("config_name", DISABLED_CONFIGS)
    def test_has_product_name(self, config_name: str) -> None:
        """Each disabled config has a non-empty product name."""
        filepath = os.path.join(CONFIGS_DIR, f"{config_name}.yaml")
        config = load_config(filepath)
        assert config.product
        assert len(config.product) > 0
