"""Pydantic models for API request/response validation and SSE event serialization.

These models define the API contract between the frontend and backend. Request
models validate incoming data, response models ensure consistent output format,
and SSE event models document the streaming event types.

The frontend TypeScript types in src/types/index.ts mirror these models — any
changes here must be reflected there to keep the contract in sync.
"""

from typing import Literal

from pydantic import BaseModel


# =============================================================================
# Request Models
# =============================================================================


class CreateSessionRequest(BaseModel):
    """Request body for POST /api/sessions.

    Sent by the frontend when the user selects a product from the catalog
    and starts a new intake conversation.

    Attributes:
        user_id: Identifier for the user starting the session. Used for
            session association and audit logging.
        product: The config ID of the product intake to start (matches
            the YAML filename without extension, e.g., "product_alpha").
    """

    user_id: str
    product: str


class ChatRequest(BaseModel):
    """Request body for POST /api/chat/{session_id}.

    Sent by the frontend each time the user submits a message or makes
    a selection (dropdown, multi-select) during the intake conversation.

    Attributes:
        message: The user's message text. For dropdown/multi-select
            selections, this contains the selected value(s) as a string.
        user_id: Identifier for the user sending the message. Must match
            the user_id used when creating the session.
    """

    message: str
    user_id: str


# =============================================================================
# Response Models — Steps
# =============================================================================


class StepSummary(BaseModel):
    """Summary of a step for catalog display and session creation responses.

    A lightweight representation of a step that includes only the ID and
    display name — no status information. Used in ConfigSummary and
    SessionInfo responses.

    Attributes:
        id: Unique step identifier (e.g., "business", "technical").
        name: Display name shown in the UI (e.g., "Business Case").
    """

    id: str
    name: str


class StepStatusInfo(BaseModel):
    """Step with progress status for the session status endpoint.

    Extends the step info with a status field indicating whether the step
    is completed, currently active, or upcoming. Used in the SessionStatus
    response to drive the frontend step indicator.

    Attributes:
        id: Unique step identifier.
        name: Display name shown in the UI.
        status: Current progress state of this step. "completed" means all
            questions in the step are answered, "active" means the current
            question belongs to this step, "upcoming" means no questions
            in this step have been reached yet.
    """

    id: str
    name: str
    status: Literal["completed", "active", "upcoming"]


# =============================================================================
# Response Models — Configs
# =============================================================================


class ConfigSummary(BaseModel):
    """Summary of a product intake config for the catalog landing page.

    Contains all the display metadata the frontend needs to render a catalog
    card: product name, description, icon, whether it's enabled, question
    counts, and step names. The frontend uses 'enabled' to show disabled
    intakes as "Coming Soon".

    Attributes:
        id: Config identifier (matches YAML filename without extension).
        product: Product display name.
        description: Brief description shown on the catalog card.
        icon: Icon identifier that maps to a Lucide icon in the frontend.
        enabled: Whether this intake is active and can accept submissions.
        platform_type: The target platform type (e.g., "jira", "servicenow").
        question_count: Total number of questions in the intake.
        required_count: Number of required questions.
        optional_count: Number of optional questions.
        steps: List of step summaries for the intake. Empty if no steps defined.
    """

    id: str
    product: str
    description: str = ""
    icon: str = "file-text"
    enabled: bool = True
    platform_type: str = "unknown"
    question_count: int = 0
    required_count: int = 0
    optional_count: int = 0
    steps: list[StepSummary] = []


class ConfigListResponse(BaseModel):
    """Response body for GET /api/configs.

    Wraps the list of config summaries in a top-level object so the response
    structure is extensible (can add pagination metadata later without
    breaking the contract).

    Attributes:
        configs: List of all intake config summaries (enabled and disabled).
    """

    configs: list[ConfigSummary]


# =============================================================================
# Response Models — Sessions
# =============================================================================


class CurrentStep(BaseModel):
    """Identifies the currently active step in a session.

    Used in the SessionStatus response to tell the frontend which step
    the user is currently on, so it can highlight the active step in the
    step indicator.

    Attributes:
        index: Zero-based position of this step in the steps list.
        id: Unique step identifier.
        name: Display name of the step.
    """

    index: int
    id: str
    name: str


class SessionInfo(BaseModel):
    """Response body for POST /api/sessions (session creation).

    Returned when a new intake session is successfully created. Contains
    the session ID the frontend needs for subsequent chat requests, plus
    metadata about the intake for initial UI setup.

    Attributes:
        session_id: Unique identifier for the created session. Used in
            all subsequent API calls for this conversation.
        product: Product display name.
        description: Brief description of this intake.
        total_questions: Total number of questions in the intake.
        required_questions: Number of required questions.
        optional_questions: Number of optional questions.
        steps: List of step summaries. Empty if no steps defined.
    """

    session_id: str
    product: str
    description: str = ""
    total_questions: int = 0
    required_questions: int = 0
    optional_questions: int = 0
    steps: list[StepSummary] = []


