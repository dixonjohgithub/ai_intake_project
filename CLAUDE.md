# Agentic Intake System — AI Coding Instructions

## Project Goal

This is an agentic conversational intake system that replaces static product intake forms with a dynamic chat interface. Users complete intake questions through a guided conversation, responses are validated, and completed intakes are submitted to ticketing platforms (Jira, ServiceNow, etc.). The system is built in two MVPs: MVP1 (conversational intake and submission) and MVP2 (duplicate detection before submission).

Maintain a `README.md` at the project root that clearly describes the project goal, setup instructions, architecture overview, and current MVP status. Keep it up to date as features are added or changed. The README is the first thing a new developer reads — treat it as a living document.

---

## Architecture Overview

This is a two-application system with a strict boundary between frontend and backend.

- **Frontend**: React SPA that displays a chat UI and intake catalog. It is a pure API consumer — no business logic, no agent awareness, no platform knowledge.
- **Backend**: FastAPI + Google ADK (Agent Development Kit) application that orchestrates agents, validates responses, manages sessions, and submits to ticketing platforms.
- **Communication**: HTTP REST + Server-Sent Events (SSE). The API contract is the only interface between the two apps.

The frontend knows nothing about agents, YAML configs, validation rules, or ticketing platforms. The backend knows nothing about React, Tailwind, or how messages are rendered.

---

## Tech Stack

### Frontend

- React 18+ with TypeScript (strict mode)
- Vite for build and dev server (port 5173)
- Tailwind CSS + shadcn/ui for styling
- Zustand for client-side state management
- React Router v6 for routing
- Lucide React for icons
- Native fetch for REST calls and SSE stream consumption

### Backend

- Python 3.12+
- FastAPI for REST/SSE endpoints (port 8000)
- Google ADK (Agent Development Kit) for multi-agent orchestration
- Gemini 2.0 Flash as the LLM (via ADK)
- PyYAML + Pydantic for config loading and validation
- ADK InMemorySessionService for session state (MVP1)
- httpx for async HTTP calls to ticketing platforms

---

## Code Readability Standards

**Readability is the top priority.** Write code that a junior developer can read, understand, and modify without needing to ask for help. This does not mean sacrificing performance or optimization — it means choosing the clearest way to express logic while still being efficient.

### General Rules

- Use clear, descriptive variable and function names. Prefer `user_response_text` over `resp` or `txt`. Prefer `filteredIntakeConfigs` over `fc`.
- Avoid clever one-liners, nested ternaries, or chained operations that require mental unpacking. Break complex logic into named intermediate variables.
- Keep functions short and focused. A function should do one thing. If it's doing multiple things, split it up.
- Avoid deep nesting. If a function has more than 2-3 levels of indentation, refactor using early returns, guard clauses, or helper functions.
- Use `if/else` over ternaries when the logic is anything beyond trivially simple.
- Prefer explicit over implicit. Don't rely on type coercion, implicit returns, or side effects that aren't obvious.

### Python (Backend)

- Use type hints on all function signatures and return types.
- Use descriptive variable names — no single-letter variables except in trivial loops (`for i in range(10)`).
- Prefer `dataclasses` or Pydantic models over raw dictionaries for structured data.
- Use f-strings for string formatting.
- Avoid complex list comprehensions. If a comprehension has a condition and a transformation, use a regular loop instead.

### TypeScript (Frontend)

- Define explicit TypeScript interfaces for all props, state, and API responses. No `any` types.
- Use named exports, not default exports (exception: page-level components if required by routing).
- Prefer `async/await` over `.then()` chains.
- Destructure props at the function signature level for components.
- Use `const` by default. Only use `let` when reassignment is genuinely needed.

---

## Function Documentation Requirements

**Every function must have a documentation block** that describes what it does, what it takes in, and what it returns. No exceptions.

### Python Docstrings

Use Google-style docstrings on every function, method, and class:

```python
def validate_user_response(
    response_text: str,
    validation_criteria: dict,
    max_retries: int = 3,
) -> ValidationResult:
    """Validates a user's response against the criteria defined in the YAML config.

    Checks the response text against the validation rules (min length, required keywords,
    format patterns) and returns a result indicating pass/fail with feedback.

    Args:
        response_text: The raw text response from the user.
        validation_criteria: Dictionary of validation rules from the YAML config,
            including 'min_length', 'required_keywords', and 'format' fields.
        max_retries: Maximum number of validation attempts allowed before
            accepting the best available answer. Defaults to 3.

    Returns:
        A ValidationResult containing:
            - is_valid: Whether the response passed validation.
            - feedback: Human-readable explanation of what passed or failed.
            - retry_count: How many attempts have been made so far.
    """
```

