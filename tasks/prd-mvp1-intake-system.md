# PRD: MVP1 — Conversational Intake System

## 1. Introduction / Overview

The Agentic Intake System replaces static product intake forms with a dynamic, chat-based conversational interface. Instead of filling out a form and hoping it's good enough, users have a guided conversation with an AI assistant that asks questions one at a time, validates responses against configurable quality criteria, helps users who are stuck, and submits completed intakes to the target ticketing platform with properly structured, validated data.

**MVP1** delivers the core intake experience: a user selects an intake from a catalog, has a guided conversation with the AI assistant, and the completed intake is submitted to Jira with validated, well-structured data. Each product team defines their intake process in a YAML configuration file — adding a new intake means adding a config file, not writing code.

MVP1 is **local development only** — no authentication, no Docker, no cloud deployment. The system runs as two independent applications (React frontend on port 5173, FastAPI backend on port 8000) connected by a well-defined API contract.

### Problem

Product and technology organizations rely on intake processes to capture new work requests. Today, most intake processes use static forms that don't ensure quality. Submitters leave fields blank, provide vague descriptions, skip critical context, and create duplicate requests. The result is constant back-and-forth between reviewers and submitters, wasting time on both sides and delaying real work.

### Solution

An agentic conversational intake system that:

- Asks questions one at a time, adapting tone and context based on prior answers.
- Validates each response against configurable quality criteria and asks follow-up questions when answers are insufficient.
- Helps users who are stuck by synthesizing what they've already said and suggesting answers.
- Supports required and optional questions with text, dropdown, and multi-select types.
- Submits the completed intake to the team's ticketing platform (Jira for MVP1) with properly structured, validated data.
- Is configuration-driven — each product team defines their intake as a YAML file.

---

## 2. Goals

1. **Replace static forms with a conversational interface** that guides users through intake questions one at a time, resulting in higher-quality submissions.
2. **Validate every response** against configurable criteria (minimum length, required keywords, format) and provide contextual retry guidance when answers are insufficient.
3. **Assist users who are stuck** by synthesizing prior answers and question guidelines to suggest or draft an answer.
4. **Support multiple question types** (text, dropdown, multi-select) with inline UI controls rendered in the chat.
5. **Submit completed intakes to Jira** via the adapter pattern, with field aggregation and mapping defined in the YAML config.
6. **Make intake authoring easy** — product teams define their intake process in a commented, templated YAML file without writing code.
7. **Provide a real-time chat experience** with streaming agent responses via Server-Sent Events (SSE).
8. **Log all agent decisions, conversations, and platform interactions** in structured, traceable format for debugging and audit compliance.
9. **Deliver a polished, accessible frontend** with an intake catalog landing page and a conversational intake page with step progress, sidebar, and responsive layout.

---

## 3. User Stories

### Intake Submitter

- **US-1**: As an intake submitter, I want to browse a catalog of available intakes so I can find the right one for my request.
- **US-2**: As an intake submitter, I want to search the intake catalog by name or description so I can quickly find what I need.
- **US-3**: As an intake submitter, I want to start an intake by clicking a card and be guided through questions one at a time so I don't feel overwhelmed by a long form.
- **US-4**: As an intake submitter, I want the assistant to tell me what's wrong with my answer and give me specific guidance so I can improve my response without guessing.
- **US-5**: As an intake submitter, I want to say "I don't know" and get help from the assistant so I'm not blocked on questions I can't answer alone.
- **US-6**: As an intake submitter, I want to skip optional questions so I can complete the intake faster when I don't have certain information.
- **US-7**: As an intake submitter, I want to select from dropdown or multi-select options inline in the chat so I don't have to type values manually.
- **US-8**: As an intake submitter, I want to see my progress (step indicator, progress bar, sidebar ring) so I know how far along I am.
- **US-9**: As an intake submitter, I want the completed intake to be submitted to Jira automatically so I don't have to manually create a ticket.
- **US-10**: As an intake submitter, I want to see a success message with the ticket ID and link after submission so I can track my request.