class SessionStatus(BaseModel):
    """Response body for GET /api/sessions/{session_id}/status.

    Provides the full progress snapshot of an intake session. The frontend
    uses this to render the progress bar, step indicator, and submission
    status. Also used for reconnection after a page refresh.

    Attributes:
        session_id: The session identifier.
        product: Product display name.
        description: Brief description of this intake.
        current_question_index: Zero-based index of the current question.
        total_questions: Total number of questions in the intake.
        questions_answered: Number of questions that have been answered
            (validated or skipped).
        questions_remaining: Number of questions still to be answered.
        status: Overall session state — "in_progress" while answering
            questions, "completed" when all questions are done but not
            yet submitted, "submitted" after platform submission succeeds.
        current_step: The currently active step, or None if no steps
            are defined in the config.
        steps: List of steps with their current status. Empty if no steps
            are defined.
        ticket_id: The platform ticket ID after successful submission,
            or None if not yet submitted.
        ticket_url: URL to the created ticket, or None if not yet submitted.
    """

    session_id: str
    product: str
    description: str = ""
    current_question_index: int = 0
    total_questions: int = 0
    questions_answered: int = 0
    questions_remaining: int = 0
    status: Literal["in_progress", "completed", "submitted"] = "in_progress"
    current_step: CurrentStep | None = None
    steps: list[StepStatusInfo] = []
    ticket_id: str | None = None
    ticket_url: str | None = None


# =============================================================================
# SSE Event Models
# =============================================================================


class MessageEvent(BaseModel):
    """SSE event for agent text responses.

    Emitted when the agent produces a conversational response. May arrive
    in chunks during streaming — the frontend appends content to the
    current assistant message.

    Attributes:
        type: Always "message" for this event type.
        content: The agent's response text (or a chunk of it during streaming).
    """

    type: Literal["message"] = "message"
    content: str


class UIControlOption(BaseModel):
    """A single option within a UI control event.

    Attributes:
        label: Display text shown to the user.
        value: Machine-readable value sent back when selected.
    """

    label: str
    value: str


class ReviewAnswerItem(BaseModel):
    """A single question-answer pair included in review_actions events.

    Used by the frontend to build the JSON export when the user clicks
    the Save button during the review phase.

    Attributes:
        question_id: The question's unique ID (e.g., "q1").
        question_text: The full question text as shown to the user.
        response: The user's answer text, or "Skipped"/"Not answered".
        skipped: Whether the question was skipped.
    """

    question_id: str
    question_text: str
    response: str
    skipped: bool


class UIControlEvent(BaseModel):
    """SSE event signaling that a special UI control should render.

    Emitted when the backend encounters a dropdown or multi-select question,
    or when the intake enters the review phase (review_actions). The frontend
    renders the appropriate component inline in the chat.

    Attributes:
        type: Always "ui_control" for this event type.
        control: The type of UI control to render.
        options: List of selectable options with labels and values.
        required: Whether the user must make a selection.
        answers: Question-answer pairs (only for review_actions).
        product: Product name for the download filename (only for review_actions).
    """

    type: Literal["ui_control"] = "ui_control"
    control: Literal["dropdown", "multi-select", "review_actions"]
    options: list[UIControlOption]
    required: bool
    answers: list[ReviewAnswerItem] | None = None
    product: str | None = None


class ProgressEvent(BaseModel):
    """SSE event with question progress update.

    Emitted after each question is completed or skipped. The frontend
    uses this to update the progress bar.

    Attributes:
        type: Always "progress" for this event type.
        current_question_index: Zero-based index of the current question.
        total_questions: Total number of questions in the intake.
        questions_answered: Number of questions answered so far.
        questions_remaining: Number of questions still to answer.
    """

    type: Literal["progress"] = "progress"
    current_question_index: int
    total_questions: int
    questions_answered: int
    questions_remaining: int


class StepChangeEvent(BaseModel):
    """SSE event indicating the user has moved to a new step.

    Emitted when the current question transitions into a different step
    group. The frontend uses this to update the step indicator and
    optionally show a step context banner.

    Attributes:
        type: Always "step_change" for this event type.
        step_index: Zero-based position of the new step.
        step_id: Unique identifier of the new step.
        step_name: Display name of the new step.
        step_description: Description text for the step context banner,
            or None if not configured.
    """

    type: Literal["step_change"] = "step_change"
    step_index: int
    step_id: str
    step_name: str
    step_description: str | None = None


class ToolCallEvent(BaseModel):
    """SSE event for agent tool invocations (informational).

    Emitted when an agent calls a FunctionTool. Optional transparency
    for the frontend — can show "Submitting to Jira..." or similar
    status messages.

    Attributes:
        type: Always "tool_call" for this event type.
        name: The name of the tool being invoked.
    """

    type: Literal["tool_call"] = "tool_call"
    name: str


class SubmissionResultEvent(BaseModel):
    """SSE event for ticket creation result.

    Emitted after the platform adapter completes a submission attempt.
    On success, includes the ticket ID and URL. On error, includes only
    the status.

    Attributes:
        type: Always "submission_result" for this event type.
        status: "submitted" on success, "error" on failure.
        ticket_id: The platform ticket ID (e.g., "ALPHA-123"), or None
            if submission failed.
        ticket_url: URL to the created ticket, or None if submission failed.
    """

    type: Literal["submission_result"] = "submission_result"
    status: Literal["submitted", "error"]
    ticket_id: str | None = None
    ticket_url: str | None = None


class ErrorEvent(BaseModel):
    """SSE event for error conditions.

    Emitted when an error occurs during agent processing. The frontend
    can use the retryable flag to decide whether to show a retry button
    or a permanent error message.

    Attributes:
        type: Always "error" for this event type.
        message: Human-readable error description.
        retryable: Whether the user can retry the operation. True for
            transient errors (network, timeout), False for permanent
            errors (invalid config, missing adapter).
    """

    type: Literal["error"] = "error"
    message: str
    retryable: bool