### TypeScript JSDoc

Use JSDoc comments on every function and component:

```typescript
/**
 * Filters the intake config list based on a search query.
 *
 * Performs case-insensitive substring matching against the intake name
 * and description fields. Returns all configs if the query is empty.
 *
 * @param configs - The full list of intake configurations from the API.
 * @param searchQuery - The user's search input text.
 * @returns A filtered array of configs that match the search query.
 */
function filterIntakeConfigs(
  configs: IntakeConfigSummary[],
  searchQuery: string,
): IntakeConfigSummary[] {
```

### What to Include in Every Doc Block

1. **What the function does** — one or two sentences describing its purpose and behavior.
2. **Parameters/Args** — each input with its type and a description of what it represents and any constraints.
3. **Returns** — what the function returns and under what conditions.
4. **Side effects** (if any) — does it modify state, call an API, emit an event?

---

## Code Commenting Standards

Write comments that explain **why**, not **what**. The code itself should be readable enough to show what it does — comments add context that isn't obvious from the code.

### When to Comment

- Explain business logic or domain-specific rules: *"Retry limit is 3 because intake owners requested a balance between thoroughness and user patience."*
- Explain non-obvious decisions: *"We use InMemorySessionService here instead of a database because MVP1 is local-only. This will be swapped for a persistent store in production."*
- Mark TODOs with context: *"TODO(MVP2): Replace with database-backed session service."*
- Explain workarounds or quirks: *"The ADK requires the tool name to match exactly — do not rename without updating the agent config."*
- Clarify complex conditional logic or algorithm steps.

### When NOT to Comment

- Don't restate what the code already says: `# Set the user name` above `user_name = response.name`.
- Don't leave commented-out code. Delete it. Git has history.
- Don't write essay-length comments. Keep them concise.

### Inline Comment Style

```python
# Skip disabled configs — they appear in the catalog but can't start sessions
if not config.enabled:
    continue

# Semantic search is optional and can fail without blocking submission
# If the embedding API is down, we still have exact + fuzzy results
try:
    semantic_results = await run_semantic_search(query, candidates)
except EmbeddingAPIError:
    semantic_results = []
```

```typescript
// Chat messages use aria-live="polite" so screen readers announce new messages
// without interrupting the user's current focus
<div role="log" aria-live="polite">
```

---

## Project Structure

Follow the established directory structure. Don't create new top-level folders without a clear reason.

### Backend

```
backend/
├── app/
│   ├── main.py
│   ├── routes/           # FastAPI route handlers
│   ├── agents/           # Google ADK agents and tools
│   │   └── tools/        # FunctionTools used by agents
│   ├── adapters/         # Platform submission adapters (Jira, ServiceNow, etc.)
│   ├── configs/          # Product YAML configuration files
│   └── models/           # Pydantic schemas and data models
├── tests/
├── .env
└── requirements.txt
```

### Frontend

```
frontend/src/
├── pages/                # Top-level route pages
├── components/           # Reusable UI components
│   ├── layout/           # Header, Footer, PageLayout
│   ├── catalog/          # IntakeCard, SearchBar, CardGrid
│   └── chat/             # ChatWindow, MessageBubble, ChatInput, etc.
├── hooks/                # Custom React hooks
├── services/             # API client functions
├── stores/               # Zustand stores
└── types/                # TypeScript interfaces and types
```

---

## Key Patterns to Follow

### Backend

- **Adapter pattern** for platform integrations. All ticketing platforms implement the `SubmissionAdapter` base class. Never put platform-specific logic in agents or routes.
- **YAML-driven behavior.** Business logic is in the YAML config, not hardcoded. Agents read config from session state — they don't contain product-specific rules.
- **Session state is the source of truth.** All question progress, validation status, and answers live in the ADK session state, not in local variables.
- **Tools are thin wrappers.** Agent tools (FunctionTools) should be small functions that read/write state and call adapters. Heavy logic belongs in dedicated modules.