### Intake Owner (Product Team)

- **US-11**: As an intake owner, I want to define my intake process in a YAML file so I can control the questions, validation criteria, and platform mapping without writing code.
- **US-12**: As an intake owner, I want to group questions into named steps so the UI shows a clear progression through logical phases.
- **US-13**: As an intake owner, I want to aggregate multiple questions into a single platform field (e.g., two questions combining into one Jira description) so the ticket has well-structured content.

### Engineer / Auditor

- **US-14**: As an engineer, I want structured logs of all LLM calls, agent decisions, and platform interactions so I can debug issues end-to-end.
- **US-15**: As an auditor, I want a complete, immutable record of every user message and assistant response so I can reconstruct exactly what the user saw.

---

## 4. Affected Development Tracks

This feature requires work across **all three development tracks**. The tracks are designed to be developed in parallel, connected by the API contract.

### Frontend (React + TypeScript)

Build the two-page React SPA: intake catalog landing page with a searchable 12-card grid, and conversational intake page with chat interface, step indicator, progress bar, sidebar, and inline UI controls. Consume SSE events from the backend to drive the chat experience. Pure API consumer — no business logic.

### FastAPI Backend (API Layer)

Build the REST endpoints (`GET /api/configs`, `POST /api/sessions`, `POST /api/chat/{session_id}`, `GET /api/sessions/{session_id}/status`) and SSE streaming infrastructure. Handle session creation, config loading, request routing to agents, and SSE event production. Set up structured logging for all four log streams.

### Google ADK Backend (Agents + Adapters)

Build the multi-agent hierarchy (Root Orchestrator, Intake Loop, Question Cycle, Validation Agent, Assist Agent, Submission Agent) using Google ADK patterns. Implement YAML config loading/validation, the Jira adapter, field aggregation, and all agent tools (state management, skip, submit).

---

## 5. Functional Requirements

### Frontend Requirements (FR-F)

#### Intake Catalog Page

- **FR-F-1**: Display a responsive card grid sourced from `GET /api/configs`. Grid layout: 4 columns on desktop (>=1200px), 3 on tablet (>=768px), 2 on small tablet (>=480px), 1 on mobile.
- **FR-F-2**: Render 12 intake cards for the demo: 1 enabled card ("Product Feature Intake") and 11 disabled placeholder cards. All cards are sourced from the backend API.
- **FR-F-3**: Each card displays: icon (from predefined Lucide icon map), intake name, 1-2 sentence description, colored bottom accent bar (gold for enabled, gray for disabled), and optional question count badge.
- **FR-F-4**: Enabled cards are clickable — on click, create a session via `POST /api/sessions` and navigate to `/intake/{session_id}`. Show a loading spinner on the card during session creation.
- **FR-F-5**: Disabled cards display with reduced opacity (0.5-0.6), "Coming Soon" badge overlay, `cursor: not-allowed`, no hover effect, `aria-disabled="true"`.
- **FR-F-6**: Enabled cards have a hover effect: subtle shadow elevation and slight scale transform (1.02).
- **FR-F-7**: Search input above the grid filters cards in real time (client-side, case-insensitive substring match against name and description). Show "No intakes match your search." when no results. Include a clear button (x) when text is present. Disabled cards are included in search results.
- **FR-F-8**: Hero section above the grid with full-width background image, dark overlay, white text. Main heading: "GenAI, Automation, and Data Analytics Intake Management". Welcome line: "Welcome, User!". Subtitle: "How can we help you today?".
- **FR-F-9**: Consistent header bar (brand red, logo, "Welcome to the AI Intake Assistant") and footer ("(c) 2026 Company Name. All rights reserved.") across all pages.

#### Conversational Intake Page

