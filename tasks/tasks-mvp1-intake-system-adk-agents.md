# MVP1 Conversational Intake System — ADK Agents Tasks

## Track

**ADK Agents (Agent Orchestration + Adapters)**

## Dependencies

- Can begin immediately for config schema, adapters, and tools — no dependencies on other tracks.
- Agent hierarchy (Tasks 4.0-6.0) can be built and tested independently using ADK's built-in testing utilities.
- The Jira adapter (Task 2.3) requires `JIRA_BASE_URL`, `JIRA_USER_EMAIL`, and `JIRA_API_TOKEN` environment variables for live testing. Unit tests should mock the Jira client.
- YAML configuration files (Task 8.0) are needed by the FastAPI config service. Coordinate with FastAPI track or create configs early.
- Logging callbacks (Task 7.0) depend on the AuditLogger from the FastAPI track (Task 5.0). Can stub the AuditLogger interface or build after FastAPI Task 5.0 is complete.

## Relevant Files

- `backend/app/models/intake_config.py` - Pydantic models for YAML config validation.
- `backend/app/adapters/__init__.py` - Adapters package init.
- `backend/app/adapters/base.py` - SubmissionAdapter ABC, SubmissionResult dataclass.
- `backend/app/adapters/registry.py` - Adapter registry and lookup.
- `backend/app/adapters/jira_adapter.py` - Jira adapter implementation.
- `backend/app/adapters/test_adapter.py` - Test adapter for demos without external platform access.
- `backend/app/adapters/servicenow_adapter.py` - ServiceNow adapter stub.
- `backend/app/adapters/webhook_adapter.py` - Webhook adapter stub.
- `backend/app/agents/__init__.py` - Agents package init.
- `backend/app/agents/orchestrator.py` - Root orchestrator builder, full agent hierarchy assembly.
- `backend/app/agents/ask_agent.py` - Ask Agent for presenting questions.
- `backend/app/agents/router_agent.py` - Router Agent for classifying responses.
- `backend/app/agents/validation_agent.py` - Validation Agent for evaluating answers.
- `backend/app/agents/assist_agent.py` - Assist Agent for helping stuck users.
- `backend/app/agents/submission_agent.py` - Submission Agent pipeline.
- `backend/app/agents/logging_callbacks.py` - ADK logging callbacks.
- `backend/app/agents/tools/__init__.py` - Tools package init.
- `backend/app/agents/tools/state_tools.py` - Session state management tools.
- `backend/app/agents/tools/skip_tool.py` - Skip optional question tool.
- `backend/app/agents/tools/aggregation_tool.py` - Field aggregation tool.
- `backend/app/agents/tools/submit_tool.py` - Platform submission tool.
- `backend/app/agents/tools/config_loader.py` - YAML config loading utility.
- `backend/app/configs/product_feature_intake.yaml` - Enabled demo config.
- `backend/app/configs/genai_idea.yaml` - Disabled placeholder config.
- `backend/app/configs/analytics_support.yaml` - Disabled placeholder config.
- `backend/app/configs/automation_intake.yaml` - Disabled placeholder config.
- `backend/app/configs/request_support.yaml` - Disabled placeholder config.
- `backend/app/configs/security_review.yaml` - Disabled placeholder config.
- `backend/app/configs/data_engineering.yaml` - Disabled placeholder config.
- `backend/app/configs/cloud_infrastructure.yaml` - Disabled placeholder config.
- `backend/app/configs/api_integration.yaml` - Disabled placeholder config.
- `backend/app/configs/ux_research.yaml` - Disabled placeholder config.
- `backend/app/configs/compliance_review.yaml` - Disabled placeholder config.
- `backend/app/configs/performance_optimization.yaml` - Disabled placeholder config.
- `backend/tests/test_intake_config.py` - Tests for YAML config validation models.
- `backend/tests/test_adapters.py` - Tests for adapter registry and Jira adapter.
- `backend/tests/test_agent_tools.py` - Tests for all agent tools.
- `backend/tests/test_agents.py` - Tests for individual agents.
- `backend/tests/test_orchestrator.py` - Tests for agent hierarchy.
- `backend/tests/test_submission_pipeline.py` - Tests for submission agent pipeline.
- `backend/tests/test_config_files.py` - Tests for YAML config file loading.

