# Intake Configuration Guide

This guide explains how to create, configure, and enable YAML-based intake configurations for the conversational intake system. Each YAML file defines a complete intake flow: what questions to ask, how to validate answers, and where to submit the results.

## Quick Start

1. **Copy the template:**
   ```bash
   cd backend/app/configs/
   cp _template.yaml my_new_intake.yaml
   ```

2. **Edit the basic info** — set the product name, description, and icon:
   ```yaml
   product: "My New Intake"
   description: "A brief description shown in the catalog"
   icon: "file-text"
   enabled: false      # Keep disabled while building
   ```

3. **Choose a platform** — where completed intakes are submitted:
   ```yaml
   # For demos (no credentials needed):
   platform:
     type: "test"
     config: {}

   # For Jira (requires JIRA_USER_EMAIL and JIRA_API_TOKEN env vars):
   platform:
     type: "jira"
     config:
       project_key: "PROJ"
       issue_type: "Task"
       base_url: "https://your-org.atlassian.net"
   ```

4. **Define your questions** — at least one question is needed:
   ```yaml
   questions:
     - id: "q1"
       text: "Describe what you need."
       type: "text"
       required: true
       platform_field: "description"
       criteria:
         guideline: "Provide a clear description of the request."
   ```

5. **Enable the intake** — set `enabled: true` when your questions are ready.

6. **Restart the backend** — the config service loads YAML files at startup.

7. **Check the logs** — any validation errors will appear in the startup logs.

---

## File Naming Conventions

- Use **snake_case** with a `.yaml` extension: `my_intake_name.yaml`
- Files starting with `_` (underscore) are **ignored** by the loader. The `_template.yaml` file uses this convention so it doesn't appear in the catalog.
- Files with `.yml` extension are also supported.
- The filename (without extension) becomes the config ID used in API calls.

---

## How to Add and Enable a New Intake

### Step 1: Create the YAML file

Create a new `.yaml` file in `backend/app/configs/`. Start by copying `_template.yaml` or one of the existing configs.

### Step 2: Define basic info

```yaml
product: "Your Product Name"          # Displayed in the catalog
description: "Brief description"      # Shown on the catalog card
icon: "sparkles"                      # Lucide icon name
enabled: false                        # Keep disabled while building
```

### Step 3: Configure the platform

