# Agentic Intake System — MVP1: Intake Quality

## Overview

An agentic conversational intake system that replaces static product intake forms with a dynamic chat interface. The system walks users through product-specific intake questions, validates responses against configurable criteria, offers assistance when users are stuck, and submits completed intakes to a configurable ticketing platform (Jira, ServiceNow, or others). Each product team maintains their own YAML configuration file, keeping the backend universal and flexible.

### MVP Roadmap

- **MVP1 (this document)**: Intake quality — conversational intake, validation, assistance, and platform submission.
- **MVP2 (separate document)**: Duplicate detection — exact, fuzzy, and semantic duplicate search before submission, with contact info for collaboration and asset reuse.
- **Frontend UI Requirements (separate document)**: Detailed UI specifications for the Intake Catalog landing page, Conversational Intake page, config loading strategy (YAML → MongoDB), and demo grid setup.
- **Logging & Auditing (separate document)**: Structured logging for all LLM responses, agent decisions, conversations, and platform calls. Four log streams with JSON format, tracing, and audit compliance.

---

## Core Requirements

### Functional Requirements

1. **Conversational Intake**: Present intake questions one at a time in a chat interface, adapting tone and context based on prior answers.
2. **Response Validation**: Evaluate each user response against criteria defined in the YAML config. If a response fails validation, generate a contextual follow-up explaining what's missing and ask again.
3. **Assistance on "I Don't Know"**: When a user says "I don't know", "not sure", "help me", or similar, synthesize prior answers and the question's guideline to suggest or draft an answer.
4. **Required vs Optional Questions**: Required questions must be answered and validated. Optional questions can be skipped by the user.
5. **Question Types**: Support `text`, `dropdown`, and `multi-select` question types. Dropdown and multi-select present options defined in the config.
6. **Platform-Agnostic Submission**: After all questions are answered, map responses to platform fields per config, aggregate multi-question fields, and submit via the configured platform adapter (Jira, ServiceNow, webhook, etc.).
7. **Multi-Product Support**: Each product has its own YAML config file. The backend is product-agnostic — behavior is driven entirely by the loaded config.
8. **Retry Limits**: Each question allows up to 3 validation attempts before escalating or accepting the best available answer.

### Non-Functional Requirements

1. **Streaming Responses**: Agent responses stream to the frontend via SSE for a real-time chat experience.
2. **Session Persistence**: Conversation state persists using ADK InMemorySessionService for MVP (database-backed for production).
3. **Config Validation**: YAML configs are validated on load with clear error messages for intake owners.
4. **Business-Friendly Config**: YAML files are heavily commented and templated so non-technical intake owners can author them.

### MVP1 Scope

- **Deployment**: Local development only (no Docker, no cloud deploy).
- **Platform Adapters**: Jira adapter fully implemented. Adapter interface and registry in place for future ServiceNow/webhook support.
- **Session Store**: ADK InMemorySessionService (no database required).
- **Auth**: None for MVP1 (local use only).
- **Config Storage**: Local filesystem (YAML files in project directory).

---

## System Architecture & Boundary

The system is composed of two independent applications that communicate over HTTP. They are separate codebases, run as separate processes, and can be developed and tested independently.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                       │
│  FRONTEND (React Application)                                         │
│  Port: 5173 (Vite dev server)                                         │
│                                                                       │
│  Responsibilities:                                                    │
│    - Chat UI (message display, input, streaming)                      │
│    - Inline UI controls (dropdowns, multi-select chips)               │
│    - Client-side session & conversation state                         │
│    - SSE stream consumption and rendering                             │
│    - Product selection page                                           │
│                                                                       │
│  Knows NOTHING about:                                                 │
│    - Agents, LLMs, or Google ADK                                      │
│    - YAML configs or validation criteria                              │
│    - Jira, ServiceNow, or any platform                                │
│    - How questions are validated or what "passes"                      │
│                                                                       │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
                    HTTP / SSE
                    (API Contract)
                           │
