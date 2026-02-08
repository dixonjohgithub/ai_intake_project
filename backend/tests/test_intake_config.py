"""Tests for YAML config Pydantic validation models and config loader.

Covers the IntakeConfig model hierarchy (Option, Criteria, StepConfig,
Question, PlatformConfig, FieldAggregation, IntakeConfig) and the
config_loader functions (load_config, load_all_configs).
"""

import os
import tempfile

import pytest
import yaml

from app.models.intake_config import (
    Criteria,
    FieldAggregation,
    IntakeConfig,
    Option,
    PlatformConfig,
    Question,
    StepConfig,
)
from app.agents.tools.config_loader import load_all_configs, load_config


# ---------------------------------------------------------------------------
# Fixtures — reusable test data
# ---------------------------------------------------------------------------


def _minimal_jira_platform() -> dict:
    """Returns a minimal valid Jira platform config dict."""
    return {
        "type": "jira",
        "config": {
            "project_key": "TEST",
            "issue_type": "Task",
            "base_url": "https://test.atlassian.net",
        },
    }


def _minimal_text_question(question_id: str = "q1", required: bool = True) -> dict:
    """Returns a minimal valid text question dict."""
    return {
        "id": question_id,
        "text": "What is the business problem?",
        "type": "text",
        "required": required,
        "platform_field": "description",
        "criteria": {"guideline": "Describe the problem clearly."},
    }


def _minimal_dropdown_question(question_id: str = "q2") -> dict:
    """Returns a minimal valid dropdown question dict."""
    return {
        "id": question_id,
        "text": "Which platform?",
        "type": "dropdown",
        "required": True,
        "platform_field": "custom_field_10020",
        "criteria": {"guideline": "Select the target platform."},
        "options": [
            {"label": "Web Application", "value": "web"},
            {"label": "Mobile (iOS)", "value": "ios"},
        ],
    }


def _minimal_config(**overrides) -> dict:
    """Returns a minimal valid IntakeConfig dict with optional overrides."""
    config = {
        "product": "Test Product",
        "platform": _minimal_jira_platform(),
        "questions": [_minimal_text_question()],
    }
    config.update(overrides)
    return config


def _write_yaml_file(directory: str, filename: str, content: dict) -> str:
    """Writes a dict as YAML to a file and returns the file path."""
    filepath = os.path.join(directory, filename)
    with open(filepath, "w") as f:
        yaml.dump(content, f, default_flow_style=False)
    return filepath


# ---------------------------------------------------------------------------
# Option model tests
# ---------------------------------------------------------------------------


class TestOption:
    """Tests for the Option model."""

    def test_valid_option(self) -> None:
        """Option with label and value parses correctly."""
        option = Option(label="Web Application", value="web")
        assert option.label == "Web Application"
        assert option.value == "web"


# ---------------------------------------------------------------------------
# Criteria model tests
# ---------------------------------------------------------------------------


class TestCriteria:
    """Tests for the Criteria model."""

    def test_minimal_criteria(self) -> None:
        """Criteria with only guideline parses correctly."""
        criteria = Criteria(guideline="Describe the problem.")
        assert criteria.guideline == "Describe the problem."
        assert criteria.min_length is None
        assert criteria.format is None
        assert criteria.must_include_keywords is None
        assert criteria.requires_justification is False

    def test_full_criteria(self) -> None:
        """Criteria with all optional fields parses correctly."""
        criteria = Criteria(
            guideline="Detailed answer needed.",
            min_length=50,
            format="date_range",
            must_include_keywords=["impact", "users"],
            allowed_values=["yes", "no"],
            requires_justification=True,
            max_selections=3,
        )
        assert criteria.min_length == 50
        assert criteria.format == "date_range"
        assert criteria.must_include_keywords == ["impact", "users"]
        assert criteria.requires_justification is True
        assert criteria.max_selections == 3