Choose where completed intakes are submitted. See the [Platform Reference](#platformconfig) below for all options.

### Step 4: Add questions

Define your questions in order. Each question needs an `id`, `text`, `type`, `required` flag, `platform_field`, and `criteria`. See the [Question Reference](#question) below.

### Step 5: (Optional) Group into steps

If you have 4+ questions, group them into steps for the UI progress indicator:

```yaml
steps:
  - id: "basics"
    name: "Basic Info"
    description: "Let's start with the fundamentals."
    question_ids: ["q1", "q2"]
  - id: "details"
    name: "Details"
    question_ids: ["q3", "q4"]
```

### Step 6: Enable and restart

Set `enabled: true` and restart the backend. Your intake will appear in the catalog.

---

## How to Create a Test/Demo Intake

The **test adapter** simulates ticket creation without requiring external credentials. It generates a fake ticket ID and logs the full submission payload. This is ideal for demos, development, and testing.

### Minimal demo config

```yaml
product: "Demo Intake"
description: "A demo intake for testing"
icon: "sparkles"
enabled: true

platform:
  type: "test"
  config: {}         # No configuration needed for the test adapter

questions:
  - id: "q1"
    text: "What would you like to request?"
    type: "text"
    required: true
    platform_field: "description"
    criteria:
      guideline: "Describe your request clearly."
```

### What the test adapter does

When a user completes the intake:
1. The test adapter generates a ticket ID like `TEST-12345`
2. The full submission payload is logged to the `platform_audit` log stream
3. The user sees a success message with the fake ticket ID
4. No external API calls are made

### Customizing the test adapter

You can set a custom ticket prefix via `project_key` in the config:

```yaml
platform:
  type: "test"
  config:
    project_key: "DEMO"    # Tickets will be DEMO-12345 instead of TEST-12345
```

### Switching from test to Jira

When you're ready to submit to a real Jira instance:

1. Set the environment variables:
   ```bash
   export JIRA_USER_EMAIL="your-email@company.com"
   export JIRA_API_TOKEN="your-api-token"
   ```

2. Update the platform section in your YAML:
   ```yaml
   platform:
     type: "jira"
     config:
       project_key: "FEAT"
       issue_type: "Task"
       base_url: "https://your-org.atlassian.net"
   ```

3. Restart the backend.

---

## Field Reference

### IntakeConfig (top-level)

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `product` | string | Yes | — | Display name in the catalog |
| `description` | string | No | null | Brief description on the catalog card |
| `icon` | string | No | null | Lucide icon name for the catalog card |
| `enabled` | boolean | No | true | Whether the intake accepts submissions |
| `steps` | list | No | null | Groups questions into named UI phases |
| `platform` | object | Yes | — | Target platform for submission |
| `questions` | list | Yes | — | Ordered list of intake questions |
| `field_aggregation` | object | No | null | Rules for combining multi-question fields |

### Question

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `id` | string | Yes | — | Unique identifier (e.g., "q1") |
| `text` | string | Yes | — | The question presented to the user |
| `type` | string | Yes | — | `"text"`, `"dropdown"`, or `"multi-select"` |
| `required` | boolean | Yes | — | Whether the user must answer |
| `platform_field` | string | Yes | — | Target field on the ticketing platform |
| `criteria` | object | Yes | — | Validation criteria for the answer |
| `options` | list | Conditional | null | Required for dropdown and multi-select |
| `skip_default` | string | No | null | Value when an optional question is skipped |

**Validation rules:**
- `dropdown` and `multi-select` types **must** have a non-empty `options` list
- `required: true` questions **must not** have a `skip_default` value
- When `skip_default` is omitted (null), skipping the question omits the field from submission

### Criteria

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `guideline` | string | Yes | — | What a good answer looks like (used by the validation agent) |
| `min_length` | integer | No | null | Minimum character count for text answers |
| `format` | string | No | null | Expected format hint (e.g., "date_range", "url_list") |
| `must_include_keywords` | list | No | null | Keywords the answer should mention |
| `allowed_values` | list | No | null | Restrict to specific values |
| `requires_justification` | boolean | No | false | Agent asks for justification on certain selections |
| `max_selections` | integer | No | null | Max selections for multi-select questions |

### Option (for dropdown and multi-select)

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `label` | string | Yes | Display text shown to the user |
| `value` | string | Yes | Value stored in the answer and submitted to the platform |

### PlatformConfig

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | string | Yes | `"jira"`, `"servicenow"`, `"webhook"`, or `"test"` |
| `config` | object | Yes | Platform-specific connection details |

**Required config fields by platform type:**

| Platform | Required Fields | Notes |
|----------|----------------|-------|
| `test` | (none) | Use `config: {}` — no credentials needed |
| `jira` | `project_key`, `issue_type`, `base_url` | Requires `JIRA_USER_EMAIL` and `JIRA_API_TOKEN` env vars |
| `servicenow` | `instance`, `table` | Not yet registered in MVP1 |
| `webhook` | `url` | Not yet registered in MVP1 |

### StepConfig

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique step identifier |
| `name` | string | Yes | Display name in the UI step indicator |
| `description` | string | No | Context banner shown when the step begins |
| `question_ids` | list | Yes | Question IDs that belong to this step |

### FieldAggregation

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `separator` | string | Yes | Inserted between answers when concatenating |
| `template` | string | Yes | Format template with `{question_id}` placeholders |

**Example:** Two questions (q1 and q2) both map to `platform_field: "description"`:

```yaml
field_aggregation:
  description:
    separator: "\n\n---\n\n"
    template: "## Business Problem\n{q1}\n\n## Technical Requirements\n{q2}"
```

The `{q1}` and `{q2}` placeholders are replaced with the user's actual answers at submission time.

---

## Available Icons

These Lucide icon names are supported in the frontend catalog:

`sparkles`, `brain`, `chart-bar`, `cog`, `headphones`, `shield`, `database`, `cloud`, `code`, `users`, `file-check`, `zap`, `file-text`, `settings`, `inbox`, `mail`, `clipboard`, `bell`, `flag`, `tag`

---

## Examples

### Complete text question with all criteria options

```yaml
- id: "q1"
  text: "Describe the business impact of your request."
  type: "text"
  required: true
  platform_field: "description"
  criteria:
    guideline: "Include who is affected and the measurable impact."
    min_length: 50
    must_include_keywords:
      - "impact"
      - "users"
```

### Dropdown question

```yaml
- id: "q2"
  text: "Select the target environment."
  type: "dropdown"
  required: true
  platform_field: "environment"
  criteria:
    guideline: "Choose the primary deployment environment."
  options:
    - label: "Production"
      value: "prod"
    - label: "Staging"
      value: "staging"
    - label: "Development"
      value: "dev"
```

### Multi-select with max selections

```yaml
- id: "q3"
  text: "Which teams are involved? Select up to 3."
  type: "multi-select"
  required: true
  platform_field: "teams"
  criteria:
    guideline: "Select the teams that need to be involved."
    max_selections: 3
  options:
    - label: "Engineering"
      value: "engineering"
    - label: "Design"
      value: "design"
    - label: "Product"
      value: "product"
    - label: "QA"
      value: "qa"
```

### Optional question with default value

```yaml
- id: "q4"
  text: "Any accessibility requirements?"
  type: "text"
  required: false
  platform_field: "accessibility"
  skip_default: "None specified"       # Used when user skips
  criteria:
    guideline: "Describe accessibility needs, or skip if none."
```

### Optional question — field omitted when skipped

```yaml
- id: "q5"
  text: "Documentation links?"
  type: "text"
  required: false
  platform_field: "docs"
  # No skip_default — field is omitted from submission when skipped
  criteria:
    guideline: "Provide URLs if available."
```