┌──────────────────────────┴──────────────────────────────────────────────┐
│                                                                       │
│  BACKEND (FastAPI + Google ADK Application)                            │
│  Port: 8000 (uvicorn)                                                 │
│                                                                       │
│  Responsibilities:                                                    │
│    - Agent orchestration (Google ADK)                                  │
│    - YAML config loading and validation                               │
│    - Question presentation, validation, assistance                    │
│    - Session state management                                         │
│    - Platform submission via adapters (Jira, ServiceNow, webhook)     │
│    - SSE stream production                                            │
│                                                                       │
│  Knows NOTHING about:                                                 │
│    - React components, Tailwind, or UI rendering                      │
│    - How messages are displayed or styled                             │
│    - Client-side state management                                     │
│    - Browser APIs or DOM                                              │
│                                                                       │
└─────────────────────────────────────────────────────────────────────────┘
```

### Key Boundary Rules

1. **The frontend is a pure consumer of the API.** It sends user messages and renders whatever the backend returns. It does not contain any business logic about question validation, flow control, or platform submission.
2. **The backend is a headless API.** It produces structured SSE events that describe what to display. It does not generate HTML, CSS, or any UI markup.
3. **UI controls are signaled, not rendered, by the backend.** When the backend encounters a dropdown question, it sends a `ui_control` SSE event with the options. The frontend decides how to render it (buttons, dropdown component, chips, etc.).
4. **Session state lives in the backend.** The frontend tracks messages for display only. The source of truth for question progress, validation status, and answers is the backend session.

---

## API Contract (Frontend ↔ Backend)

This is the complete interface between the two applications. The frontend team and backend team can work independently as long as this contract is honored.

### Base URL

```
Backend: http://localhost:8000/api
Frontend: http://localhost:5173 (proxies /api to backend)
```

### Endpoints

#### `GET /api/configs`

Returns available product intake configurations.

**Response:**
```json
{
  "configs": [
    {
      "id": "product_alpha",
      "product": "Product Alpha",
      "platform_type": "jira",
      "question_count": 8,
      "required_count": 6,
      "optional_count": 2
    },
    {
      "id": "product_alpha",
      "product": "Product Alpha",
      "description": "Submit a product intake request for the Alpha platform",
      "icon": "sparkles",
      "enabled": true,
      "platform_type": "jira",
      "question_count": 8,
      "required_count": 6,
      "optional_count": 2,
      "steps": [
        { "id": "business", "name": "Business Case" },
        { "id": "technical", "name": "Technical Details" },
        { "id": "classification", "name": "Classification" },
        { "id": "additional", "name": "Additional Info" }
      ]
    },
    {
      "id": "product_beta",
      "product": "Product Beta",
      "description": "Submit a service request for the Beta platform",
      "icon": "headphones",
      "enabled": false,
      "platform_type": "servicenow",
      "question_count": 4,
      "required_count": 3,
      "optional_count": 1,
      "steps": []
    }
  ]
}
```

#### `POST /api/sessions`

Creates a new intake session for a specific product.

**Request:**
```json
{
  "user_id": "user-123",
  "product": "product_alpha"
}
```

**Response:**
```json
{
  "session_id": "sess-abc-123",
  "product": "Product Alpha",
  "description": "Submit a product intake request for the Alpha platform",
  "total_questions": 8,
  "required_questions": 6,
  "optional_questions": 2,
  "steps": [
    { "id": "business", "name": "Business Case" },
    { "id": "technical", "name": "Technical Details" },
    { "id": "classification", "name": "Classification" },
    { "id": "additional", "name": "Additional Info" }
  ]
}
```

#### `POST /api/chat/{session_id}`

Sends a user message and receives a streaming SSE response.

**Request:**
```json
{
  "message": "The business problem is improving checkout conversion rates...",
  "user_id": "user-123"
}
```

**Response:** `Content-Type: text/event-stream`

Each SSE event is a `data:` line containing a JSON object. The frontend processes events by their `type` field.

#### `GET /api/sessions/{session_id}/status`

Returns current session progress (for progress bar, reconnection).

**Response:**
```json
{
  "session_id": "sess-abc-123",
  "product": "Product Alpha",
  "description": "Submit a product intake request for the Alpha platform",
  "current_question_index": 3,
  "total_questions": 8,
  "questions_answered": 3,
  "questions_remaining": 5,
  "status": "in_progress",
  "current_step": {
    "index": 1,
    "id": "technical",
    "name": "Technical Details"
  },
  "steps": [
    { "id": "business", "name": "Business Case", "status": "completed" },
    { "id": "technical", "name": "Technical Details", "status": "active" },
    { "id": "classification", "name": "Classification", "status": "upcoming" },
    { "id": "additional", "name": "Additional Info", "status": "upcoming" }
  ],
  "ticket_id": null,
  "ticket_url": null
}
```

### SSE Event Types

The backend produces these event types. The frontend must handle all of them.

#### `message` — Agent text response

The agent's conversational response. May arrive in chunks for streaming.

```json
{"type": "message", "content": "Great, let me ask you about the technical requirements..."}
```

#### `ui_control` — Inline UI component signal

The backend signals that the current question requires a special UI control. The frontend renders the appropriate component.

```json
{
  "type": "ui_control",
  "control": "dropdown",
  "options": [
    {"label": "Web Application", "value": "web"},
    {"label": "Mobile (iOS)", "value": "ios"},
    {"label": "Mobile (Android)", "value": "android"}
  ],
  "required": true
}
```

```json
{
  "type": "ui_control",
  "control": "multi-select",
  "options": [
    {"label": "New Feature", "value": "new-feature"},
    {"label": "Bug Fix", "value": "bug-fix"},
    {"label": "Enhancement", "value": "enhancement"}
  ],
  "required": true
}
```

When the user makes a selection, the frontend sends the selected value(s) as a regular chat message via `POST /api/chat/{session_id}`.

#### `progress` — Question progress update

Sent after each question is completed or skipped.

```json
{
  "type": "progress",
  "current_question_index": 4,
  "total_questions": 8,
  "questions_answered": 4,
  "questions_remaining": 4
}
```

#### `tool_call` — Agent tool invocation (optional transparency)

Informational — lets the frontend show what the agent is doing (e.g., "Submitting to Jira...").

```json
{"type": "tool_call", "name": "submit_intake"}
```

#### `submission_result` — Ticket created

Sent after successful platform submission.

```json
{
  "type": "submission_result",
  "status": "submitted",
  "ticket_id": "ALPHA-123",
  "ticket_url": "https://yourcompany.atlassian.net/browse/ALPHA-123"
}
```

#### `error` — Error event

```json
{
  "type": "error",
  "message": "Failed to submit to Jira. Please try again.",
  "retryable": true
}
```

#### `[DONE]` — Stream complete

Signals end of the SSE stream for this message exchange.

```
data: [DONE]
```

### Vite Proxy Configuration

The frontend dev server proxies API calls to the backend to avoid CORS issues during development.

```typescript
// frontend/vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

---

## Platform Integration Approach

All platform integrations (Jira, ServiceNow, webhook) use the **REST API** via the adapter pattern. This is a deliberate architectural decision.

### Why REST API (Not MCP)

Jira offers both a REST API and an MCP (Model Context Protocol) server. The REST API is the correct choice for this system because:

1. **Adapter pattern fit**: The adapter interface (`submit()`, `validate_connection()`, and in MVP2 `search_duplicates()`) wraps REST API calls cleanly. MCP would bypass the adapter layer entirely, leaking platform-specific logic into the agent.
2. **Platform parity**: ServiceNow and webhooks have no MCP equivalent. Using MCP for Jira would create asymmetry — one adapter pattern for Jira, a different one for everything else.
3. **Deterministic operations**: Every Jira call in this system is predefined — create issue with a known payload, search with a constructed JQL query, fetch specific fields. The LLM does not need to decide how to call Jira; the adapter does.
4. **Testability**: REST API calls can be mocked and asserted with exact payloads. MCP tool calls are non-deterministic because the LLM decides which tools to call and how.
5. **No additional infrastructure**: MCP requires an MCP server to be running and configured. REST API needs only an API token.

### When MCP Would Be Appropriate

MCP would be the right choice for a separate **exploratory Jira chat** feature — e.g., letting users browse boards, ask about ticket status, or explore backlogs conversationally. That use case benefits from LLM-driven tool selection. But it should sit outside the adapter pattern, not replace it.

### Implementation

Platform integrations use `atlassian-python-api` for Jira and `httpx` for ServiceNow/webhooks, wrapped in the adapter interface. All API credentials are stored in environment variables, never in YAML configs.

---

## YAML Configuration File Format

Each product intake has its own YAML file. This is the canonical schema. YAML configs live in the **backend** only — the frontend never reads or knows about them.

### Full Example: `product_alpha_intake.yaml`