### Notes

- Run tests with `pytest` from the `backend/` directory.
- Follow the project coding standards in `CLAUDE.md`: every function needs a Google-style docstring with description, Args, and Returns. Code must be commented and readable by a junior developer.
- Use type hints on all function signatures and return types.
- No `print()` in committed code — use Python's `logging` module.
- Prefer Pydantic models and dataclasses over raw dictionaries for structured data.
- Agent tools (FunctionTools) should be small, focused functions that read/write state and call adapters. Heavy logic belongs in dedicated modules.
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

- [x] 0.0 Create feature branch
  - [x] 0.1 Create and checkout a new branch: `git checkout -b feature/mvp1-intake-system-adk-agents`

- [x] 1.0 YAML config schema & Pydantic validation
  - [x] 1.1 Create `backend/app/models/intake_config.py` — define the `Option` model with fields: `label` (str), `value` (str). Google-style docstring
  - [x] 1.2 Define the `Criteria` model with fields: `guideline` (str, required), `min_length` (int | None), `format` (str | None), `must_include_keywords` (list[str] | None), `allowed_values` (list[str] | None), `requires_justification` (bool, default False), `max_selections` (int | None). Docstring explaining each field's purpose
  - [x] 1.3 Define the `StepConfig` model with fields: `id` (str), `name` (str), `description` (str | None), `question_ids` (list[str]). Docstring
  - [x] 1.4 Define the `Question` model with fields: `id` (str), `text` (str), `type` (Literal["text", "dropdown", "multi-select"]), `required` (bool), `platform_field` (str), `criteria` (Criteria), `options` (list[Option] | None), `skip_default` (str | None). Add validator `dropdown_needs_options`: if type is dropdown or multi-select, options list must be non-empty. Add validator `required_no_skip`: if required is True, skip_default must be None. Docstring on the class and each validator
  - [x] 1.5 Define the `PlatformConfig` model with fields: `type` (Literal["jira", "servicenow", "webhook"]), `config` (dict). Add validator `validate_platform_config`: if type is "jira", require keys project_key, issue_type, base_url. If "servicenow", require instance, table. If "webhook", require url. Raise ValueError with clear message listing missing fields. Docstring
  - [x] 1.6 Define the `FieldAggregation` model with fields: `separator` (str), `template` (str). Docstring
  - [x] 1.7 Define the `IntakeConfig` model with fields: `product` (str), `description` (str | None), `icon` (str | None), `enabled` (bool, default True), `steps` (list[StepConfig] | None), `platform` (PlatformConfig), `questions` (list[Question]), `field_aggregation` (dict[str, FieldAggregation] | None). Docstring
  - [x] 1.8 Create `backend/app/agents/tools/config_loader.py` — implement `load_config(file_path: str) -> IntakeConfig` that reads a YAML file, parses it, and validates it against the `IntakeConfig` Pydantic model. Returns the validated model. Raises `ValueError` with clear messages on validation failure. Also implement `load_all_configs(config_dir: str) -> list[IntakeConfig]` that scans a directory, loads all `.yaml` files, logs errors for invalid files but continues loading the rest. Docstrings on both functions
  - [x] 1.9 Write tests in `backend/tests/test_intake_config.py`: test valid config parses correctly, test dropdown without options raises error, test multi-select without options raises error, test required question with skip_default raises error, test Jira config missing project_key raises error, test ServiceNow config missing instance raises error, test webhook config missing url raises error, test optional fields default correctly, test load_config with valid YAML file, test load_config with invalid YAML raises ValueError
  - [x] 1.10 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-1.md`
  - [x] 1.11 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-1.md`
  - [x] 1.12 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 2.0 Submission adapters
  - [x] 2.1 Create `backend/app/adapters/base.py` — define `SubmissionResult` dataclass with fields: `success` (bool), `ticket_id` (str | None), `ticket_url` (str | None), `error` (str | None, default None). Define `SubmissionAdapter` ABC with two abstract methods: `async submit(payload: dict, platform_config: dict) -> SubmissionResult` and `async validate_connection(platform_config: dict) -> bool`. Docstrings on the dataclass, the ABC, and each method explaining purpose, args, returns
  - [x] 2.2 Create `backend/app/adapters/registry.py` — define `ADAPTER_REGISTRY: dict[str, type[SubmissionAdapter]]` mapping platform type strings to adapter classes. Register JiraAdapter and TestAdapter for MVP1. Implement `get_adapter(platform_type: str) -> SubmissionAdapter` that looks up the type, instantiates the adapter, and returns it. Raise `ValueError` with a helpful message listing supported platforms if the type is unknown. Docstrings
  - [x] 2.3 Create `backend/app/adapters/jira_adapter.py` — implement `JiraAdapter(SubmissionAdapter)`. Private method `_get_client(platform_config: dict) -> Jira` that creates an `atlassian.Jira` client using env vars `JIRA_USER_EMAIL` and `JIRA_API_TOKEN` and the `base_url` from platform_config. `submit()`: creates a Jira issue using `jira.issue_create(fields={...})` with project key, issue type, and all payload fields. Returns `SubmissionResult` with success, ticket key, and browse URL. `validate_connection()`: calls `jira.myself()` in a try/except, returns True/False. Docstrings on the class and each method. Comments explaining credential source
  - [x] 2.4 Create `backend/app/adapters/test_adapter.py` — implement `TestAdapter(SubmissionAdapter)` for demos and development without external platform access. `submit()`: generates a fake ticket ID (e.g., "TEST-{timestamp}"), builds a formatted summary of all questions and responses from the payload, logs the summary, returns `SubmissionResult` with success=True and the fake ticket ID. `validate_connection()`: always returns True. Registered in the adapter registry. Docstrings explaining the demo/development purpose
  - [x] 2.5 Create `backend/app/adapters/servicenow_adapter.py` — implement `ServiceNowAdapter(SubmissionAdapter)` stub. `submit()` uses httpx to POST to the ServiceNow table API. `validate_connection()` tests with a GET request. Both are fully implemented but the adapter is NOT registered in the registry for MVP1. Add a comment: "Not registered in ADAPTER_REGISTRY for MVP1. Register when ServiceNow integration is needed." Docstrings
  - [x] 2.6 Create `backend/app/adapters/webhook_adapter.py` — implement `WebhookAdapter(SubmissionAdapter)` stub. `submit()` uses httpx to POST the payload to the configured URL with custom headers. `validate_connection()` returns True (no validation for generic webhooks). NOT registered in registry. Comment explaining MVP1 status. Docstrings
  - [x] 2.7 Write tests in `backend/tests/test_adapters.py`: test `get_adapter("jira")` returns JiraAdapter, test `get_adapter("test")` returns TestAdapter, test `get_adapter("unknown")` raises ValueError with helpful message, test JiraAdapter.submit (mock the Jira client, verify issue_create is called with correct fields, verify SubmissionResult), test JiraAdapter.validate_connection (mock myself() success and failure), test TestAdapter.submit returns success with fake ticket ID, test TestAdapter.validate_connection returns True
  - [x] 2.8 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-2.md`
  - [x] 2.9 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-2.md`
  - [x] 2.10 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 3.0 Agent tools
  - [x] 3.1 Create `backend/app/agents/tools/state_tools.py` — implement `store_answer(state: dict, question_id: str, response: str, validated: bool) -> dict` that saves the answer to `state["answers"][question_id]` with response, validated flag, skipped=False, and current attempts count. Implement `advance_question(state: dict) -> dict` that increments `current_question_index`, resets `current_question_validated` to False, resets `current_question_attempts` to 0, clears `current_guidance`. Implement `increment_attempts(state: dict) -> dict` that increments `current_question_attempts`. Implement `set_guidance(state: dict, guidance: str) -> dict` that sets `current_guidance`. Docstrings on each function. Comments explaining state mutation pattern
  - [x] 3.2 Create `backend/app/agents/tools/skip_tool.py` — implement `skip_question(state: dict) -> dict`. Read the current question from config using `current_question_index`. If `question["required"]` is True, return `{"error": "Cannot skip a required question."}`. Otherwise, save the answer with `response=question.get("skip_default")`, `validated=True`, `skipped=True`, `attempts=0`. Advance the question index. Return `{"status": "skipped", "next_index": state["current_question_index"]}`. Docstring. Comment explaining skip_default behavior (None means omit from submission)
  - [x] 3.3 Create `backend/app/agents/tools/aggregation_tool.py` — implement `aggregate_fields(state: dict) -> dict`. Iterate over all answers in `state["answers"]`. For each answer, look up the question config to get `platform_field`. If skipped and response is None, skip (omit from payload). If the platform_field already exists in payload, check `field_aggregation` config for separator and append. After collecting all fields, apply templates from `field_aggregation` — replace `{question_id}` placeholders with actual responses. Return the aggregated payload dict. Docstring. Implement helper `get_question_by_id(config: dict, question_id: str) -> dict` to look up question config by ID. Docstring
  - [x] 3.4 Create `backend/app/agents/tools/submit_tool.py` — implement `async submit_intake(state: dict) -> dict`. Read `platform.type` and `platform.config` from `state["config"]`. Call `aggregate_fields(state)` to build the payload. Call `get_adapter(platform_type)` to get the adapter. Call `await adapter.submit(payload, platform_config)`. If success, update `state["ticket_id"]` and `state["ticket_url"]`, return `{"status": "submitted", "ticket_id": ..., "ticket_url": ...}`. If failure, return `{"status": "error", "error": result.error}`. Docstring. Comment explaining the adapter dispatch pattern
  - [x] 3.5 Write tests in `backend/tests/test_agent_tools.py` for state_tools: test store_answer creates correct entry, test advance_question increments index and resets fields, test increment_attempts increments counter, test set_guidance updates state
  - [x] 3.6 Write tests for skip_tool: test skip on optional question with skip_default value, test skip on optional question with null skip_default, test skip on required question returns error
  - [x] 3.7 Write tests for aggregation_tool: test single field mapping, test two questions mapping to same field with aggregation template, test skipped question with null skip_default is omitted, test template placeholder replacement
  - [x] 3.8 Write tests for submit_tool: mock get_adapter and adapter.submit, test successful submission updates state, test failed submission returns error
  - [x] 3.9 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-3.md`
  - [x] 3.10 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-3.md`
  - [x] 3.11 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 4.0 Question flow agents
  - [x] 4.1 Create `backend/app/agents/ask_agent.py` — build an `AskAgent` using `google.adk.agents.LlmAgent`. System prompt instructs the agent to: present the current question from the config, adapt its presentation based on question type (for text: ask the question conversationally; for dropdown/multi-select: present the question and mention that options will appear), include retry guidance from `current_guidance` in state if this is a retry attempt (attempts > 0), note that the user can say "skip" for optional questions. The agent reads question details from session state. Implement `build_ask_agent() -> LlmAgent` factory function. Docstring on the function explaining the agent's role, system prompt strategy, and state dependencies
  - [x] 4.2 Create `backend/app/agents/validation_agent.py` — build a `ValidationAgent` using `LlmAgent`. System prompt instructs the agent to: evaluate the user's response against the criteria from the config (min_length, must_include_keywords, format, requires_justification, guideline), return a structured response indicating pass/fail, and if fail, generate specific, helpful guidance explaining what's missing and how to improve. The agent reads criteria from session state. Implement `build_validation_agent() -> LlmAgent`. Docstring explaining the agent's evaluation approach and how criteria are applied
  - [x] 4.3 Create `backend/app/agents/assist_agent.py` — build an `AssistAgent` using `LlmAgent`. System prompt instructs the agent to: detect when the user says "I don't know", "not sure", "help me", or similar phrases, synthesize prior answers from the session state and the current question's guideline to suggest or draft an answer, present the suggestion conversationally and ask if the user wants to use it or modify it. Implement `build_assist_agent() -> LlmAgent`. Docstring explaining the assistance strategy and context sources
  - [x] 4.4 Create `backend/app/agents/router_agent.py` — build a `RouterAgent` using `LlmAgent` with `transfer_to_agent` capability. System prompt instructs the agent to classify the user's message into one of three categories: (1) substantive answer → transfer to Validation Agent, (2) help request ("I don't know", "not sure", "help") → transfer to Assist Agent, (3) skip request ("skip", "pass") → invoke skip_question_tool. The router must distinguish between a user saying "I don't know the priority" (help request) vs "The priority is low" (substantive answer). Implement `build_router_agent(validation_agent, assist_agent, skip_tool) -> LlmAgent`. Docstring explaining the classification logic and transfer targets
  - [x] 4.5 Write tests in `backend/tests/test_agents.py`: test Ask Agent prompt construction includes the current question text, test Ask Agent includes retry guidance when attempts > 0, test Validation Agent evaluates against min_length criteria, test Assist Agent generates suggestion from context, test Router Agent classification (mock LLM responses to verify correct transfer targets for substantive/help/skip inputs)
  - [x] 4.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-4.md`
  - [x] 4.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-4.md`
  - [x] 4.8 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 5.0 Orchestration agents
  - [x] 5.1 Build the Question Cycle — an inner `LoopAgent` that wraps a `SequentialAgent` containing: Ask Agent → (wait for user input) → Router Agent → State Updater. The loop continues until one of: `current_question_validated == True`, `current_question_attempts >= 3`, or `skipped == True` for the current question. Exit condition checks session state. Implement in `backend/app/agents/orchestrator.py` as `build_question_cycle(ask_agent, router_agent, state_tools) -> LoopAgent`. Docstring explaining the loop's purpose, exit conditions, and how retry attempts work
  - [x] 5.2 Build the Intake Loop — an outer `LoopAgent` that wraps the Question Cycle. Iterates over all questions in the config. Before each iteration, sets up the current question context in state. Exit condition: `current_question_index >= total_questions`. Implement as `build_intake_loop(question_cycle) -> LoopAgent`. Docstring explaining iteration over questions and state tracking
  - [x] 5.3 Build the Root Orchestrator — an `LlmAgent` that serves as the entry point. System prompt instructs it to: check if this is a new session (no answers yet) and if so, greet the user and explain the intake process before starting questions. Delegates to the Intake Loop for the question flow. After the Intake Loop completes (all questions answered), delegates to the Submission Agent. Implement as `build_root_orchestrator(intake_loop, submission_agent) -> LlmAgent`. Docstring explaining the orchestrator's role and delegation strategy
  - [x] 5.4 Create the main `build_orchestrator() -> LlmAgent` function in `orchestrator.py` that assembles the full agent hierarchy by calling all the builder functions in order: build individual agents → build question cycle → build intake loop → build submission agent → build root orchestrator. This is the single entry point used by the FastAPI chat endpoint to get the agent. Docstring explaining the full hierarchy and how to use the returned agent
  - [x] 5.5 Write tests in `backend/tests/test_orchestrator.py`: test Question Cycle exits when validated=True, test Question Cycle exits when attempts >= 3, test Intake Loop advances through all questions, test Root Orchestrator greets on new session, test full hierarchy assembly succeeds without errors
  - [x] 5.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-5.md`
  - [x] 5.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-5.md`
  - [x] 5.8 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 6.0 Submission agent pipeline
  - [x] 6.1 Build the aggregation step — a `FunctionTool` wrapping `aggregate_fields` from the aggregation tool. This maps all validated answers to platform fields, applies templates and separators from field_aggregation config, and stores the aggregated payload in session state. Wire into the submission sequence. Docstring
  - [x] 6.2 Build the Review Agent — an `LlmAgent` that presents a formatted summary of all answers to the user for confirmation before submission. System prompt instructs it to: read all answers from session state, format them as a readable summary grouped by question, ask the user to confirm ("Does this look correct? Say 'yes' to submit or tell me what needs to change."). If the user says something other than confirmation, route back to allow edits. Implement as `build_review_agent() -> LlmAgent`. Docstring explaining the review flow
  - [x] 6.3 Build the platform submit step — a `FunctionTool` wrapping `submit_intake` from the submit tool. This calls the adapter registry, dispatches to the correct adapter, and returns the submission result. Wire into the submission sequence after the review agent. Docstring
  - [x] 6.4 Assemble the full Submission Agent — a `SequentialAgent` with three steps: aggregation tool → Review Agent → platform submit tool. Implement as `build_submission_agent(aggregation_tool, review_agent, submit_tool) -> SequentialAgent` in `backend/app/agents/submission_agent.py`. Docstring explaining the pipeline
  - [x] 6.5 Wire the Submission Agent into the Root Orchestrator (update `build_orchestrator()` in orchestrator.py) — the orchestrator delegates to the Submission Agent after the Intake Loop completes
  - [x] 6.6 Write tests in `backend/tests/test_submission_pipeline.py`: test aggregation produces correct payload from answers, test review agent presents summary, test submit tool calls adapter and returns result, test full pipeline: answers → aggregation → review → submit
  - [x] 6.7 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-6.md`
  - [x] 6.8 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-6.md`
  - [x] 6.9 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 7.0 ADK logging callbacks & adapter logging
  - [x] 7.1 Create `backend/app/agents/logging_callbacks.py` — implement `AgentLoggingCallbacks` class. Constructor accepts an `AuditLogger` instance. Implement callback methods: `on_llm_start(context, messages, **kwargs)` — records start time, calls `audit.llm_request(agent_name, model, prompt_messages)`. `on_llm_end(context, response, **kwargs)` — calculates latency, extracts response text and token usage, calls `audit.llm_response(...)`. `on_tool_start(context, tool_name, args)` — calls `audit.tool_call(agent_name, tool_name, input_params)`. `on_tool_end(context, tool_name, result, latency_ms)` — calls `audit.tool_result(agent_name, tool_name, result, latency_ms)`. `on_agent_transfer(context, source, target, reason)` — calls `audit.agent_transfer(source, target, reason)`. Docstrings on the class and each method
  - [x] 7.2 Wire the callbacks into the ADK Runner creation — update `build_orchestrator()` or the Runner instantiation in the FastAPI chat endpoint to accept and use the callbacks. The callbacks should be created per-request with the request's AuditLogger so trace_id propagates correctly. Add a comment explaining the per-request callback pattern
  - [x] 7.3 Integrate `AuditLogger` into `JiraAdapter` — modify the `submit()` and `validate_connection()` methods to accept an optional `audit: AuditLogger` parameter. Before the Jira API call, log `platform_request`. After the call, log `platform_response` with status code and latency (using `audit.timed()`). On success, log `platform_submission`. On error, log `platform_error`. Use `if audit:` guards so the adapter works with or without logging. Docstring updates
  - [x] 7.4 Add validation decision logging — in the Validation Agent or the state updater tool, after a validation decision is made, call `audit.validation_decision(question_id, user_response, result, attempt, criteria_evaluated, guidance)`. This requires passing the AuditLogger through the agent's tool context. Add a comment explaining how the audit logger is propagated through the agent stack
  - [x] 7.5 Write tests in `backend/tests/test_logging_callbacks.py`: mock AuditLogger, test on_llm_start logs llm_request, test on_llm_end logs llm_response with latency, test on_tool_start logs tool_call, test on_agent_transfer logs transfer. Test JiraAdapter with audit logger (mock Jira client, verify platform_request and platform_response logged)
  - [x] 7.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-7.md`
  - [x] 7.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-7.md`
  - [x] 7.8 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 8.0 YAML configuration files
  - [x] 8.1 Create `backend/app/configs/product_feature_intake.yaml` — the one enabled config for the demo. Include: `product: "Product Feature Intake"`, `description: "Submit a product feature request with business case and technical requirements"`, `icon: "sparkles"`, `enabled: true`. Define 4 steps (Business Case, Technical Details, Classification, Additional Info) with question_ids. Define 8 questions: (q1) business problem — text, required, platform_field: description, criteria: min_length 50 + must_include_keywords + guideline; (q2) technical requirements — text, required, platform_field: description (aggregated with q1); (q3) expected timeline — text, required; (q4) target platform — dropdown, required (Web/iOS/Android/API/Desktop); (q5) priority — dropdown, required (Critical/High/Medium/Low) with requires_justification; (q6) request type — multi-select, required (New Feature/Bug Fix/Enhancement/Data Request/Integration) with max_selections 3; (q7) accessibility requirements — text, optional, skip_default: "None specified"; (q8) related documentation links — text, optional, skip_default: null. Include field_aggregation for description field with separator and template. Platform: `test` (not jira) so the demo works without Jira credentials — the TestAdapter will display a summary of all responses. Include a YAML comment explaining how to switch to `type: "jira"` with project_key, issue_type, base_url when Jira access is available. Include detailed YAML comments following the config template from the MVP1 requirements doc
  - [x] 8.2 Create 11 disabled placeholder YAML configs. Each has: `product` (display name), `description` (1-2 sentences), `icon` (from the icon map), `enabled: false`, `platform: {type: "jira", config: {project_key: "PLACEHOLDER", issue_type: "Task", base_url: "https://placeholder.atlassian.net"}}`, `questions: []` (empty — disabled configs don't need questions). Create these files:
    - `genai_idea.yaml` — "Submit a Gen AI Idea", icon: brain
    - `analytics_support.yaml` — "Request Analytics Support", icon: chart-bar
    - `automation_intake.yaml` — "Automation Intake", icon: cog
    - `request_support.yaml` — "Request Support", icon: headphones
    - `security_review.yaml` — "Security Review Request", icon: shield
    - `data_engineering.yaml` — "Data Engineering Request", icon: database
    - `cloud_infrastructure.yaml` — "Cloud Infrastructure Request", icon: cloud
    - `api_integration.yaml` — "API Integration Request", icon: code
    - `ux_research.yaml` — "UX Research Request", icon: users
    - `compliance_review.yaml` — "Compliance Review", icon: file-check
    - `performance_optimization.yaml` — "Performance Optimization", icon: zap
  - [x] 8.3 Run `load_all_configs("app/configs")` and verify all 12 configs load successfully — 1 enabled with 8 questions, 11 disabled with 0 questions. Fix any validation errors
  - [x] 8.4 Write tests in `backend/tests/test_config_files.py`: test that all 12 config files exist and parse, test that exactly 1 config has enabled=True, test that the enabled config has 8 questions with correct types, test that disabled configs have empty question lists, test that the enabled config's field_aggregation is valid
  - [x] 8.5 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-adk-agents-task-8.md`
  - [x] 8.6 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-adk-agents-task-8.md`
  - [x] 8.7 **Code cleanup** → remove temp files, verify clean directory structure