### Frontend

- **The frontend is a dumb client.** It renders whatever the backend sends. It does not validate, skip questions, or make decisions about flow.
- **SSE events drive the UI.** Each event type (`message`, `ui_control`, `progress`, `submission_result`, `duplicate_candidates`) maps to a specific rendering behavior.
- **Zustand for shared state**, React hooks for component-local state. Don't mix them.
- **Components are small and composable.** Each component does one thing. ChatWindow assembles MessageBubble, ChatInput, ProgressBar, etc.

### Both

- **No hardcoded strings** for anything configurable. Use constants, enums, or config values.
- **Error handling everywhere.** Every API call, every async operation, every adapter call should have try/catch with meaningful error messages.
- **No `console.log` in committed code** (frontend). Use proper error boundaries or structured logging.
- **No `print()` in committed code** (backend). Use Python's `logging` module.

---

## Git and Version Control

- Write clear, descriptive commit messages. Prefix with the area: `frontend: add duplicate candidate card component` or `backend: implement fuzzy matching in Jira adapter`.
- Don't commit `.env` files, `node_modules`, `__pycache__`, or `venv` directories.
- Keep the `.gitignore` up to date.

---

## Testing

- Backend: Write tests for adapters, tools, and API routes. Use pytest.
- Frontend: Write tests for hooks and utility functions. Use Vitest + React Testing Library.
- Every new feature should include at least basic happy-path tests.

---

## Task Summary, Code Review, and Code Cleanup

Every parent task ends with three mandatory steps before moving to the next parent task:

### 1. Task Summary

After completing all implementation sub-tasks within a parent task, write a **task summary document**.

- **Location:** `tasks/task_summaries/`
- **Filename:** `summary-[feature-name]-[track]-task-[N].md`
- **Content:** What was built, key decisions and reasoning, key insights and gotchas, key outcomes, files created/modified, new dependencies, and open issues or TODOs.

### 2. Code Review

After the task summary, conduct a **code review** — walking through the code file by file as if explaining it to a junior developer.

- **Location:** `tasks/code_reviews/`
- **Filename:** `review-[feature-name]-[track]-task-[N].md`
- **Content:** Code structure overview, file-by-file walkthrough (approach, workflow, documentation, readability, issues), best practices checklist, changes made during review, and final assessment.

The code review verifies that all code follows project standards: function documentation with inputs/outputs, comments that explain "why" not "what", junior-readable code, proper error handling, no `console.log`/`print()`, type hints, and tests.

### 3. Code Cleanup

After the code review, perform a **code cleanup** — scan the project directory and remove any temporary, debug, or unnecessary files created during the task.

**What gets removed:**
- Temporary or debug scripts (`test_fix.py`, `debug_sse.sh`, `temp_check.js`)
- Scratch markdown or notes files (`notes.md`, `fix_explanation.md`, `scratch.md`)
- Debug output or log files (`output.log`, `debug_output.txt`, `response_dump.json`)
- Backup or duplicate files (`ChatWindow_backup.tsx`, `main_old.py`)
- Any file not in the established project structure unless the user explicitly requested it

**What stays:** All files in the project structure, task summaries, code reviews, test files, config files, and requirements docs.

**Process:** List files to remove, present to the user for confirmation, delete after approval, verify the directory is clean.

**Proactive prevention:** Avoid creating temporary files in the first place. Use terminal output instead of writing debug files. Never create backup copies — Git handles version history. Never create markdown files to explain a process unless the user explicitly asks — put explanations in the conversation.

The full templates for all three steps are defined in `generate-tasks.md`. Every generated task file includes the summary, code review, and cleanup as the last three sub-tasks of each parent task. Do not skip any of them.

---

## README Maintenance

The `README.md` must always reflect the current state of the project. At minimum it should contain:

1. **Project description** — what this system does and why it exists.
2. **Architecture overview** — the two-app boundary, how they communicate.
3. **Tech stack** — frontend and backend technologies.
4. **Setup instructions** — how to install dependencies and run both apps locally.
5. **Environment variables** — what's needed and where to put them.
6. **Current MVP status** — which MVP is in progress, what's done, what's next.
7. **Project structure** — directory layout for both frontend and backend.

When you add a feature, update the README if it affects setup, structure, or how the system works.