- **FR-F-10**: On navigation to `/intake/{session_id}`, fetch session status via `GET /api/sessions/{session_id}/status`. If session not found, redirect to landing page with error toast.
- **FR-F-11**: Display intake title and subtitle at the top of the page, below the header bar. Both come from the backend session/config response.
- **FR-F-12**: Horizontal step indicator showing named phases from config. Active step: colored circle (brand red), bold label. Completed: checkmark in circle. Upcoming: gray circle, muted label. Steps connected by horizontal lines. Hidden if config has no steps.
- **FR-F-13**: Linear progress bar below the stepper. Left label: "Step N of M". Right label: step name. Fill proportional to `questions_answered / total_questions`. Updated from `progress` SSE events.
- **FR-F-14**: Step context banner at top of chat area with colored left border (red accent). Shows current step number, name, and description. Updates on `step_change` SSE events.
- **FR-F-15**: Scrollable chat message area with auto-scroll to latest message. Messages displayed chronologically. Assistant messages: left-aligned, light gray background, role label "AI ASSISTANT", timestamp. User messages: distinguishable background, role label "USER", timestamp.
- **FR-F-16**: Streaming display — assistant messages appear incrementally as `message` SSE events arrive, providing a real-time typing effect.
- **FR-F-17**: Typing indicator (three bouncing dots with "AI ASSISTANT" label) while `isStreaming === true`.
- **FR-F-18**: Inline dropdown control rendered as clickable pill/button options when `ui_control` SSE event with `control: "dropdown"` is received. Single selection. On click, send selection as chat message. Control becomes read-only after selection.
- **FR-F-19**: Inline multi-select control rendered as toggleable chip/tag options when `ui_control` SSE event with `control: "multi-select"` is received. Multiple selections. Include "Submit" button to confirm. On submit, send selected values as chat message. Control becomes read-only after submission.
- **FR-F-20**: Right sidebar (hidden on mobile, collapsible on tablet) with circular progress indicator (donut/ring chart showing completion percentage) updated from `progress` SSE events.
- **FR-F-21**: Help panel in sidebar with heading "Need Help?", body text, and tips: "Answer questions at your own pace", "Say 'I don't know' and the assistant will help", "Skip optional questions when prompted", "Your progress is automatically saved".
- **FR-F-22**: Chat input at the bottom, full-width. Placeholder: "Type your response here...". Send button (arrow icon). Enter to send, Shift+Enter for new line. Disabled while `isStreaming === true`. Auto-focus on page load.
- **FR-F-23**: Submission success state on `submission_result` SSE event: green checkmark, "Your intake has been submitted!", ticket ID as clickable link (opens in new tab), "Thank you for your submission." Hide chat input. Update progress ring to 100%. Show "Back to Home" button.
- **FR-F-24**: Error handling: SSE connection failure shows toast with automatic retry (exponential backoff, max 3 attempts). Session not found redirects to landing page. Submission error shows inline error with "Retry" button. Backend unavailable shows full-page error state.
- **FR-F-25**: Responsive behavior: Desktop (>=1200px) full layout with sidebar. Tablet (768-1199px) sidebar collapses to toggleable drawer, stepper shows abbreviated labels. Mobile (<768px) sidebar hidden (hamburger menu), stepper replaced by "Step N of M" text, chat takes full width.
- **FR-F-26**: Navigation: back button or breadcrumb to return to landing page with confirmation dialog ("You have an intake in progress. Are you sure you want to leave? Your progress is saved."). Browser back triggers same dialog.
- **FR-F-27**: All interactive elements keyboard navigable (Tab, Enter, Escape). Cards focusable with `role="button"` and `tabIndex={0}`. Disabled cards have `aria-disabled="true"`. Search input has `aria-label="Search intakes"`. Chat messages use `role="log"` and `aria-live="polite"`. Progress bar uses `role="progressbar"` with `aria-valuenow/min/max`. Color contrast meets WCAG 2.1 AA. Visible focus indicators.