```yaml
# ============================================================
# INTAKE CONFIGURATION
# ============================================================
# Fill this out to define your product's intake form.
#
# RULES:
#   - Don't change the field names on the left side of the colon
#   - Indent with 2 spaces (no tabs)
#   - Wrap text in quotes if it contains special characters: : # [ ] { }
#
# QUESTION TYPES:
#   text         → User types a free-form answer
#   dropdown     → User picks ONE option from a list
#   multi-select → User picks ONE OR MORE options from a list
#
# REQUIRED vs OPTIONAL:
#   required: true  → User must answer this question
#   required: false → User can skip (set skip_default for a fallback value)
#
# PLATFORM:
#   type: "jira"        → Submit to Jira
#   type: "servicenow"  → Submit to ServiceNow
#   type: "webhook"     → Submit to a custom webhook URL
# ============================================================

product: "Product Alpha"
description: "Submit a product intake request for the Alpha platform"
icon: "sparkles"
enabled: true

# --- STEPS (optional) ---
# Group questions into logical phases for the UI stepper.
# If omitted, the frontend hides the stepper and shows only a progress bar.
steps:
  - id: "business"
    name: "Business Case"
    description: "We'll explore the business problem and impact."
    question_ids: ["q1", "q2"]
  - id: "technical"
    name: "Technical Details"
    description: "Let's cover the technical requirements."
    question_ids: ["q3", "q4"]
  - id: "classification"
    name: "Classification"
    description: "Help us categorize and prioritize this request."
    question_ids: ["q5", "q6"]
  - id: "additional"
    name: "Additional Info"
    description: "Any extra details to include."
    question_ids: ["q7", "q8"]

# --- SUBMISSION PLATFORM ---
# Where the completed intake gets submitted.
# Most teams use Jira. Change "type" if your team uses something else.
platform:
  type: "jira"
  config:
    project_key: "ALPHA"
    issue_type: "Intake Request"
    base_url: "https://yourcompany.atlassian.net"

questions:
  # --- TEXT QUESTION (required) ---
  - id: "q1"
    text: "What business problem does this request solve?"
    type: text
    required: true
    platform_field: "description"
    criteria:
      min_length: 50
      must_include_keywords: ["business value", "impact", "users"]
      guideline: "Must articulate a clear business problem with affected user group and measurable impact."

  # --- TEXT QUESTION (required, same platform_field as q1 — will be aggregated) ---
  - id: "q2"
    text: "Describe the technical requirements."
    type: text
    required: true
    platform_field: "description"
    criteria:
      min_length: 30
      guideline: "Must include systems involved and any integration points."

  # --- TEXT QUESTION with date format ---
  - id: "q3"
    text: "What is the expected timeline?"
    type: text
    required: true
    platform_field: "custom_field_10001"
    criteria:
      format: "date_range"
      guideline: "Must provide a start and end date or sprint target."

  # --- DROPDOWN QUESTION ---
  - id: "q4"
    text: "Which platform is this for?"
    type: dropdown
    required: true
    platform_field: "custom_field_10020"
    options:
      - label: "Web Application"
        value: "web"
      - label: "Mobile (iOS)"
        value: "ios"
      - label: "Mobile (Android)"
        value: "android"
      - label: "API / Backend Service"
        value: "api"
      - label: "Desktop Application"
        value: "desktop"
    criteria:
      guideline: "Select the primary platform this request targets."

  # --- DROPDOWN with justification required ---
  - id: "q5"
    text: "What is the priority?"
    type: dropdown
    required: true
    platform_field: "priority"
    options:
      - label: "Critical - System down or major blocker"
        value: "Critical"
      - label: "High - Significant impact, needs attention soon"
        value: "High"
      - label: "Medium - Important but not urgent"
        value: "Medium"
      - label: "Low - Nice to have"
        value: "Low"
    criteria:
      requires_justification: true
      guideline: "After selecting a priority, explain why this level was chosen."

  # --- MULTI-SELECT QUESTION ---
  - id: "q6"
    text: "What type of request is this?"
    type: multi-select
    required: true
    platform_field: "labels"
    options:
      - label: "New Feature"
        value: "new-feature"
      - label: "Bug Fix"
        value: "bug-fix"
      - label: "Enhancement"
        value: "enhancement"
      - label: "Data Request"
        value: "data-request"
      - label: "Integration"
        value: "integration"
    criteria:
      max_selections: 3
      guideline: "Select all that apply, up to 3."

  # --- OPTIONAL TEXT QUESTION ---
  - id: "q7"
    text: "Any accessibility requirements?"
    type: text
    required: false
    skip_default: "None specified"
    platform_field: "custom_field_10045"
    criteria:
      guideline: "If applicable, list WCAG level and specific needs."

  # --- OPTIONAL TEXT QUESTION (null skip_default = omit from submission) ---
  - id: "q8"
    text: "Links to related documentation?"
    type: text
    required: false
    skip_default: null
    platform_field: "custom_field_10050"
    criteria:
      format: "url_list"
      guideline: "Provide valid URLs if available."

# ============================================================
# FIELD AGGREGATION
# When multiple questions map to the same platform field, define
# how they combine here.
# ============================================================
field_aggregation:
  description:
    separator: "\n\n---\n\n"
    template: "## Business Problem\n{q1}\n\n## Technical Requirements\n{q2}"
```

### ServiceNow Example: `product_beta_intake.yaml`

```yaml
product: "Product Beta"

platform:
  type: "servicenow"
  config:
    instance: "yourcompany.service-now.com"
    table: "sc_request"
    category: "Software Intake"
    assignment_group: "Product Beta Team"

questions:
  - id: "q1"
    text: "Describe the service request."
    type: text
    required: true
    platform_field: "description"
    criteria:
      min_length: 30
      guideline: "Clearly describe what is being requested."

  - id: "q2"
    text: "What is the urgency?"
    type: dropdown
    required: true
    platform_field: "urgency"
    options:
      - label: "Critical - Immediate attention needed"
        value: "1"
      - label: "High - Needs attention soon"
        value: "2"
      - label: "Medium - Standard timeline"
        value: "3"
      - label: "Low - When available"
        value: "4"
    criteria:
      guideline: "Select the urgency level for this request."
```

### Webhook Example: `product_gamma_intake.yaml`

```yaml
product: "Product Gamma"

platform:
  type: "webhook"
  config:
    url: "https://your-internal-api.com/intakes"
    method: "POST"
    headers:
      Content-Type: "application/json"

questions:
  - id: "q1"
    text: "What do you need?"
    type: text
    required: true
    platform_field: "request_description"
    criteria:
      min_length: 20
      guideline: "Describe the request clearly."
```