# ---------------------------------------------------------------------------
# StepConfig model tests
# ---------------------------------------------------------------------------


class TestStepConfig:
    """Tests for the StepConfig model."""

    def test_valid_step(self) -> None:
        """Step with all fields parses correctly."""
        step = StepConfig(
            id="business",
            name="Business Case",
            description="We'll explore the business problem.",
            question_ids=["q1", "q2"],
        )
        assert step.id == "business"
        assert step.name == "Business Case"
        assert step.question_ids == ["q1", "q2"]

    def test_step_without_description(self) -> None:
        """Step without description defaults to None."""
        step = StepConfig(id="tech", name="Technical", question_ids=["q3"])
        assert step.description is None


# ---------------------------------------------------------------------------
# Question model tests
# ---------------------------------------------------------------------------


class TestQuestion:
    """Tests for the Question model and its validators."""

    def test_valid_text_question(self) -> None:
        """Text question with all required fields parses correctly."""
        question = Question(**_minimal_text_question())
        assert question.id == "q1"
        assert question.type == "text"
        assert question.required is True
        assert question.options is None

    def test_valid_dropdown_question(self) -> None:
        """Dropdown question with options parses correctly."""
        question = Question(**_minimal_dropdown_question())
        assert question.type == "dropdown"
        assert len(question.options) == 2

    def test_valid_multiselect_question(self) -> None:
        """Multi-select question with options parses correctly."""
        data = _minimal_dropdown_question()
        data["type"] = "multi-select"
        data["id"] = "q3"
        question = Question(**data)
        assert question.type == "multi-select"
        assert len(question.options) == 2

    def test_dropdown_without_options_raises_error(self) -> None:
        """Dropdown question without options raises ValueError."""
        data = _minimal_text_question()
        data["type"] = "dropdown"
        with pytest.raises(ValueError, match="has no options"):
            Question(**data)

    def test_multiselect_without_options_raises_error(self) -> None:
        """Multi-select question without options raises ValueError."""
        data = _minimal_text_question()
        data["type"] = "multi-select"
        with pytest.raises(ValueError, match="has no options"):
            Question(**data)

    def test_required_question_with_skip_default_raises_error(self) -> None:
        """Required question with skip_default raises ValueError."""
        data = _minimal_text_question()
        data["required"] = True
        data["skip_default"] = "None specified"
        with pytest.raises(ValueError, match="required but has a skip_default"):
            Question(**data)

    def test_optional_question_with_skip_default(self) -> None:
        """Optional question with skip_default parses correctly."""
        data = _minimal_text_question()
        data["required"] = False
        data["skip_default"] = "None specified"
        question = Question(**data)
        assert question.skip_default == "None specified"

    def test_optional_question_with_null_skip_default(self) -> None:
        """Optional question with null skip_default parses correctly."""
        data = _minimal_text_question()
        data["required"] = False
        data["skip_default"] = None
        question = Question(**data)
        assert question.skip_default is None


# ---------------------------------------------------------------------------
# PlatformConfig model tests
# ---------------------------------------------------------------------------