### FastAPI Backend Requirements (FR-A)

#### REST Endpoints

- **FR-A-1**: `GET /api/configs` — Return all registered intake configurations (enabled and disabled) with display metadata: id, product name, description, icon, enabled flag, question_count, required_count, optional_count, steps array.
- **FR-A-2**: `POST /api/sessions` — Accept `user_id` and `product` (config ID). Load the config, create an ADK session with initial state, return session_id, product name, description, total/required/optional question counts, and steps.
- **FR-A-3**: `POST /api/chat/{session_id}` — Accept `message` and `user_id`. Route the message to the ADK agent runner. Return an SSE stream (`Content-Type: text/event-stream`) with events for the agent's response.
- **FR-A-4**: `GET /api/sessions/{session_id}/status` — Return current session progress: session_id, product, description, current_question_index, total_questions, questions_answered, questions_remaining, status (in_progress/completed/submitted), current_step, steps array with per-step status (completed/active/upcoming), ticket_id, ticket_url.

#### SSE Event Production

- **FR-A-5**: Produce `message` events containing agent text responses. Support chunked delivery for streaming effect.
- **FR-A-6**: Produce `ui_control` events when the current question is type `dropdown` or `multi-select`, containing control type, options array (label/value pairs), and required flag.
- **FR-A-7**: Produce `progress` events after each question is completed or skipped, containing current_question_index, total_questions, questions_answered, questions_remaining.
- **FR-A-8**: Produce `step_change` events when the user progresses to a new step (not every question — only step transitions), containing step_index, step_id, step_name, step_description.
- **FR-A-9**: Produce `tool_call` events when agents invoke tools, containing the tool name (informational — lets the frontend show "Submitting to Jira...").
- **FR-A-10**: Produce `submission_result` events after platform submission, containing status (submitted/error), ticket_id, ticket_url.
- **FR-A-11**: Produce `error` events on failures, containing message and retryable flag.
- **FR-A-12**: Produce `[DONE]` signal at the end of each SSE stream.

#### Infrastructure

- **FR-A-13**: CORS configuration allowing the frontend dev server (localhost:5173) to access the backend.
- **FR-A-14**: Config loading: scan the configs directory on startup, validate each YAML file against the Pydantic schema, log results. Serve the validated catalog via `GET /api/configs`.
- **FR-A-15**: Session management: use ADK InMemorySessionService. Create sessions with initial state including config, question tracking, and empty answers dict.
- **FR-A-16**: Generate a unique `trace_id` for each `POST /api/chat/{session_id}` request. Propagate it through all agent processing and logging within that request cycle.

#### Logging & Auditing

- **FR-A-17**: Configure four structured log streams (JSONL format): `app.log` (application events), `agent_audit.log` (LLM calls, agent decisions, tool invocations), `conversation_audit.log` (user messages, assistant responses), `platform_audit.log` (external API calls).
- **FR-A-18**: Every log entry includes common fields: timestamp (ISO 8601 UTC), level, logger name, event type, trace_id, session_id, user_id, product.
- **FR-A-19**: Application log captures: startup summary (configs loaded, adapters registered, environment), config load results, HTTP request/response (method, path, status, latency), unhandled exceptions with stack traces.
- **FR-A-20**: Agent audit log captures: every LLM request (agent name, model, full prompt), every LLM response (response text, token usage, latency), agent transfers (source, target, reason), tool calls and results, validation decisions (question ID, user response excerpt, pass/fail, criteria evaluated, guidance generated, attempt number), assist triggers.
- **FR-A-21**: Conversation audit log captures: every user message (full text, question context), every assistant response (full text, responding agent, retry flag), UI control events, step changes, session start (session ID, user ID, product, total questions), session complete (outcome, ticket ID, duration, total LLM calls, total tokens).
- **FR-A-22**: Platform audit log captures: every external API request (platform type, method, sanitized URL, sanitized payload), every response (status code, body, latency), successful submissions (ticket ID, ticket URL), submission errors.
- **FR-A-23**: Sanitize sensitive data before logging: redact API tokens, passwords, and secrets. Strip credentials from URLs. Log user message text in full (required for audit trail).
- **FR-A-24**: Use RotatingFileHandler (50 MB per file, 10 backup files) for log rotation in MVP.
- **FR-A-25**: Create an `AuditLogger` utility class that accepts session_id, user_id, product, and trace_id and provides typed methods for emitting each event type to the correct log stream.
- **FR-A-26**: Integrate logging with the chat endpoint: create an AuditLogger per request, log incoming user messages, log outgoing assistant messages and tool calls within the SSE event stream.