### YAML Schema Reference

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `product` | string | yes | Product display name |
| `description` | string | no | Brief description shown on the landing page card |
| `icon` | string | no | Icon identifier for the landing page card (e.g., "sparkles", "chart-bar"). See frontend UI doc for valid values. |
| `enabled` | boolean | no | Whether the intake is active (default: true). Disabled intakes show as "Coming Soon" on the landing page. |
| `steps` | list | no | Groups questions into named phases for the UI stepper. If omitted, stepper is hidden. |
| `steps[].id` | string | yes | Unique step ID |
| `steps[].name` | string | yes | Step display name (e.g., "Business Case") |
| `steps[].description` | string | no | Brief description shown in the step context banner |
| `steps[].question_ids` | list[string] | yes | Question IDs belonging to this step |
| `platform` | object | yes | Submission platform configuration |
| `platform.type` | enum | yes | One of: `jira`, `servicenow`, `webhook` |
| `platform.config` | object | yes | Platform-specific connection settings (see below) |
| `questions` | list | yes | List of question objects |
| `questions[].id` | string | yes | Unique question ID (e.g., "q1", "q2") |
| `questions[].text` | string | yes | Question text shown to the user |
| `questions[].type` | enum | yes | One of: `text`, `dropdown`, `multi-select` |
| `questions[].required` | boolean | yes | Whether the user must answer |
| `questions[].platform_field` | string | yes | Field name on the target platform this answer maps to |
| `questions[].options` | list | conditional | Required for `dropdown` and `multi-select` types |
| `questions[].options[].label` | string | yes | Display text the user sees |
| `questions[].options[].value` | string | yes | Value sent to the platform |
| `questions[].skip_default` | string/null | no | Value used if optional question is skipped. `null` = omit field entirely |
| `questions[].criteria` | object | yes | Validation criteria |
| `questions[].criteria.guideline` | string | yes | Describes what a good answer looks like. Used by validation and assist agents |
| `questions[].criteria.min_length` | integer | no | Minimum character count for text answers |
| `questions[].criteria.format` | string | no | Expected format (e.g., "date_range", "url_list") |
| `questions[].criteria.must_include_keywords` | list[string] | no | Keywords that should appear in the response |
| `questions[].criteria.allowed_values` | list[string] | no | Restrict answers to specific values |
| `questions[].criteria.requires_justification` | boolean | no | Whether a textual justification is required after selection |
| `questions[].criteria.max_selections` | integer | no | Max number of selections for multi-select |
| `field_aggregation` | object | no | Defines how multi-question fields combine |
| `field_aggregation.<field>.separator` | string | yes | Separator between aggregated responses |
| `field_aggregation.<field>.template` | string | yes | Template using `{question_id}` placeholders |

### Platform Config Reference

**Jira** (`platform.type: "jira"`):

| Field | Required | Description |
|-------|----------|-------------|
| `project_key` | yes | Jira project key (e.g., "ALPHA") |
| `issue_type` | yes | Issue type name (e.g., "Intake Request") |
| `base_url` | yes | Jira instance URL |

**ServiceNow** (`platform.type: "servicenow"`):

| Field | Required | Description |
|-------|----------|-------------|
| `instance` | yes | ServiceNow instance domain |
| `table` | yes | Target table (e.g., "sc_request") |
| `category` | no | Request category |
| `assignment_group` | no | Assignment group name |

**Webhook** (`platform.type: "webhook"`):

| Field | Required | Description |
|-------|----------|-------------|
| `url` | yes | Endpoint URL |
| `method` | no | HTTP method (default: "POST") |
| `headers` | no | Custom headers as key-value pairs |

---

## Backend — Agent Architecture (Google ADK)

Everything in this section runs in the **backend** only. The frontend has no visibility into agents, tools, or session state internals.

### Agent Hierarchy & ADK Patterns

```
ROOT ORCHESTRATOR (LlmAgent)
├── INTAKE LOOP (LoopAgent — outer)
│   │   Iterates over all questions in config.
│   │   Exit: all questions processed.
│   │
│   └── QUESTION CYCLE (LoopAgent — inner)
│       │   Retries a single question until validated or max attempts.
│       │   Exit: validated=True OR attempts >= 3 OR skipped=True.
│       │
│       └── QUESTION SEQUENCE (SequentialAgent)
│           ├── ASK AGENT (LlmAgent)
│           │     Presents the question. Adapts for type (text/dropdown/multi-select).
│           │     On retry, includes validation guidance from previous attempt.
│           │     For optional questions, notes user can say "skip".
│           │
│           ├── ROUTER AGENT (LlmAgent with transfer_to_agent)
│           │     Classifies user response → routes to:
│           │     ├── VALIDATION AGENT (LlmAgent) — substantive answer given
│           │     ├── ASSIST AGENT (LlmAgent) — user said "I don't know"
│           │     └── skip_question_tool — user said "skip" (optional only)
│           │
│           └── STATE UPDATER (FunctionTool)
│                 Stores answer, increments attempts, sets loop exit flags.
│
└── SUBMISSION AGENT (SequentialAgent)
    ├── AGGREGATION (FunctionTool) — maps answers to platform fields, applies templates
    ├── REVIEW AGENT (LlmAgent) — presents summary for user confirmation
    └── PLATFORM SUBMIT (FunctionTool) — calls submit_intake via adapter registry
```

### Why Each ADK Pattern

| Component | ADK Pattern | Reason |
|-----------|------------|--------|
| Root Orchestrator | LlmAgent | Dynamic entry point — needs reasoning to select product, greet user, manage overall flow |
| Intake Loop | LoopAgent (outer) | Iterates over N questions from config |
| Question Cycle | LoopAgent (inner, nested) | Retries single question until validated or max attempts |
| Question Sequence | SequentialAgent | Fixed ordered steps: ask → route → update state |
| Response Router | LlmAgent with `transfer_to_agent` | Classifies response type and delegates to correct sub-agent |
| Validation Agent | LlmAgent | Evaluates answer against criteria (requires reasoning) |
| Assist Agent | LlmAgent | Synthesizes help from context + guidelines (requires reasoning) |
| Submission | SequentialAgent | Fixed steps: aggregate → review → submit |
| Platform Submit / State Update | FunctionTool | Deterministic operations, no LLM needed |

### Agent Communication Flow

```
User Message (from frontend via POST /api/chat/{session_id})
    │
    ▼
ORCHESTRATOR checks session state
    │
    ├── New session → Load config → ASK AGENT (first question)
    │
    ├── Awaiting answer → ROUTER classifies response
    │       │
    │       ├── Substantive answer → VALIDATION AGENT
    │       │       ├── Pass → STATE UPDATER → ASK AGENT (next question)
    │       │       └── Fail → STATE UPDATER (increment attempts) → ASK AGENT (retry with guidance)
    │       │
    │       ├── "I don't know" → ASSIST AGENT → suggestion shown → loop continues
    │       │
    │       └── "Skip" → skip_question_tool
    │               ├── Required question → reject skip, loop back
    │               └── Optional question → STATE UPDATER → ASK AGENT (next question)
    │
    └── All questions complete → SUBMISSION AGENT → ticket created via platform adapter
    
    Agent responses stream back to frontend as SSE events
```