class TestPlatformConfig:
    """Tests for the PlatformConfig model and its validator."""

    def test_valid_jira_config(self) -> None:
        """Jira config with all required fields parses correctly."""
        platform = PlatformConfig(**_minimal_jira_platform())
        assert platform.type == "jira"
        assert platform.config["project_key"] == "TEST"

    def test_jira_missing_project_key_raises_error(self) -> None:
        """Jira config missing project_key raises ValueError."""
        data = _minimal_jira_platform()
        del data["config"]["project_key"]
        with pytest.raises(ValueError, match="missing required fields"):
            PlatformConfig(**data)

    def test_jira_missing_issue_type_raises_error(self) -> None:
        """Jira config missing issue_type raises ValueError."""
        data = _minimal_jira_platform()
        del data["config"]["issue_type"]
        with pytest.raises(ValueError, match="missing required fields"):
            PlatformConfig(**data)

    def test_jira_missing_base_url_raises_error(self) -> None:
        """Jira config missing base_url raises ValueError."""
        data = _minimal_jira_platform()
        del data["config"]["base_url"]
        with pytest.raises(ValueError, match="missing required fields"):
            PlatformConfig(**data)

    def test_servicenow_missing_instance_raises_error(self) -> None:
        """ServiceNow config missing instance raises ValueError."""
        data = {"type": "servicenow", "config": {"table": "sc_request"}}
        with pytest.raises(ValueError, match="missing required fields"):
            PlatformConfig(**data)

    def test_servicenow_missing_table_raises_error(self) -> None:
        """ServiceNow config missing table raises ValueError."""
        data = {"type": "servicenow", "config": {"instance": "test.service-now.com"}}
        with pytest.raises(ValueError, match="missing required fields"):
            PlatformConfig(**data)

    def test_valid_servicenow_config(self) -> None:
        """ServiceNow config with required fields parses correctly."""
        data = {
            "type": "servicenow",
            "config": {"instance": "test.service-now.com", "table": "sc_request"},
        }
        platform = PlatformConfig(**data)
        assert platform.type == "servicenow"

    def test_webhook_missing_url_raises_error(self) -> None:
        """Webhook config missing url raises ValueError."""
        data = {"type": "webhook", "config": {"method": "POST"}}
        with pytest.raises(ValueError, match="missing required fields"):
            PlatformConfig(**data)

    def test_valid_webhook_config(self) -> None:
        """Webhook config with url parses correctly."""
        data = {
            "type": "webhook",
            "config": {"url": "https://example.com/intakes"},
        }
        platform = PlatformConfig(**data)
        assert platform.type == "webhook"

    def test_valid_test_platform_config(self) -> None:
        """Test platform with empty config parses correctly."""
        data = {"type": "test", "config": {}}
        platform = PlatformConfig(**data)
        assert platform.type == "test"

    def test_test_platform_with_extra_config(self) -> None:
        """Test platform accepts optional config fields without error."""
        data = {"type": "test", "config": {"output_format": "markdown"}}
        platform = PlatformConfig(**data)
        assert platform.type == "test"
        assert platform.config["output_format"] == "markdown"


# ---------------------------------------------------------------------------
# FieldAggregation model tests
# ---------------------------------------------------------------------------


class TestFieldAggregation:
    """Tests for the FieldAggregation model."""

    def test_valid_aggregation(self) -> None:
        """Field aggregation with separator and template parses correctly."""
        agg = FieldAggregation(
            separator="\n\n---\n\n",
            template="## Problem\n{q1}\n\n## Requirements\n{q2}",
        )
        assert agg.separator == "\n\n---\n\n"
        assert "{q1}" in agg.template


# ---------------------------------------------------------------------------
# IntakeConfig model tests
# ---------------------------------------------------------------------------


class TestIntakeConfig:
    """Tests for the top-level IntakeConfig model."""

    def test_valid_minimal_config(self) -> None:
        """Config with only required fields parses correctly."""
        config = IntakeConfig(**_minimal_config())
        assert config.product == "Test Product"
        assert config.enabled is True
        assert config.description is None
        assert config.icon is None
        assert config.steps is None
        assert config.field_aggregation is None
        assert len(config.questions) == 1

    def test_valid_full_config(self) -> None:
        """Config with all optional fields parses correctly."""
        data = _minimal_config(
            description="A test intake",
            icon="sparkles",
            enabled=True,
            steps=[
                {
                    "id": "business",
                    "name": "Business Case",
                    "question_ids": ["q1"],
                }
            ],
            questions=[
                _minimal_text_question("q1"),
                _minimal_dropdown_question("q2"),
            ],
            field_aggregation={
                "description": {
                    "separator": "\n\n",
                    "template": "## Q1\n{q1}\n\n## Q2\n{q2}",
                }
            },
        )
        config = IntakeConfig(**data)
        assert config.description == "A test intake"
        assert config.icon == "sparkles"
        assert len(config.steps) == 1
        assert len(config.questions) == 2
        assert "description" in config.field_aggregation

    def test_disabled_config_with_empty_questions(self) -> None:
        """Disabled config with empty questions list parses correctly."""
        data = _minimal_config(enabled=False, questions=[])
        config = IntakeConfig(**data)
        assert config.enabled is False
        assert len(config.questions) == 0

    def test_optional_fields_default_correctly(self) -> None:
        """All optional fields use correct defaults."""
        config = IntakeConfig(**_minimal_config())
        assert config.enabled is True
        assert config.description is None
        assert config.icon is None
        assert config.steps is None
        assert config.field_aggregation is None