### ADK Agent Requirements (FR-G)

#### Agent Hierarchy

- **FR-G-1**: Build a Root Orchestrator (LlmAgent) as the dynamic entry point. Manages overall flow — loads config from session state, greets the user, delegates to the intake loop.
- **FR-G-2**: Build an Intake Loop (LoopAgent, outer) that iterates over all questions in the config. Exit condition: all questions processed.
- **FR-G-3**: Build a Question Cycle (LoopAgent, inner, nested) that retries a single question until validated or max attempts reached. Exit condition: validated=True OR attempts >= 3 OR skipped=True.
- **FR-G-4**: Build a Question Sequence (SequentialAgent) with ordered steps: Ask Agent -> Router Agent -> State Updater.
- **FR-G-5**: Build an Ask Agent (LlmAgent) that presents the current question. Adapts presentation for question type (text/dropdown/multi-select). On retry, includes validation guidance from previous attempt. For optional questions, notes user can say "skip".
- **FR-G-6**: Build a Router Agent (LlmAgent with `transfer_to_agent`) that classifies the user's response and routes to: Validation Agent (substantive answer), Assist Agent ("I don't know"), or skip_question_tool ("skip" for optional questions only).
- **FR-G-7**: Build a Validation Agent (LlmAgent) that evaluates the user's answer against the criteria in the config (min_length, must_include_keywords, format, requires_justification, max_selections, guideline). Returns pass/fail with guidance for retries.
- **FR-G-8**: Build an Assist Agent (LlmAgent) that synthesizes prior answers, the current question's guideline, and conversation context to suggest or draft an answer when the user says "I don't know", "not sure", "help me", or similar.
- **FR-G-9**: Build a Submission Agent (SequentialAgent) with steps: field aggregation (FunctionTool) -> review summary (LlmAgent presenting summary for user confirmation) -> platform submit (FunctionTool calling adapter).

#### Agent Tools

- **FR-G-10**: Build a state updater tool (FunctionTool) that stores the answer, increments attempt count, sets loop exit flags (validated, skipped), and advances the question index.
- **FR-G-11**: Build a skip question tool (FunctionTool) that skips optional questions by applying the configured `skip_default` value. Reject skip attempts on required questions.
- **FR-G-12**: Build a field aggregation tool (FunctionTool) that maps validated answers to platform fields per config, applies aggregation templates where configured (separator, template with `{question_id}` placeholders), and omits fields where skipped answers have null skip_default.
- **FR-G-13**: Build a submit intake tool (FunctionTool) that reads platform type from config, gets the adapter from the registry, calls `adapter.submit()` with the aggregated payload, and updates session state with ticket_id and ticket_url.

#### Configuration

- **FR-G-14**: Build YAML config loading and validation using Pydantic models. Validate: product name, platform config (type + required fields per platform), questions (id, text, type, required, platform_field, criteria with guideline), options required for dropdown/multi-select, skip_default not allowed on required questions, field aggregation references.
- **FR-G-15**: Support the `steps` section in YAML configs — optional grouping of questions into named phases with id, name, description, and question_ids. If omitted, stepper is hidden.
- **FR-G-16**: Support all YAML config fields: product, description, icon, enabled, steps, platform (type + config), questions (id, text, type, required, platform_field, options, skip_default, criteria), field_aggregation.