### Session State Schema (Backend Internal)

This state is managed entirely by the backend. The frontend does not read or modify it directly — it only sees what the SSE events expose.

```python
{
    "product": "Product Alpha",
    "config": { ... },                    # Loaded YAML config

    # Outer loop tracking
    "current_question_index": 0,
    "total_questions": 8,

    # Inner loop tracking (reset per question)
    "current_question_validated": False,
    "current_question_attempts": 0,
    "current_guidance": None,             # Validation feedback for retry

    # Accumulated results
    "answers": {
        "q1": {"response": "...", "validated": True, "skipped": False, "attempts": 1},
        "q2": {"response": None, "validated": False, "skipped": False, "attempts": 0}
    },

    # Final output
    "submission_payload": None,
    "ticket_id": None,
    "ticket_url": None
}
```

---

## Backend — Submission Adapter Pattern

The system uses an adapter pattern to decouple the agent logic from the ticketing platform. The Submission Agent calls a generic `submit_intake` tool, which reads `platform.type` from the config and delegates to the correct adapter. Adding a new platform means adding one adapter file and registering it — no agent code changes.

### Adapter Flow

```
SUBMISSION AGENT
      │
      ▼
submit_intake(payload, config)
      │
      ├── config.platform.type == "jira"        → JiraAdapter.submit(payload)
      ├── config.platform.type == "servicenow"  → ServiceNowAdapter.submit(payload)
      └── config.platform.type == "webhook"     → WebhookAdapter.submit(payload)
```

### Base Adapter Interface

```python
# app/adapters/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class SubmissionResult:
    success: bool
    ticket_id: str | None
    ticket_url: str | None
    error: str | None = None

class SubmissionAdapter(ABC):
    """Base interface all platform adapters implement."""

    @abstractmethod
    async def submit(self, payload: dict, platform_config: dict) -> SubmissionResult:
        """Submit the aggregated intake payload to the platform."""
        ...

    @abstractmethod
    async def validate_connection(self, platform_config: dict) -> bool:
        """Check that credentials and config are valid."""
        ...
```

### Adapter Registry

```python
# app/adapters/registry.py
from app.adapters.jira_adapter import JiraAdapter
# from app.adapters.servicenow_adapter import ServiceNowAdapter  # future
# from app.adapters.webhook_adapter import WebhookAdapter        # future

ADAPTER_REGISTRY: dict[str, type[SubmissionAdapter]] = {
    "jira": JiraAdapter,
    # "servicenow": ServiceNowAdapter,  # add when needed
    # "webhook": WebhookAdapter,        # add when needed
}

def get_adapter(platform_type: str) -> SubmissionAdapter:
    adapter_cls = ADAPTER_REGISTRY.get(platform_type)
    if not adapter_cls:
        raise ValueError(
            f"Unknown platform '{platform_type}'. "
            f"Supported: {list(ADAPTER_REGISTRY.keys())}"
        )
    return adapter_cls()
```

### Jira Adapter (MVP1 — fully implemented)

```python
# app/adapters/jira_adapter.py
import os
from atlassian import Jira
from app.adapters.base import SubmissionAdapter, SubmissionResult

class JiraAdapter(SubmissionAdapter):

    def _get_client(self, platform_config: dict) -> Jira:
        return Jira(
            url=platform_config["base_url"],
            username=os.environ["JIRA_USER_EMAIL"],
            password=os.environ["JIRA_API_TOKEN"],
        )

    async def submit(self, payload: dict, platform_config: dict) -> SubmissionResult:
        jira = self._get_client(platform_config)
        issue = jira.issue_create(fields={
            "project": {"key": platform_config["project_key"]},
            "issuetype": {"name": platform_config["issue_type"]},
            **payload,
        })
        return SubmissionResult(
            success=True,
            ticket_id=issue["key"],
            ticket_url=f"{platform_config['base_url']}/browse/{issue['key']}",
        )

    async def validate_connection(self, platform_config: dict) -> bool:
        try:
            jira = self._get_client(platform_config)
            jira.myself()
            return True
        except Exception:
            return False
```

### ServiceNow Adapter (stub)

```python
# app/adapters/servicenow_adapter.py
import os
import httpx
from app.adapters.base import SubmissionAdapter, SubmissionResult

class ServiceNowAdapter(SubmissionAdapter):

    async def submit(self, payload: dict, platform_config: dict) -> SubmissionResult:
        instance = platform_config["instance"]
        table = platform_config["table"]
        url = f"https://{instance}/api/now/table/{table}"

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                json={
                    "category": platform_config.get("category"),
                    "assignment_group": platform_config.get("assignment_group"),
                    **payload,
                },
                auth=(os.environ["SNOW_USERNAME"], os.environ["SNOW_PASSWORD"]),
            )
            result = response.json()["result"]
            return SubmissionResult(
                success=True,
                ticket_id=result["number"],
                ticket_url=f"https://{instance}/nav_to.do?uri=sc_request.do?sys_id={result['sys_id']}",
            )

    async def validate_connection(self, platform_config: dict) -> bool:
        try:
            instance = platform_config["instance"]
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"https://{instance}/api/now/table/sys_user?sysparm_limit=1",
                    auth=(os.environ["SNOW_USERNAME"], os.environ["SNOW_PASSWORD"]),
                )
                return response.status_code == 200
        except Exception:
            return False
```

### Generic Submit Tool

```python
# app/agents/tools/submit_tool.py
from app.adapters.registry import get_adapter

async def submit_intake(state: dict) -> dict:
    """Submits the intake to whatever platform is configured."""
    config = state["config"]
    platform_type = config["platform"]["type"]
    platform_config = config["platform"]["config"]

    payload = aggregate_fields(state)

    adapter = get_adapter(platform_type)
    result = await adapter.submit(payload, platform_config)

    if result.success:
        state["ticket_id"] = result.ticket_id
        state["ticket_url"] = result.ticket_url
        return {
            "status": "submitted",
            "ticket_id": result.ticket_id,
            "ticket_url": result.ticket_url,
        }
    else:
        return {"status": "error", "error": result.error}
```

---

## Tech Stack