# ---------------------------------------------------------------------------
# Config loader tests
# ---------------------------------------------------------------------------


class TestLoadConfig:
    """Tests for the load_config function."""

    def test_load_valid_yaml(self) -> None:
        """load_config with a valid YAML file returns an IntakeConfig."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = _write_yaml_file(tmpdir, "test.yaml", _minimal_config())
            config = load_config(filepath)
            assert isinstance(config, IntakeConfig)
            assert config.product == "Test Product"

    def test_load_nonexistent_file_raises_error(self) -> None:
        """load_config with a missing file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="Config file not found"):
            load_config("/nonexistent/path/config.yaml")

    def test_load_invalid_yaml_raises_error(self) -> None:
        """load_config with invalid config content raises ValueError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Missing required 'platform' field
            filepath = _write_yaml_file(
                tmpdir,
                "bad.yaml",
                {"product": "Bad Config", "questions": []},
            )
            with pytest.raises(ValueError, match="Config validation failed"):
                load_config(filepath)

    def test_load_empty_yaml_raises_error(self) -> None:
        """load_config with an empty YAML file raises ValueError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "empty.yaml")
            with open(filepath, "w") as f:
                f.write("")
            with pytest.raises(ValueError, match="empty or not a valid YAML"):
                load_config(filepath)


class TestLoadAllConfigs:
    """Tests for the load_all_configs function."""

    def test_load_all_from_directory(self) -> None:
        """load_all_configs loads all valid YAML files from a directory."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_yaml_file(tmpdir, "config_a.yaml", _minimal_config(product="A"))
            _write_yaml_file(tmpdir, "config_b.yaml", _minimal_config(product="B"))
            configs = load_all_configs(tmpdir)
            assert len(configs) == 2
            products = {c.product for c in configs}
            assert products == {"A", "B"}

    def test_load_all_skips_invalid_files(self) -> None:
        """load_all_configs skips invalid files and loads the rest."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_yaml_file(tmpdir, "good.yaml", _minimal_config(product="Good"))
            # Invalid: missing platform field
            _write_yaml_file(
                tmpdir,
                "bad.yaml",
                {"product": "Bad", "questions": []},
            )
            configs = load_all_configs(tmpdir)
            assert len(configs) == 1
            assert configs[0].product == "Good"

    def test_load_all_nonexistent_directory(self) -> None:
        """load_all_configs returns empty list for missing directory."""
        configs = load_all_configs("/nonexistent/directory")
        assert configs == []

    def test_load_all_ignores_non_yaml_files(self) -> None:
        """load_all_configs ignores files without .yaml or .yml extension."""
        with tempfile.TemporaryDirectory() as tmpdir:
            _write_yaml_file(tmpdir, "config.yaml", _minimal_config(product="YAML"))
            # Create a non-YAML file
            with open(os.path.join(tmpdir, "notes.txt"), "w") as f:
                f.write("not a config")
            configs = load_all_configs(tmpdir)
            assert len(configs) == 1
            assert configs[0].product == "YAML"