#### Adapters

- **FR-G-17**: Build a `SubmissionAdapter` abstract base class with `submit(payload, platform_config) -> SubmissionResult` and `validate_connection(platform_config) -> bool` methods.
- **FR-G-18**: Build an adapter registry that maps platform type strings to adapter classes and provides a `get_adapter(platform_type)` lookup function.
- **FR-G-19**: Build a Jira adapter (fully implemented) using `atlassian-python-api`. `submit()` creates a Jira issue with project key, issue type, and mapped fields from the payload. `validate_connection()` tests credentials. Credentials from environment variables (JIRA_BASE_URL, JIRA_USER_EMAIL, JIRA_API_TOKEN).
- **FR-G-20**: Build ServiceNow and webhook adapter stubs — classes that implement the interface but are not registered in the adapter registry for MVP1.

#### Session State

- **FR-G-21**: Maintain session state with: product, config (loaded YAML), current_question_index, total_questions, current_question_validated, current_question_attempts, current_guidance, answers dict (per question: response, validated, skipped, attempts), submission_payload, ticket_id, ticket_url.
- **FR-G-22**: Enforce a retry limit of 3 validation attempts per question. After 3 failed attempts, accept the best available answer and move on.

#### ADK Logging Integration

- **FR-G-23**: Build ADK callback handlers that automatically log all LLM requests and responses (agent name, model, prompts, response text, token usage, latency) without modifying each agent individually.
- **FR-G-24**: Log agent transfers (source, target, reason) via ADK callbacks.
- **FR-G-25**: Integrate logging into the Jira adapter: log platform API requests (sanitized), responses (status code, latency), successful submissions (ticket ID, URL), and errors.

---

## 6. API Contract

This is the complete interface between the frontend and backend. Both teams build against this contract independently.

### Base URLs

```
Backend: http://localhost:8000/api
Frontend: http://localhost:5173 (proxies /api to backend via Vite)
```

### `GET /api/configs`

Returns all registered intake configurations for the catalog page.

**Response:**
```json
{
  "configs": [
    {
      "id": "product_feature_intake",
      "product": "Product Feature Intake",
      "description": "Submit a product feature request with business case and technical requirements",
      "icon": "sparkles",
      "enabled": true,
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
      "id": "genai_idea",
      "product": "Submit a Gen AI Idea",
      "description": "Propose use cases for generative AI to enhance operations and customer experience",
      "icon": "brain",
      "enabled": false,
      "question_count": 0,
      "required_count": 0,
      "optional_count": 0,
      "steps": []
    }
  ]
}
```

### `POST /api/sessions`

Creates a new intake session.

**Request:**
```json
{
  "user_id": "user-123",
  "product": "product_feature_intake"
}
```