### Frontend (React Application)

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Framework | React 18+ (TypeScript) | Core UI |
| Chat UI | Custom chat components | ChatGPT/Claude-style interface |
| State | Zustand | Client-side message & session state |
| Streaming | Server-Sent Events (SSE) | Consume real-time agent responses |
| Styling | Tailwind CSS + shadcn/ui | UI components |
| Routing | React Router v6 | Product selection, session pages |
| Build | Vite | Dev server (port 5173) & production build |
| API Client | Native fetch | SSE stream consumption, REST calls |

### Backend (FastAPI + ADK Application)

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Agent Framework | Google ADK (Agent Development Kit) | Multi-agent orchestration, tool calling, session management |
| LLM | Gemini 2.0 Flash (via ADK) | Reasoning engine for all agents |
| API Layer | FastAPI | REST/SSE endpoints (port 8000) |
| Session Store | ADK InMemorySessionService | Conversation state (MVP1 — no database needed) |
| Config Loader | PyYAML + Pydantic | Load and validate intake YAML configs |
| Platform Adapters | Custom adapter pattern | Pluggable submission to Jira, ServiceNow, webhooks |
| Jira Integration | atlassian-python-api | Jira adapter (REST API) |
| HTTP Client | httpx | ServiceNow and webhook adapter implementations |

### Infrastructure (MVP1 — Local)

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend Server | `uvicorn` (port 8000) | Run FastAPI locally |
| Frontend Server | `vite dev` (port 5173) | React dev server with HMR, proxies `/api` to backend |
| Config Storage | Local filesystem | YAML files in backend project directory |
| Environment | `.env` file + python-dotenv | Backend secrets management |

### Infrastructure (Future — Production)

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Container | Docker | Package each app separately |
| Hosting | Cloud Run or GKE | Separate services for frontend and backend |
| Session Store | DatabaseSessionService + Cloud SQL | Persistent backend session storage |
| Config Storage | GCS bucket or Git repo | Version-controlled YAML configs |
| CI/CD | GitHub Actions or Cloud Build | Automated testing & deploy |
| Monitoring | Cloud Logging + ADK tracing | Backend agent execution visibility |
| Auth | Google OAuth 2.0 | User authentication |

---

## Backend — Project Structure & Implementation

```
backend/
├── app/
│   ├── main.py                    # FastAPI entry point, CORS config
│   ├── routes/
│   │   ├── chat.py                # POST /api/chat/{session_id} — SSE streaming
│   │   ├── sessions.py            # POST /api/sessions, GET /api/sessions/{id}/status
│   │   └── config.py              # GET /api/configs
│   ├── agents/
│   │   ├── orchestrator.py        # Root agent builder
│   │   ├── ask_agent.py           # Presents questions
│   │   ├── router_agent.py        # Classifies responses & routes
│   │   ├── validation_agent.py    # Evaluates answers against criteria
│   │   ├── assist_agent.py        # Helps users who are stuck
│   │   ├── submission_agent.py    # Review + platform submission
│   │   └── tools/
│   │       ├── submit_tool.py     # Generic submit — calls adapter
│   │       ├── state_tools.py     # Session state management
│   │       ├── skip_tool.py       # Skip optional questions
│   │       └── config_loader.py   # YAML config loading
│   ├── adapters/                  # Submission platform adapters
│   │   ├── base.py                # Abstract adapter interface
│   │   ├── registry.py            # Adapter lookup by platform type
│   │   ├── jira_adapter.py        # Jira implementation (MVP1)
│   │   └── servicenow_adapter.py  # ServiceNow implementation (stub)
│   ├── configs/                   # Product intake YAMLs
│   │   ├── product_alpha.yaml
│   │   └── product_beta.yaml
│   └── models/
│       └── schemas.py             # Pydantic validation models
├── tests/
│   ├── test_config_validation.py
│   ├── test_agents.py
│   ├── test_adapters.py
│   └── test_field_aggregation.py
├── .env                           # Environment variables (not committed)
├── requirements.txt
└── pyproject.toml
```

### Config Validation (Pydantic Models)

```python
from pydantic import BaseModel, validator
from typing import Literal, Optional

class Option(BaseModel):
    label: str
    value: str

class Criteria(BaseModel):
    guideline: str
    min_length: Optional[int] = None
    format: Optional[str] = None
    must_include_keywords: Optional[list[str]] = None
    allowed_values: Optional[list[str]] = None
    requires_justification: bool = False
    max_selections: Optional[int] = None

class PlatformConfig(BaseModel):
    type: Literal["jira", "servicenow", "webhook"]
    config: dict

    @validator("config", always=True)
    def validate_platform_config(cls, v, values):
        platform_type = values.get("type")
        if platform_type == "jira":
            required = ["project_key", "issue_type", "base_url"]
            missing = [k for k in required if k not in v]
            if missing:
                raise ValueError(f"Jira config missing required fields: {missing}")
        elif platform_type == "servicenow":
            required = ["instance", "table"]
            missing = [k for k in required if k not in v]
            if missing:
                raise ValueError(f"ServiceNow config missing required fields: {missing}")
        elif platform_type == "webhook":
            if "url" not in v:
                raise ValueError("Webhook config missing required field: url")
        return v

class Question(BaseModel):
    id: str
    text: str
    type: Literal["text", "dropdown", "multi-select"]
    required: bool
    platform_field: str
    criteria: Criteria
    options: Optional[list[Option]] = None
    skip_default: Optional[str] = None

    @validator("options", always=True)
    def dropdown_needs_options(cls, v, values):
        if values.get("type") in ("dropdown", "multi-select") and not v:
            raise ValueError(
                f"Question '{values.get('id')}' is type '{values.get('type')}' "
                f"but has no options. Add an 'options' list."
            )
        return v

    @validator("skip_default", always=True)
    def required_no_skip(cls, v, values):
        if values.get("required") and v is not None:
            raise ValueError(
                f"Question '{values.get('id')}' is required but has a skip_default. "
                f"Remove skip_default or set required: false."
            )
        return v

class FieldAggregation(BaseModel):
    separator: str
    template: str

class IntakeConfig(BaseModel):
    product: str
    platform: PlatformConfig
    questions: list[Question]
    field_aggregation: Optional[dict[str, FieldAggregation]] = None
```

### Chat SSE Endpoint

