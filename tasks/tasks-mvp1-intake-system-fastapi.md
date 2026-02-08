# MVP1 Conversational Intake System — FastAPI Backend Tasks

## Track

**FastAPI Backend (API Layer)**

## Dependencies

- Can begin scaffolding and endpoint structure immediately — no dependencies on other tracks.
- The chat SSE endpoint (Task 4.0) requires the ADK agent runner to produce real responses. For initial development, use a mock/stub runner that returns canned SSE events. The real runner is wired in during integration.
- Pydantic API models can be built from the API contract spec without waiting on other tracks.
- Config service depends on YAML config files existing in `backend/app/configs/`. Coordinate with ADK Agents track (Task 8.0) for the actual config files, or create minimal test configs.

## Relevant Files

- `backend/app/main.py` - FastAPI entry point, CORS config, startup logging, route registration.
- `backend/app/routes/__init__.py` - Route package init.
- `backend/app/routes/config.py` - GET /api/configs endpoint.
- `backend/app/routes/sessions.py` - POST /api/sessions, GET /api/sessions/{id}/status endpoints.
- `backend/app/routes/chat.py` - POST /api/chat/{session_id} SSE streaming endpoint.
- `backend/app/models/__init__.py` - Models package init.
- `backend/app/models/schemas.py` - Pydantic request/response/SSE event models.
- `backend/app/services/__init__.py` - Services package init.
- `backend/app/services/config_service.py` - ConfigService ABC, FileConfigService implementation.
- `backend/app/services/audit_logger.py` - AuditLogger utility class.
- `backend/app/logging_config.py` - Logger setup, JSONFormatter, RotatingFileHandler.
- `backend/requirements.txt` - Python dependencies.
- `backend/.env` - Environment variables (not committed).
- `backend/.gitignore` - Git ignore rules.
- `backend/tests/test_config_endpoint.py` - Tests for config endpoint.
- `backend/tests/test_session_endpoints.py` - Tests for session endpoints.
- `backend/tests/test_chat_endpoint.py` - Tests for chat SSE endpoint.
- `backend/tests/test_config_service.py` - Tests for FileConfigService.
- `backend/tests/test_logging.py` - Tests for logging infrastructure.
- `backend/tests/test_audit_logger.py` - Tests for AuditLogger.

### Notes

- Run tests with `pytest` from the `backend/` directory.
- Follow the project coding standards in `CLAUDE.md`: every function needs a Google-style docstring with description, Args, and Returns. Code must be commented and readable by a junior developer.
- Use type hints on all function signatures and return types.
- No `print()` in committed code — use Python's `logging` module.
- Prefer Pydantic models over raw dictionaries for structured data.
- Use f-strings for string formatting.
- **Task summaries** are saved to `tasks/task_summaries/` after each parent task's implementation sub-tasks are complete.
- **Code reviews** are saved to `tasks/code_reviews/` after each task summary.
- **Code cleanup** is performed after each code review — remove all temporary files, debug scripts, scratch notes, and anything not in the established project structure.
- All three steps are mandatory before moving to the next parent task.

## Instructions for Completing Tasks

**IMPORTANT:** As you complete each task, you must check it off in this markdown file by changing `- [ ]` to `- [x]`. This helps track progress and ensures you don't skip any steps.

Example:
- `- [ ] 1.1 Read file` → `- [x] 1.1 Read file` (after completing)

Update the file after completing each sub-task, not just after completing an entire parent task.

**IMPORTANT:** Every parent task ends with three mandatory steps:
1. **Write task summary** → save to `tasks/task_summaries/`. See the Task Summary Documents section in `generate-tasks.md` for the required format.
2. **Code review** → walk through the code with the user, then save the review document to `tasks/code_reviews/`. See the Code Review Documents section in `generate-tasks.md` for the required format.
3. **Code cleanup** → remove all temporary files, debug scripts, scratch markdown, backup copies, and any files not in the established project structure. Present the list to the user for confirmation before deleting. See the Code Cleanup section in `generate-tasks.md`.

