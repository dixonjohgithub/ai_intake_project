"""Pydantic models for validating intake YAML configuration files.

Each product intake is defined by a YAML config file. These models enforce
the schema, catching configuration errors at load time with clear messages
rather than letting them surface as runtime failures during conversations.

The model hierarchy mirrors the YAML structure:
    IntakeConfig
    ├── PlatformConfig
    ├── StepConfig[]
    ├── Question[]
    │   ├── Option[] (for dropdown/multi-select)
    │   └── Criteria
    └── FieldAggregation{}
"""

from typing import Literal

from pydantic import BaseModel, model_validator


class Option(BaseModel):
    """A selectable option for dropdown or multi-select questions.

    Represents a single choice that the user can pick. The label is shown
    in the UI, and the value is what gets sent to the ticketing platform.

    Attributes:
        label: Display text shown to the user (e.g., "Web Application").
        value: Machine-readable value sent to the platform (e.g., "web").
    """

    label: str
    value: str


class Criteria(BaseModel):
    """Validation criteria for evaluating a user's response to a question.

    The Validation Agent uses these criteria to determine whether an answer
    is acceptable. The guideline is always required — it's the human-readable
    description of what a good answer looks like. Other fields are optional
    and provide specific, measurable checks.

    Attributes:
        guideline: Human-readable description of what a good answer looks
            like. Used by both the Validation Agent (to evaluate) and the
            Assist Agent (to generate suggestions).
        min_length: Minimum character count for text answers. None means
            no minimum length requirement.
        format: Expected format for the response (e.g., "date_range",
            "url_list"). The Validation Agent interprets this contextually.
        must_include_keywords: Keywords or phrases that should appear in
            the response. The Validation Agent checks for semantic presence,
            not exact string matching.
        allowed_values: Restricts answers to a specific set of values.
            Primarily used for internal validation, not user-facing.
        requires_justification: Whether the user must provide a textual
            explanation after making a selection (e.g., justifying a
            priority choice). Defaults to False.
        max_selections: Maximum number of selections allowed for
            multi-select questions. None means no limit.
    """

    guideline: str
    min_length: int | None = None
    format: str | None = None
    must_include_keywords: list[str] | None = None
    allowed_values: list[str] | None = None
    requires_justification: bool = False
    max_selections: int | None = None


class StepConfig(BaseModel):
    """Groups questions into a named phase for the UI step indicator.

    Steps give users a sense of progress and context during the intake.
    Each step contains a subset of question IDs. If no steps are defined
    in the config, the frontend hides the step indicator and shows only
    a progress bar.

    Attributes:
        id: Unique step identifier (e.g., "business", "technical").
        name: Display name shown in the step indicator (e.g., "Business Case").
        description: Brief description shown in the step context banner
            when this step is active. None means no banner text.
        question_ids: List of question IDs that belong to this step.
            Questions are presented in the order they appear in the
            main questions list, not in this list.
    """

    id: str
    name: str
    description: str | None = None
    question_ids: list[str]


class Question(BaseModel):
    """A single intake question with its type, validation criteria, and platform mapping.

    Each question defines what to ask the user, how to validate their response,
    and where to store the answer on the ticketing platform. The question type
    determines the UI control: text shows a free-form input, dropdown shows a
    single-select list, and multi-select shows a multi-choice component.

    Attributes:
        id: Unique question identifier (e.g., "q1", "q2"). Referenced by
            steps and field aggregation.
        text: The question text presented to the user.
        type: Question type — "text" for free-form, "dropdown" for single
            selection, "multi-select" for multiple selections.
        required: Whether the user must answer this question. Required
            questions cannot be skipped.
        platform_field: The field name on the target platform this answer
            maps to (e.g., "description", "priority", "labels").
        criteria: Validation criteria the Validation Agent uses to evaluate
            the user's response.
        options: Selectable options for dropdown and multi-select questions.
            Must be provided (non-empty) for those types, ignored for text.
        skip_default: Default value used when an optional question is skipped.
            None means the field is omitted from the submission entirely.
            Only allowed on optional (required=False) questions.
    """

    id: str
    text: str
    type: Literal["text", "dropdown", "multi-select"]
    required: bool
    platform_field: str
    criteria: Criteria
    options: list[Option] | None = None
    skip_default: str | None = None

    @model_validator(mode="after")
    def dropdown_needs_options(self) -> "Question":
        """Validates that dropdown and multi-select questions have options defined.

        A dropdown or multi-select question without options would leave the user
        with nothing to choose from. This catches the misconfiguration at load
        time rather than at conversation time.

        Returns:
            The validated Question instance.

        Raises:
            ValueError: If the question type requires options but none are provided.
        """
        if self.type in ("dropdown", "multi-select") and not self.options:
            raise ValueError(
                f"Question '{self.id}' is type '{self.type}' but has no options. "
                f"Add an 'options' list with at least one entry."
            )
        return self

    @model_validator(mode="after")
    def required_no_skip(self) -> "Question":
        """Validates that required questions don't have a skip_default value.

        A required question with a skip_default is contradictory — it implies
        the question can be skipped (via skip_default) while also requiring an
        answer. This catches the config author's intent mismatch early.

        Returns:
            The validated Question instance.

        Raises:
            ValueError: If the question is required but has a skip_default set.
        """
        if self.required and self.skip_default is not None:
            raise ValueError(
                f"Question '{self.id}' is required but has a skip_default. "
                f"Remove skip_default or set required: false."
            )
        return self