```python
# app/routes/chat.py
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
import json

router = APIRouter()

session_service = InMemorySessionService()
root_agent = build_orchestrator()

runner = Runner(
    agent=root_agent,
    app_name="intake_agent",
    session_service=session_service,
)

@router.post("/chat/{session_id}")
async def chat(session_id: str, request: Request):
    body = await request.json()
    user_message = body["message"]

    session = await session_service.get_session(
        app_name="intake_agent",
        user_id=body.get("user_id", "default"),
        session_id=session_id,
    )

    if not session:
        session = await session_service.create_session(
            app_name="intake_agent",
            user_id=body.get("user_id", "default"),
            session_id=session_id,
            state={
                "product": body.get("product"),
                "current_question_index": 0,
                "current_question_validated": False,
                "current_question_attempts": 0,
                "answers": {},
            },
        )

    content = types.Content(
        role="user",
        parts=[types.Part.from_text(user_message)]
    )

    async def event_stream():
        async for event in runner.run_async(
            user_id=body.get("user_id", "default"),
            session_id=session_id,
            new_message=content,
        ):
            if event.is_final_response():
                text = event.content.parts[0].text
                yield f"data: {json.dumps({'type': 'message', 'content': text})}\n\n"

            elif event.get_function_calls():
                for fc in event.get_function_calls():
                    yield f"data: {json.dumps({'type': 'tool_call', 'name': fc.name})}\n\n"

            # Signal UI controls for dropdown/multi-select questions
            state = session.state
            current_q = get_current_question(state)
            if current_q and current_q.get("type") in ("dropdown", "multi-select"):
                yield f"data: {json.dumps({
                    'type': 'ui_control',
                    'control': current_q['type'],
                    'options': current_q['options'],
                    'required': current_q['required']
                })}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

### Skip Question Tool

```python
def skip_question_tool(state: dict) -> dict:
    """Skips an optional question, applying the default value if configured."""
    config = state["config"]
    idx = state["current_question_index"]
    question = config["questions"][idx]

    if question["required"]:
        return {"error": "Cannot skip a required question."}

    state["answers"][question["id"]] = {
        "response": question.get("skip_default"),
        "validated": True,
        "skipped": True,
        "attempts": 0,
    }
    state["current_question_index"] += 1
    state["current_question_validated"] = True
    return {"status": "skipped", "next_index": state["current_question_index"]}
```

### Field Aggregation

```python
def aggregate_fields(state: dict) -> dict:
    """Maps validated answers to platform fields, aggregating where configured."""
    config = state["config"]
    payload = {}

    for qid, answer in state["answers"].items():
        question_config = get_question_by_id(config, qid)
        platform_field = question_config["platform_field"]

        if answer.get("skipped") and answer["response"] is None:
            continue

        if platform_field in payload:
            agg = config.get("field_aggregation", {}).get(platform_field, {})
            separator = agg.get("separator", "\n\n")
            payload[platform_field] += separator + (answer["response"] or "")
        else:
            payload[platform_field] = answer["response"] or answer.get("skip_default", "")

    for field, agg in config.get("field_aggregation", {}).items():
        if "template" in agg and field in payload:
            template = agg["template"]
            for qid, answer in state["answers"].items():
                template = template.replace(f"{{{qid}}}", answer.get("response", ""))
            payload[field] = template

    return payload
```

---

## Frontend — Project Structure & Implementation

The frontend is a standalone React application. It communicates with the backend exclusively through the API contract defined above. It has no knowledge of agents, YAML configs, or platform adapters.

```
frontend/
├── src/
│   ├── App.tsx                     # Root component, routing
│   ├── pages/
│   │   ├── ProductSelectPage.tsx   # Lists available intakes (GET /api/configs)
│   │   └── IntakePage.tsx          # Chat session for a specific product
│   ├── components/
│   │   ├── ChatWindow.tsx          # Main chat container, message list
│   │   ├── MessageBubble.tsx       # Individual message (user or assistant)
│   │   ├── ChatInput.tsx           # Text input + send button
│   │   ├── DropdownSelect.tsx      # Renders when ui_control.control == "dropdown"
│   │   ├── MultiSelect.tsx         # Renders when ui_control.control == "multi-select"
│   │   ├── ProgressBar.tsx         # Question progress (from "progress" SSE events)
│   │   ├── TypingIndicator.tsx     # Shown while isStreaming == true
│   │   └── SubmissionSuccess.tsx   # Shown on "submission_result" SSE event
│   ├── hooks/
│   │   └── useChat.ts              # SSE connection, message state, stream parsing
│   ├── services/
│   │   └── api.ts                  # REST API client (sessions, configs)
│   ├── stores/
│   │   └── chatStore.ts            # Zustand store for session & messages
│   └── types/
│       └── index.ts                # TypeScript interfaces for API contract types
├── package.json
├── tsconfig.json
├── tailwind.config.js
└── vite.config.ts
```

### TypeScript Types (API Contract Types)

```typescript
// src/types/index.ts

// --- API Response Types ---

export interface IntakeConfigSummary {
  id: string;
  product: string;
  platform_type: string;
  question_count: number;
  required_count: number;
  optional_count: number;
}

export interface SessionInfo {
  session_id: string;
  product: string;
  total_questions: number;
  required_questions: number;
  optional_questions: number;
}

export interface SessionStatus {
  session_id: string;
  product: string;
  current_question_index: number;
  total_questions: number;
  questions_answered: number;
  questions_remaining: number;
  status: 'in_progress' | 'completed' | 'submitted';
  ticket_id: string | null;
  ticket_url: string | null;
}

// --- SSE Event Types ---

export interface SSEMessageEvent {
  type: 'message';
  content: string;
}

export interface SSEUIControlEvent {
  type: 'ui_control';
  control: 'dropdown' | 'multi-select';
  options: { label: string; value: string }[];
  required: boolean;
}

export interface SSEProgressEvent {
  type: 'progress';
  current_question_index: number;
  total_questions: number;
  questions_answered: number;
  questions_remaining: number;
}

export interface SSEToolCallEvent {
  type: 'tool_call';
  name: string;
}

export interface SSESubmissionResultEvent {
  type: 'submission_result';
  status: 'submitted' | 'error';
  ticket_id: string | null;
  ticket_url: string | null;
}

export interface SSEErrorEvent {
  type: 'error';
  message: string;
  retryable: boolean;
}

export type SSEEvent =
  | SSEMessageEvent
  | SSEUIControlEvent
  | SSEProgressEvent
  | SSEToolCallEvent
  | SSESubmissionResultEvent
  | SSEErrorEvent;

// --- UI State Types ---

export interface Message {
  role: 'user' | 'assistant';
  content: string;
  uiControl?: SSEUIControlEvent;
  submissionResult?: SSESubmissionResultEvent;
}
```

### API Client

```typescript
// src/services/api.ts

const API_BASE = '/api';