**Response:**
```json
{
  "session_id": "sess-abc-123",
  "product": "Product Feature Intake",
  "description": "Submit a product feature request with business case and technical requirements",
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

### `POST /api/chat/{session_id}`

Sends a user message and returns an SSE stream.

**Request:**
```json
{
  "message": "The business problem is improving checkout conversion rates...",
  "user_id": "user-123"
}
```

**Response:** `Content-Type: text/event-stream`

### `GET /api/sessions/{session_id}/status`

Returns current session progress.

**Response:**
```json
{
  "session_id": "sess-abc-123",
  "product": "Product Feature Intake",
  "description": "Submit a product feature request with business case and technical requirements",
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

| Event Type | Purpose | Key Fields |
|------------|---------|------------|
| `message` | Agent text response (may arrive in chunks) | `content` |
| `ui_control` | Inline UI component signal | `control` (dropdown/multi-select), `options`, `required` |
| `progress` | Question progress update | `current_question_index`, `total_questions`, `questions_answered`, `questions_remaining` |
| `step_change` | Step transition | `step_index`, `step_id`, `step_name`, `step_description` |
| `tool_call` | Agent tool invocation (informational) | `name` |
| `submission_result` | Ticket created or error | `status`, `ticket_id`, `ticket_url` |
| `error` | Error event | `message`, `retryable` |
| `[DONE]` | Stream complete signal | — |

### Vite Proxy Configuration

```typescript
// frontend/vite.config.ts
server: {
  port: 5173,
  proxy: {
    '/api': {
      target: 'http://localhost:8000',
      changeOrigin: true,
    },
  },
}
```

---

## 7. Non-Goals (Out of Scope)

- **Authentication / Authorization**: No user auth for MVP1. Local use only.
- **Docker / Cloud Deployment**: No containerization or cloud infrastructure.
- **Database-backed sessions**: MVP1 uses ADK InMemorySessionService. No persistent session storage.
- **MongoDB config storage**: MVP1 uses YAML files on the filesystem. MongoDB is a production concern.
- **ServiceNow / Webhook adapters**: Stubs only. Not registered in the adapter registry for MVP1.
- **Duplicate detection (MVP2)**: No duplicate search before submission. This is the entire scope of MVP2.
- **Admin UI for config management**: Configs are edited as YAML files. No web-based editor.
- **Multi-user / concurrent sessions**: Not a focus for MVP1 local development.
- **Real-time alerting / monitoring dashboards**: Logs are local files searchable with `jq`.
- **Log aggregation platforms (Splunk, ELK, Cloud Logging)**: Future production concern.
- **Frontend client-side logging**: Out of scope.
- **Hot-reload of YAML configs**: Requires backend restart to pick up new configs.

---

## 8. Design Considerations

### Visual Design

- **Color palette**: Brand red (#CC0000) for header, progress, active steps. Gold/amber (#D4A843) for enabled card accent bars. Gray (#CCCCCC) for disabled cards. Light gray (#F7F7F7) for assistant message backgrounds. White (#FFFFFF) for user messages.
- **Typography**: System font stack or brand font. Body 14-16px, chat messages 14-15px, timestamps 12px muted gray.
- **Iconography**: Lucide React icons. Predefined icon map: sparkles, chart-bar, cog, headphones, code, shield, database, users, brain, plus a default (FileText).

### Demo Grid — 12 Intake Cards

| # | Name | Description | Enabled | Icon |
|---|------|-------------|---------|------|
| 1 | Product Feature Intake | Submit a product feature request with business case and technical requirements | **Yes** | sparkles |
| 2 | Submit a Gen AI Idea | Propose use cases for generative AI to enhance operations and customer experience | No | brain |
| 3 | Request Analytics Support | Request data and insights to support your business operations | No | chart-bar |
| 4 | Automation Intake | Submit a request to automate your operations and processes | No | cog |
| 5 | Request Support | Submit a request to our support team for assistance | No | headphones |
| 6 | Security Review Request | Request a security review for your application or infrastructure | No | shield |
| 7 | Data Engineering Request | Request data pipeline, ETL, or data platform support | No | database |
| 8 | Cloud Infrastructure Request | Request cloud infrastructure provisioning or changes | No | cloud |
| 9 | API Integration Request | Request a new API integration or changes to existing integrations | No | code |
| 10 | UX Research Request | Request user research, usability testing, or design review | No | users |
| 11 | Compliance Review | Submit a compliance review request for regulatory requirements | No | file-check |
| 12 | Performance Optimization | Request performance analysis and optimization for your application | No | zap |

Card 1 is connected to a real backend config (`product_feature_intake.yaml`). Cards 2-12 are disabled configs returned by the backend with `enabled: false`.

---

## 9. Technical Considerations

### Cross-Track Dependencies

- The **frontend cannot implement the chat page** until the SSE event types are finalized and the backend produces them. The API contract (Section 6) is the integration point.
- The **FastAPI backend cannot produce agent responses** until the ADK agents are built and the runner is wired up.
- The **ADK agents cannot submit to Jira** until the adapter is implemented and credentials are configured.
- **Logging callbacks** should be wired into the ADK runner early so all agent events are captured from the start.

### Recommended Build Order

1. **ADK Agents + Tools + Adapter** — get the agent hierarchy working with a test config.
2. **FastAPI endpoints + SSE streaming** — wire up the API layer to the agent runner.
3. **Frontend** — build against the live API (or mock SSE responses for parallel development).
4. **Logging** — integrate logging callbacks and audit logger throughout.

### Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Frontend | React 18+ (TypeScript), Vite, Tailwind CSS, shadcn/ui, Zustand, React Router v6, Lucide React | UI application |
| Backend API | FastAPI, uvicorn | REST/SSE endpoints |
| Agent Framework | Google ADK | Multi-agent orchestration |
| LLM | Gemini 2.0 Flash (via ADK) | Reasoning for all agents |
| Config | PyYAML + Pydantic | YAML loading and validation |
| Session Store | ADK InMemorySessionService | Conversation state |
| Jira Integration | atlassian-python-api | Jira REST API |
| HTTP Client | httpx | Async HTTP (adapter stubs) |
| Logging | Python logging (JSONFormatter, RotatingFileHandler) | Structured JSONL logs |

### Environment Variables (Backend `.env`)

| Variable | Required | Description |
|----------|----------|-------------|
| `GOOGLE_API_KEY` | Yes | Gemini API key for ADK |
| `JIRA_BASE_URL` | Yes | Jira instance URL |
| `JIRA_USER_EMAIL` | Yes | Jira service account email |
| `JIRA_API_TOKEN` | Yes | Jira service account API token |
| `SNOW_USERNAME` | No | ServiceNow (future) |
| `SNOW_PASSWORD` | No | ServiceNow (future) |

---

## 10. Success Metrics

1. **End-to-end intake completion**: A user can select "Product Feature Intake" from the catalog, complete all questions through the chat interface, and have a Jira ticket created with properly structured, validated data.
2. **Validation effectiveness**: When a user provides an insufficient answer, the system rejects it with specific guidance and allows retry (up to 3 attempts).
3. **Assistance works**: When a user says "I don't know", the system synthesizes context and suggests a draft answer.
4. **All question types work**: Text, dropdown, and multi-select questions render correctly with inline controls and user selections are captured.
5. **Progress tracking**: Step indicator, progress bar, and sidebar ring all update correctly as the user progresses through questions.
6. **Streaming experience**: Agent responses stream to the frontend in real time via SSE, not in a single block.
7. **Logging completeness**: All four log streams capture their respective events with correct structure, and a complete conversation can be reconstructed from the logs.
8. **Config-driven behavior**: Adding a new intake requires only adding a YAML file and restarting the backend — no code changes.
9. **Demo readiness**: The 12-card catalog page looks polished, the enabled intake works end-to-end, and the disabled cards communicate "Coming Soon".

---

## 11. Open Questions

1. **Product Feature Intake YAML**: The user will create the YAML config for the enabled "Product Feature Intake". What questions, validation criteria, steps, and Jira field mappings will it include?
2. **Disabled card configs**: Should all 11 disabled cards be defined as minimal YAML configs in the backend (for API-driven catalog), or can some be hardcoded in the frontend for the demo?
3. **Session ID format**: Should session IDs use UUIDs, or a prefixed format like `sess-{uuid}`?
4. **Streaming granularity**: Should `message` SSE events be sent per-token, per-sentence, or per-complete-response? Per-token provides the best streaming experience but increases event volume.
5. **Retry UX**: After 3 failed validation attempts, should the system show a message explaining it's accepting the best available answer, or silently move on?
6. **ADK version**: Which specific version of Google ADK should be pinned in requirements.txt?