Do not start the next parent task until all three are complete.

## Tasks

- [ ] 0.0 Create feature branch
  - [ ] 0.1 Create and checkout a new branch: `git checkout -b feature/mvp1-intake-system-fastapi`

- [ ] 1.0 Project scaffolding & base configuration
  - [x] 1.1 Create the `backend/` directory structure: `app/`, `app/routes/`, `app/agents/`, `app/agents/tools/`, `app/adapters/`, `app/configs/`, `app/models/`, `app/services/`, `tests/`, `logs/`. Add `__init__.py` files in each Python package directory
  - [x] 1.2 Create `backend/requirements.txt` with all dependencies: `fastapi`, `uvicorn[standard]`, `pyyaml`, `pydantic`, `python-dotenv`, `google-adk`, `google-genai`, `atlassian-python-api`, `httpx`, `pytest`, `pytest-asyncio`, `httpx` (for test client)
  - [x] 1.3 Create `backend/.env.example` as a template with all required environment variables (GOOGLE_API_KEY, JIRA_BASE_URL, JIRA_USER_EMAIL, JIRA_API_TOKEN, SNOW_USERNAME, SNOW_PASSWORD) with placeholder values and comments explaining each
  - [x] 1.4 Create `backend/.gitignore` — include: `venv/`, `__pycache__/`, `.env`, `logs/`, `*.pyc`, `.pytest_cache/`
  - [ ] 1.5 Create `backend/app/main.py` — initialize FastAPI app with title "Agentic Intake System API". Add CORS middleware allowing origin `http://localhost:5173` (frontend dev server) with all methods and headers. Load environment variables from `.env` using `python-dotenv`. Register route modules (config, sessions, chat) under the `/api` prefix. Add a lifespan or startup event that logs the startup summary. Docstring on the module explaining its purpose
  - [ ] 1.6 Verify the backend starts with `uvicorn app.main:app --reload --port 8000` and returns a response on the root or health endpoint
  - [ ] 1.7 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-1.md`
  - [ ] 1.8 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-fastapi-task-1.md`
  - [ ] 1.9 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 2.0 Pydantic API models & config service
  - [ ] 2.1 Create `backend/app/models/schemas.py` — define Pydantic request models: `CreateSessionRequest` (user_id: str, product: str), `ChatRequest` (message: str, user_id: str). Google-style docstrings on each class describing all fields
  - [ ] 2.2 In `schemas.py` — define response models: `StepSummary` (id: str, name: str), `StepStatusInfo` (id: str, name: str, status: Literal["completed", "active", "upcoming"]), `ConfigSummary` (id, product, description, icon, enabled, question_count, required_count, optional_count, steps: list[StepSummary]), `ConfigListResponse` (configs: list[ConfigSummary]), `SessionInfo` (session_id, product, description, total_questions, required_questions, optional_questions, steps: list[StepSummary]), `CurrentStep` (index: int, id: str, name: str), `SessionStatus` (session_id, product, description, current_question_index, total_questions, questions_answered, questions_remaining, status: Literal["in_progress", "completed", "submitted"], current_step: CurrentStep | None, steps: list[StepStatusInfo], ticket_id: str | None, ticket_url: str | None). Docstrings on each
  - [ ] 2.3 In `schemas.py` — define SSE event models (used for documentation and serialization): `MessageEvent` (type="message", content: str), `UIControlEvent` (type="ui_control", control: Literal["dropdown", "multi-select"], options: list[dict], required: bool), `ProgressEvent` (type="progress", current_question_index, total_questions, questions_answered, questions_remaining), `StepChangeEvent` (type="step_change", step_index, step_id, step_name, step_description), `ToolCallEvent` (type="tool_call", name: str), `SubmissionResultEvent` (type="submission_result", status: Literal["submitted", "error"], ticket_id: str | None, ticket_url: str | None), `ErrorEvent` (type="error", message: str, retryable: bool). Docstrings on each
  - [ ] 2.4 Create `backend/app/services/config_service.py` — define `ConfigService` ABC with two abstract methods: `async def list_configs() -> list[dict]` (return catalog entries for the landing page) and `async def get_config(config_id: str) -> dict | None` (return full config for session creation). Google-style docstrings on the class and each method
  - [ ] 2.5 In `config_service.py` — implement `FileConfigService(ConfigService)`. Constructor accepts `config_dir: str` (default "app/configs"). `list_configs()`: scan directory for `.yaml` files, parse each with PyYAML, validate with the IntakeConfig Pydantic model (imported from ADK agents track — use a lightweight validation or skip validation for now if that model isn't built yet), build ConfigSummary-compatible dicts. `get_config()`: load a specific YAML file by ID. Handle missing files and invalid YAML with clear error messages and logging. Docstrings on all methods
  - [ ] 2.6 Wire the config service into `app/main.py` — instantiate `FileConfigService` at startup. If `MONGO_URI` env var is present, log a message that MongoDB support is planned but use FileConfigService for now. Store the config service instance as app state (e.g., `app.state.config_service`)
  - [ ] 2.7 Write tests for `FileConfigService`: test with a valid YAML config (returns correct fields), test with a missing config directory (handles gracefully), test with an invalid YAML file (logs error, excludes from catalog), test that disabled configs are included in the catalog
  - [ ] 2.8 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-2.md`
  - [ ] 2.9 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-fastapi-task-2.md`
  - [ ] 2.10 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 3.0 Config & session endpoints
  - [ ] 3.1 Create `backend/app/routes/config.py` — implement `GET /api/configs`. Retrieve the config service from app state. Call `list_configs()`. Return a `ConfigListResponse` with all configs (enabled and disabled) including display metadata: id, product, description, icon, enabled, question_count, required_count, optional_count, steps. Handle errors with 500 and meaningful message. Docstring on the route function
  - [ ] 3.2 Create `backend/app/routes/sessions.py` — implement `POST /api/sessions`. Accept `CreateSessionRequest` body. Load the full config via `config_service.get_config(request.product)`. If config not found, return 404 with message. Create an ADK session using `InMemorySessionService` with initial state: product, config, current_question_index=0, total_questions, current_question_validated=False, current_question_attempts=0, current_guidance=None, answers={}. Generate a session_id (UUID). Return `SessionInfo` with session details. Docstring on the route function
  - [ ] 3.3 In `sessions.py` — implement `GET /api/sessions/{session_id}/status`. Retrieve the session from `InMemorySessionService`. If not found, return 404. Read session state and compute: questions_answered (count of answers with validated=True or skipped=True), questions_remaining, status ("in_progress"/"completed"/"submitted"), current_step (from steps config based on current_question_index), steps array with per-step status (completed if all step's questions are answered, active if current question is in this step, upcoming otherwise). Return `SessionStatus`. Docstring on the route function
  - [ ] 3.4 Register both route modules in `app/main.py` with the `/api` prefix
  - [ ] 3.5 Write tests for `GET /api/configs`: returns 200 with configs list, includes enabled and disabled configs, response matches `ConfigListResponse` schema
  - [ ] 3.6 Write tests for `POST /api/sessions`: returns 201 with session info, returns 404 for unknown product, session state is initialized correctly
  - [ ] 3.7 Write tests for `GET /api/sessions/{id}/status`: returns correct progress, returns 404 for invalid session, step statuses are computed correctly
  - [ ] 3.8 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-3.md`
  - [ ] 3.9 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-fastapi-task-3.md`
  - [ ] 3.10 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 4.0 Chat SSE endpoint
  - [ ] 4.1 Create `backend/app/routes/chat.py` — implement `POST /api/chat/{session_id}`. Accept `ChatRequest` body. Retrieve session from `InMemorySessionService`. If not found, return 404. Create a `types.Content` with the user message. Return a `StreamingResponse` with `media_type="text/event-stream"`. Docstring on the route function explaining the SSE contract
  - [ ] 4.2 Implement the `event_stream()` async generator inside the chat route. Iterate over `runner.run_async()` events. For each event: if `is_final_response()`, emit a `message` SSE event with the text content. If `get_function_calls()`, emit `tool_call` SSE events for each function call. At the end, emit `data: [DONE]\n\n`
  - [ ] 4.3 Implement `trace_id` generation — create a helper function `generate_trace_id() -> str` that returns `f"tr-{uuid.uuid4().hex[:12]}"`. Generate a new trace_id at the start of each chat request. Store it for logging propagation
  - [ ] 4.4 Implement `ui_control` event emission — after processing agent events, check the current question type from session state. If the current question is `dropdown` or `multi-select`, emit a `ui_control` SSE event with the control type, options, and required flag. Only emit this once per question (check a flag in state)
  - [ ] 4.5 Implement `progress` event emission — after the state updater advances the question index, emit a `progress` SSE event with current_question_index, total_questions, questions_answered, questions_remaining. Compute these from the session state answers dict
  - [ ] 4.6 Implement `step_change` event emission — compare the step of the previous question index with the step of the new question index. If they differ, emit a `step_change` SSE event with the new step's index, id, name, and description. Determine step from the config's `steps` section by checking which step's `question_ids` contains the current question
  - [ ] 4.7 Implement `submission_result` event emission — if the state updater sets `ticket_id` and `ticket_url`, emit a `submission_result` SSE event with status="submitted", ticket_id, and ticket_url
  - [ ] 4.8 Implement `error` event emission — wrap the event stream processing in try/except. On exception, emit an `error` SSE event with the error message and `retryable: true` for transient errors, `retryable: false` for permanent errors. Log the exception
  - [ ] 4.9 For initial development before ADK agents are available, create a helper function `mock_agent_response(message, session_state)` that returns a canned sequence of SSE events (message + progress) so the endpoint can be tested end-to-end without the agent runner. Guard this behind an environment variable `USE_MOCK_AGENT=true`
  - [ ] 4.10 Register the chat route in `app/main.py` with the `/api` prefix
  - [ ] 4.11 Write tests for the chat endpoint: test SSE stream format (data: lines, [DONE] terminator), test message event emission, test error handling (invalid session returns 404), test ui_control event for dropdown question, test progress event after question advance
  - [ ] 4.12 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-4.md`
  - [ ] 4.13 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-fastapi-task-4.md`
  - [ ] 4.14 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 5.0 Structured logging infrastructure
  - [ ] 5.1 Create `backend/app/logging_config.py` — implement `JSONFormatter(logging.Formatter)` class. The `format()` method builds a JSON object with: timestamp (ISO 8601 UTC with milliseconds), level, logger name. Merges `event_data` from the log record's extra dict. Includes exception info (type, message, traceback) if present. Serializes to a single-line JSON string using `json.dumps(default=str, ensure_ascii=False)`. Docstring on the class
  - [ ] 5.2 In `logging_config.py` — implement `setup_logging()` function. Creates 4 log streams, each with its own `RotatingFileHandler` (50 MB max, 10 backups) and the `JSONFormatter`: (1) `app` logger → `logs/app.log` (level DEBUG), (2) `agent_audit` logger → `logs/agent_audit.log` (level DEBUG), (3) `conversation_audit` logger → `logs/conversation_audit.log` (level INFO), (4) `platform_audit` logger → `logs/platform_audit.log` (level INFO). Also add a `StreamHandler` to stdout (level INFO) on the `app` logger for development visibility. Create the `logs/` directory if it doesn't exist. Docstring on the function
  - [ ] 5.3 Add `logs/` to `backend/.gitignore` if not already present
  - [ ] 5.4 Create `backend/app/services/audit_logger.py` — implement `AuditLogger` class. Constructor accepts `session_id`, `user_id`, `product`, `trace_id`. Stores references to the four named loggers. Implements a `_base_fields()` method that returns the common fields dict. Implements a `_emit(logger, level, event, **fields)` method that logs with the merged event data. Docstring on the class
  - [ ] 5.5 In `audit_logger.py` — implement agent event methods: `llm_request(agent_name, model, prompt_messages, **kwargs)`, `llm_response(agent_name, model, response_text, token_usage, latency_ms, **kwargs)`, `agent_transfer(source, target, reason)`, `tool_call(agent_name, tool_name, input_params)`, `tool_result(agent_name, tool_name, result, latency_ms, success)`, `validation_decision(question_id, user_response, result, attempt, criteria, guidance)`. Each emits to `agent_audit` logger. Docstring on each method
  - [ ] 5.6 In `audit_logger.py` — implement conversation event methods: `user_message(message_text, question_context)`, `assistant_message(message_text, responding_agent, is_retry, **kwargs)`, `session_start(total_questions)`, `session_complete(outcome, **kwargs)`. Each emits to `conversation_audit` logger. Docstring on each method
  - [ ] 5.7 In `audit_logger.py` — implement platform event methods: `platform_request(platform_type, method, url, payload)`, `platform_response(platform_type, status_code, response_body, latency_ms)`, `platform_submission(platform_type, ticket_id, ticket_url)`, `platform_error(platform_type, error, status_code)`. Each emits to `platform_audit` logger. Docstring on each method
  - [ ] 5.8 In `audit_logger.py` — implement sanitization methods: `_sanitize_url(url)` strips credentials from URLs (split on `@`, take the part after). `_sanitize_payload(payload)` redacts keys matching sensitive patterns (password, token, api_key, secret, authorization) with "***REDACTED***". Docstring on each
  - [ ] 5.9 In `audit_logger.py` — implement `timed(label)` context manager using `@contextmanager`. Tracks elapsed time in milliseconds using `time.perf_counter()`. Yields a dict with `latency_ms` key. Docstring
  - [ ] 5.10 Call `setup_logging()` in `app/main.py` during startup (lifespan or startup event)
  - [ ] 5.11 Write tests for `JSONFormatter`: test that output is valid JSON, test that common fields are present, test that exception info is included. Write tests for `AuditLogger`: test that `_sanitize_url` strips credentials, test that `_sanitize_payload` redacts sensitive keys, test that `timed()` returns a positive latency_ms, test that each event method logs to the correct logger with the correct event type
  - [ ] 5.12 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-5.md`
  - [ ] 5.13 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-fastapi-task-5.md`
  - [ ] 5.14 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 6.0 Logging integration with endpoints
  - [ ] 6.1 Integrate AuditLogger into the chat endpoint (`app/routes/chat.py`) — at the start of each request, create an `AuditLogger` instance with session_id, user_id, product (from session state), and the generated trace_id. Log `user_message` before processing. Log `assistant_message` for each final response event. Log `tool_call` for each function call event. Pass the audit logger through to any tools/adapters that need it
  - [ ] 6.2 Add startup logging in `app/main.py` — on startup, emit an `app.startup` event to the app logger with: config_source ("filesystem"), configs_loaded (count), configs_enabled (count of enabled), adapters_registered (list of registered adapter types), environment ("development"), log_dir ("logs/"). Then emit an `app.config_loaded` event for each loaded config with: config_id, product, enabled, question_count, platform_type, validation_result
  - [ ] 6.3 Add config error logging — when a config fails validation during startup, emit an `app.config_error` event with config_id and error details
  - [ ] 6.4 Add HTTP request/response logging middleware — create a FastAPI middleware that logs `app.request` (method, path, session_id if in path, user_id if in body) on each incoming request and `app.response` (status_code, latency_ms, session_id) on each outgoing response. Use the `timed()` context manager for latency
  - [ ] 6.5 Write tests for logging integration: test that a chat request produces user_message and assistant_message log events, test that startup produces app.startup and app.config_loaded events, test that request middleware logs app.request and app.response
  - [ ] 6.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-fastapi-task-6.md`
  - [ ] 6.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-fastapi-task-6.md`
  - [ ] 6.8 **Code cleanup** → remove temp files, verify clean directory structure