class PlatformConfig(BaseModel):
    """Configuration for the target ticketing platform where intakes are submitted.

    Each platform type has specific required fields in its config dict.
    This model validates that the necessary connection details are present
    at load time, preventing submission failures later.

    Attributes:
        type: The platform type — determines which adapter handles submission.
        config: Platform-specific connection settings. Required keys vary
            by platform type (see validate_platform_config).
    """

    type: Literal["jira", "servicenow", "webhook", "test"]
    config: dict

    @model_validator(mode="after")
    def validate_platform_config(self) -> "PlatformConfig":
        """Validates that platform-specific required fields are present.

        Each platform type needs different connection details:
        - Jira: project_key, issue_type, base_url
        - ServiceNow: instance, table
        - Webhook: url
        - Test: no required fields (used for demos without external access)

        Returns:
            The validated PlatformConfig instance.

        Raises:
            ValueError: If required fields are missing for the platform type,
                with a message listing exactly which fields are missing.
        """
        required_fields: dict[str, list[str]] = {
            "jira": ["project_key", "issue_type", "base_url"],
            "servicenow": ["instance", "table"],
            "webhook": ["url"],
            # Test platform has no required config — it just displays results
            "test": [],
        }

        required = required_fields.get(self.type, [])
        missing = [key for key in required if key not in self.config]

        if missing:
            platform_name = self.type.capitalize()
            raise ValueError(
                f"{platform_name} config missing required fields: {missing}. "
                f"Required fields for '{self.type}': {required}"
            )

        return self


class FieldAggregation(BaseModel):
    """Defines how multiple questions mapping to the same platform field are combined.

    When two or more questions share the same platform_field (e.g., both q1
    and q2 map to "description"), this config controls how their answers are
    merged into a single field value for submission.

    Attributes:
        separator: String inserted between answers when concatenating
            (e.g., "\\n\\n---\\n\\n").
        template: Format template using {question_id} placeholders that
            gets filled with actual answers (e.g.,
            "## Business Problem\\n{q1}\\n\\n## Technical Requirements\\n{q2}").
    """

    separator: str
    template: str


class IntakeConfig(BaseModel):
    """Top-level model representing a complete product intake configuration.

    This is the root model that validates an entire YAML config file. It
    contains all the information needed to run a conversational intake:
    what to ask, how to validate, how to group questions into steps, and
    where to submit the results.

    Attributes:
        product: Product display name shown in the catalog and during
            the conversation (e.g., "Product Feature Intake").
        description: Brief description shown on the catalog card. None
            means no description is displayed.
        icon: Icon identifier for the catalog card (e.g., "sparkles",
            "brain"). Maps to a Lucide icon in the frontend.
        enabled: Whether this intake is active and can accept submissions.
            Disabled intakes show as "Coming Soon" in the catalog.
        steps: Optional grouping of questions into named phases. If None
            or empty, the frontend hides the step indicator.
        platform: Target platform configuration for submission.
        questions: Ordered list of intake questions. Questions are presented
            to the user in this order.
        field_aggregation: Rules for combining answers from multiple questions
            that map to the same platform field. Keys are platform field names.
    """

    product: str
    description: str | None = None
    icon: str | None = None
    enabled: bool = True
    steps: list[StepConfig] | None = None
    platform: PlatformConfig
    questions: list[Question]
    field_aggregation: dict[str, FieldAggregation] | None = None
