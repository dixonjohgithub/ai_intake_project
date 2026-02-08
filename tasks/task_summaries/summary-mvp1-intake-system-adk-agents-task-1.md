# Task Summary: YAML Config Schema & Pydantic Validation

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 1.0 — YAML config schema & Pydantic validation
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`

## What Was Built

Created the Pydantic v2 model hierarchy that validates intake YAML configuration files at load time. This includes 7 models (Option, Criteria, StepConfig, Question, PlatformConfig, FieldAggregation, IntakeConfig) with cross-field validators, plus a config loader module with two functions for loading single files and entire directories. All 35 tests pass.

## Key Decisions

- **Decision:** Used Pydantic v2 `model_validator(mode="after")` for cross-field validation instead of Pydantic v1's `@validator`.
  - **Why:** The project uses Pydantic >=2.10.0. `model_validator(mode="after")` gives clean access to all fields on `self` without relying on field definition order, making the validators straightforward and readable.
  - **Alternatives considered:** `field_validator` with `info.data` was considered but is order-dependent and less clear for cross-field checks.

- **Decision:** Config loader re-raises `ValidationError` as `ValueError`.
  - **Why:** Callers (config service, agents) shouldn't need to import Pydantic just to catch config errors. A standard `ValueError` is simpler and the error message includes the full Pydantic validation details.
  - **Alternatives considered:** Letting `ValidationError` propagate directly, but this leaks implementation details.

- **Decision:** `PlatformConfig.config` is typed as `dict` rather than a typed model per platform.
  - **Why:** Matches the MVP1 requirements spec where platform config is an open dict with platform-specific keys validated at the top level. Keeps the schema simple and extensible for new platforms.
  - **Alternatives considered:** Discriminated union of typed platform configs (JiraPlatformConfig, ServiceNowPlatformConfig, etc.) — cleaner but over-engineered for MVP1 where only Jira is active.

## Key Insights

- Pydantic v2 supports multiple `@model_validator(mode="after")` methods on the same class — they run in definition order. This allowed keeping `dropdown_needs_options` and `required_no_skip` as separate, focused validators per the task spec.
- The existing `FileConfigService` in `app/services/config_service.py` works with raw dicts from `yaml.safe_load()`. The Pydantic models created here will be integrated during the integration track — the config service can be updated to return `IntakeConfig` instances instead of raw dicts.
- Empty `questions: []` is valid for disabled configs (they only need product metadata for the catalog).

## Key Outcomes

- 7 Pydantic models validating the full YAML config schema with clear error messages
- 3 cross-field validators catching common misconfiguration patterns at load time
- Config loader with graceful error handling (one bad config doesn't break the rest)
- 35 passing tests covering all models, validators, and loader functions

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `backend/app/models/intake_config.py` | Created | Pydantic v2 models for the full YAML config schema (Option, Criteria, StepConfig, Question, PlatformConfig, FieldAggregation, IntakeConfig) |
| `backend/app/agents/tools/config_loader.py` | Created | `load_config()` and `load_all_configs()` functions for loading and validating YAML files |
| `backend/tests/test_intake_config.py` | Created | 35 tests covering all models, validators, and loader functions |

## Dependencies and Impact

- No new dependencies added — uses Pydantic (already in requirements.txt) and PyYAML (already in requirements.txt).
- The existing `FileConfigService` in `app/services/config_service.py` currently uses raw dicts. During integration, it can be updated to use these Pydantic models for validation.
- Agent tools (Task 3.0) will use `IntakeConfig` to read question configs from session state.
- YAML config files (Task 8.0) must conform to the `IntakeConfig` schema defined here.

## Open Issues or TODOs

- The `FileConfigService` still works with raw dicts — integration with Pydantic models is deferred to the integration track or can be done during FastAPI tasks.
- No step-to-question cross-validation yet (e.g., verifying that all question_ids in steps actually exist in the questions list). Could be added as an `IntakeConfig` model_validator if needed.