export async function getConfigs(): Promise<IntakeConfigSummary[]> {
  const res = await fetch(`${API_BASE}/configs`);
  const data = await res.json();
  return data.configs;
}

export async function createSession(userId: string, product: string): Promise<SessionInfo> {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, product }),
  });
  return res.json();
}

export async function getSessionStatus(sessionId: string): Promise<SessionStatus> {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/status`);
  return res.json();
}
```

### SSE Chat Hook

```typescript
// src/hooks/useChat.ts
import { useState, useCallback } from 'react';
import type { Message, SSEEvent } from '../types';

export function useChat(sessionId: string, userId: string) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [progress, setProgress] = useState({ answered: 0, total: 0 });
  const [submissionResult, setSubmissionResult] = useState<{
    ticketId: string; ticketUrl: string;
  } | null>(null);

  const sendMessage = useCallback(async (text: string) => {
    setMessages(prev => [...prev, { role: 'user', content: text }]);
    setIsStreaming(true);

    const response = await fetch(`/api/chat/${sessionId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, user_id: userId }),
    });

    const reader = response.body!.getReader();
    const decoder = new TextDecoder();
    let assistantMessage = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n').filter(l => l.startsWith('data: '));

      for (const line of lines) {
        const data = line.slice(6);
        if (data === '[DONE]') break;

        const parsed: SSEEvent = JSON.parse(data);

        if (parsed.type === 'message') {
          assistantMessage += parsed.content;
          setMessages(prev => {
            const updated = [...prev];
            const lastMsg = updated[updated.length - 1];
            if (lastMsg?.role === 'assistant') {
              lastMsg.content = assistantMessage;
            } else {
              updated.push({ role: 'assistant', content: assistantMessage });
            }
            return [...updated];
          });
        }

        if (parsed.type === 'ui_control') {
          setMessages(prev => {
            const updated = [...prev];
            const lastMsg = updated[updated.length - 1];
            if (lastMsg?.role === 'assistant') {
              lastMsg.uiControl = parsed;
            }
            return [...updated];
          });
        }

        if (parsed.type === 'progress') {
          setProgress({
            answered: parsed.questions_answered,
            total: parsed.total_questions,
          });
        }

        if (parsed.type === 'submission_result' && parsed.status === 'submitted') {
          setSubmissionResult({
            ticketId: parsed.ticket_id!,
            ticketUrl: parsed.ticket_url!,
          });
        }
      }
    }

    setIsStreaming(false);
  }, [sessionId, userId]);

  return { messages, sendMessage, isStreaming, progress, submissionResult };
}
```

### Chat Window Component

```tsx
// src/components/ChatWindow.tsx
import { useChat } from '../hooks/useChat';
import { MessageBubble } from './MessageBubble';
import { DropdownSelect } from './DropdownSelect';
import { MultiSelect } from './MultiSelect';
import { ChatInput } from './ChatInput';
import { ProgressBar } from './ProgressBar';
import { TypingIndicator } from './TypingIndicator';
import { SubmissionSuccess } from './SubmissionSuccess';

interface Props {
  sessionId: string;
  userId: string;
}

export function ChatWindow({ sessionId, userId }: Props) {
  const { messages, sendMessage, isStreaming, progress, submissionResult } = useChat(sessionId, userId);

  return (
    <div className="flex flex-col h-screen max-w-3xl mx-auto">

      {/* Progress bar */}
      {progress.total > 0 && (
        <ProgressBar answered={progress.answered} total={progress.total} />
      )}

      {/* Message list */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((msg, i) => (
          <div key={i}>
            <MessageBubble role={msg.role} content={msg.content} />

            {/* Inline UI controls rendered based on SSE ui_control events */}
            {msg.uiControl?.control === 'dropdown' && (
              <DropdownSelect
                options={msg.uiControl.options}
                onSelect={(value) => sendMessage(value)}
              />
            )}
            {msg.uiControl?.control === 'multi-select' && (
              <MultiSelect
                options={msg.uiControl.options}
                onSubmit={(values) => sendMessage(values.join(', '))}
              />
            )}
          </div>
        ))}

        {isStreaming && <TypingIndicator />}

        {submissionResult && (
          <SubmissionSuccess
            ticketId={submissionResult.ticketId}
            ticketUrl={submissionResult.ticketUrl}
          />
        )}
      </div>

      {/* Input */}
      <ChatInput onSend={sendMessage} disabled={isStreaming} />
    </div>
  );
}
```

---

## Local Development Setup (MVP1)

### Prerequisites

- Python 3.12+
- Node.js 18+
- Google API Key (for Gemini via ADK)
- Jira API Token + Service Account Email

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Frontend Setup

```bash
cd frontend
npm install
```

### Environment Variables (backend `.env` only)

```env
# LLM
GOOGLE_API_KEY=your-gemini-api-key

# Jira (MVP1 platform)
JIRA_BASE_URL=https://yourcompany.atlassian.net
JIRA_USER_EMAIL=service-account@yourcompany.com
JIRA_API_TOKEN=your-jira-api-token

# ServiceNow (future — leave blank for MVP1)
SNOW_USERNAME=
SNOW_PASSWORD=
```

### Running Locally

```bash
# Terminal 1: Backend (port 8000)
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend (port 5173, proxies /api → localhost:8000)
cd frontend
npm run dev
```

### Adding a New Product Intake

1. Copy `backend/app/configs/product_alpha.yaml` as a template
2. Edit the product name, platform config, and questions
3. Save to `backend/app/configs/` directory
4. Restart the backend (or implement hot-reload)

### Adding a New Platform Adapter

1. Create `backend/app/adapters/new_platform_adapter.py` implementing `SubmissionAdapter`
2. Implement `submit()` and `validate_connection()` methods
3. Register in `backend/app/adapters/registry.py`
4. Add platform config validation in `backend/app/models/schemas.py`
5. Add required environment variables to backend `.env`
6. No agent code changes needed
7. No frontend changes needed

---

## Environment Variables Reference

All environment variables are in the **backend** `.env` file only. The frontend has no environment variables in MVP1.

| Variable | Required For | Description |
|----------|-------------|-------------|
| `GOOGLE_API_KEY` | All | Gemini API key for ADK |
| `JIRA_BASE_URL` | Jira adapter | Jira instance URL |
| `JIRA_API_TOKEN` | Jira adapter | Jira service account API token |
| `JIRA_USER_EMAIL` | Jira adapter | Jira service account email |
| `SNOW_USERNAME` | ServiceNow adapter | ServiceNow service account username |
| `SNOW_PASSWORD` | ServiceNow adapter | ServiceNow service account password |
