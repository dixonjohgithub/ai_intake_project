# Task Summary: YAML Configuration Files

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** ADK Agents (Agent Orchestration + Adapters)
- **Task:** 8.0 — YAML configuration files
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-adk-agents.md`

## What Was Built

Created 12 YAML intake configurations (1 enabled with 8 questions, 11 disabled placeholders), a YAML template file for creating new intakes, and a comprehensive markdown guide covering intake creation, enabling, and demo usage via the test adapter. Added underscore-prefix filtering to both config loaders so template files are excluded from the catalog. Wrote 84 tests validating all config files. All 372 tests pass.

## Key Decisions

- **Decision:** Used the `test` adapter for the enabled config instead of `jira`.
  - **Why:** The demo must work without external credentials. The TestAdapter generates a fake ticket ID and logs the full payload, which is sufficient for demonstrating the intake flow. YAML comments explain how to switch to Jira when credentials are available.

- **Decision:** Added underscore-prefix filtering (`_template.yaml`) to both `config_loader.py` and `config_service.py`.
  - **Why:** The template file is a reference document with placeholder values, not a real intake config. Rather than making it a valid `IntakeConfig` with `enabled: false` (which would pollute the catalog with a "Your Product Name" entry), files starting with `_` are skipped entirely. This is a clean convention for internal/template files.
  - **Alternatives considered:** (1) Making the template a valid disabled config — rejected because it would appear in the catalog with placeholder text. (2) Using a different directory for templates — rejected because having the template next to the configs makes it easy to find and copy.

- **Decision:** Used YAML `>-` folded scalar style for multi-line question text and criteria guidelines.
  - **Why:** YAML `>-` folds newlines into spaces and strips the trailing newline, producing clean single-line strings from readable multi-line YAML. This keeps the YAML file readable while producing the strings the agents expect.

- **Decision:** Omitted `skip_default` entirely for q8 rather than setting `skip_default: null`.
  - **Why:** Both approaches result in `None` in Python. But omitting the field is more intentional — it signals "this field should be dropped from submission when skipped" without introducing the YAML `null` keyword. A YAML comment explains the behavior.

- **Decision:** Used `pytest.mark.parametrize` for disabled config tests.
  - **Why:** There are 11 disabled configs that all share the same structure. Parametrize generates 44 individual test cases (4 checks x 11 configs) with clear names, making it easy to see which specific config has a problem if a test fails.

- **Decision:** Created `INTAKE_GUIDE.md` in the configs directory rather than in `tasks/` or project root.
  - **Why:** The guide is operational documentation for intake authors (people creating YAML configs), not task documentation for developers. Placing it next to the configs and template makes it discoverable by the people who need it.

## Key Insights

- YAML `>-` (folded block scalar, strip final newline) is ideal for long question text and guidelines. It lets you write readable multi-line YAML that produces clean single-line strings.
- The `IntakeConfig` model accepts `questions: []` (empty list), which is necessary for disabled placeholder configs that have no questions defined yet.
- The `PlatformConfig` validator only checks for required keys per platform type — it doesn't validate that the values are meaningful. So `project_key: "PLACEHOLDER"` passes validation for Jira configs, which is appropriate for disabled placeholders.
- The `field_aggregation` template uses `{question_id}` placeholders (e.g., `{q1}`, `{q2}`) that the `aggregation_tool.py` replaces with actual answers at submission time. The YAML double-quoted string `"\n"` is interpreted as a real newline, while single-quoted `'\n'` would be a literal backslash-n.

## Key Outcomes

- 1 enabled config (`product_feature_intake.yaml`) with 8 questions, 4 steps, field aggregation, and test adapter
- 11 disabled placeholder configs with Jira platform and empty questions
- `_template.yaml` reference file showing all available fields with examples
- `INTAKE_GUIDE.md` comprehensive guide: quick start, field reference, test adapter usage, Jira switching
- Underscore-prefix filtering in `config_loader.py` and `config_service.py`
- 84 new tests (13 existence + 14 parsing + 13 enabled structure + 44 disabled validation)
- Full suite: 372 tests pass with no regressions

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `backend/app/configs/product_feature_intake.yaml` | Created | Enabled demo config with 8 questions, 4 steps, field aggregation |
| `backend/app/configs/genai_idea.yaml` | Created | Disabled placeholder — Gen AI Idea |
| `backend/app/configs/analytics_support.yaml` | Created | Disabled placeholder — Analytics Support |
| `backend/app/configs/automation_intake.yaml` | Created | Disabled placeholder — Automation Intake |
| `backend/app/configs/request_support.yaml` | Created | Disabled placeholder — Request Support |
| `backend/app/configs/security_review.yaml` | Created | Disabled placeholder — Security Review |
| `backend/app/configs/data_engineering.yaml` | Created | Disabled placeholder — Data Engineering |
| `backend/app/configs/cloud_infrastructure.yaml` | Created | Disabled placeholder — Cloud Infrastructure |
| `backend/app/configs/api_integration.yaml` | Created | Disabled placeholder — API Integration |
| `backend/app/configs/ux_research.yaml` | Created | Disabled placeholder — UX Research |
| `backend/app/configs/compliance_review.yaml` | Created | Disabled placeholder — Compliance Review |
| `backend/app/configs/performance_optimization.yaml` | Created | Disabled placeholder — Performance Optimization |
| `backend/app/configs/_template.yaml` | Created | YAML template for creating new intakes |
| `backend/app/configs/INTAKE_GUIDE.md` | Created | Comprehensive intake creation guide |
| `backend/app/agents/tools/config_loader.py` | Modified | Added underscore-prefix filtering in load_all_configs() |
| `backend/app/services/config_service.py` | Modified | Added underscore-prefix filtering in list_configs() |
| `backend/tests/test_config_files.py` | Created | 84 tests validating all config files |

## Dependencies and Impact

- No new dependencies — YAML files are loaded by existing PyYAML + Pydantic infrastructure.
- The config loader changes (underscore filtering) are backward-compatible — existing tests use temp directories without underscore-prefixed files.
- The `INTAKE_GUIDE.md` is a markdown file in the configs directory — it's ignored by both loaders (not `.yaml`/`.yml`).
- The enabled config uses `platform: test` which requires no environment variables or external services.

## Open Issues or TODOs

- The 11 disabled placeholder configs use `project_key: "PLACEHOLDER"` — when enabling them, the Jira config must be updated with real project details.
- The `INTAKE_GUIDE.md` references ServiceNow and Webhook adapters as "not yet registered in MVP1" — these should be updated when those adapters are enabled in the registry.
- The icon names in the configs are Lucide icon identifiers — the frontend needs an icon mapping component to render them (part of the Frontend track).
