# AI Dev Tasks — Agentic Intake System

This directory contains structured prompts that guide AI coding assistants (Cursor/Claude, VS Code/Copilot, Claude Code, etc.) through a repeatable feature development workflow. Adapted for the Agentic Intake System's three-track parallel architecture.

## The Three Development Tracks

This project has three independent development tracks that communicate through a defined API contract:

```
┌─────────────────────┐     ┌─────────────────────┐     ┌─────────────────────┐
│     FRONTEND        │     │   FASTAPI BACKEND    │     │    ADK AGENTS       │
│                     │     │                      │     │                     │
│  React + TypeScript │◄───►│  Routes, SSE,        │◄───►│  Orchestrator,      │
│  Chat UI, Catalog   │ API │  Sessions, Config    │     │  Validation, Tools, │
│  SSE Consumption    │     │  Loading             │     │  Adapters           │
└─────────────────────┘     └──────────────────────┘     └─────────────────────┘
```

Each track gets its own task file so developers (or AI assistants) can work on them in parallel without stepping on each other.

## Workflow: From Idea to Implemented Feature

### Step 1: Create a PRD

Use the PRD template to define what you're building before writing any code.

**For MVP1 features:**

```text
Use @create-prd.md to create a PRD.

Here's the feature I want to build: [Describe your feature]

Reference these project docs for context:
- @agentic_intake_project_overview.md (project overview and MVP roadmap)
- @agentic_intake_requirements_mvp1.md (MVP1 architecture, API contract, agent hierarchy)
- @agentic_intake_frontend_ui_requirements.md (frontend UI specs)
- @agentic_intake_logging_auditing.md (logging and audit requirements)
- @CLAUDE.md (coding standards and project conventions)
```

**For MVP2 features:**

```text
Use @create-prd.md to create a PRD.

Here's the feature I want to build: [Describe your feature]

Reference these project docs for context:
- @agentic_intake_project_overview.md (project overview and MVP roadmap)
- @agentic_intake_mvp2_requirements_1.md (duplicate detection requirements)
- @agentic_intake_frontend_ui_requirements.md (frontend UI specs)
- @agentic_intake_logging_auditing.md (logging and audit requirements)
- @CLAUDE.md (coding standards and project conventions)
```

The AI will ask clarifying questions, then generate a PRD saved to `tasks/prd-[feature-name].md`.

### Step 2: Generate Task Lists

Feed the PRD into the task generator to create per-track task files.

```text
Take @tasks/prd-[feature-name].md and create tasks using @generate-tasks.md

Reference these for implementation details:
- @agentic_intake_requirements_mvp1.md (API contract, agent hierarchy, adapter pattern)
- @agentic_intake_frontend_ui_requirements.md (component structure, file paths)
- @CLAUDE.md (coding standards — every function needs docstrings, code must be commented)
```

The AI will:
1. Identify which tracks are affected
2. Generate high-level parent tasks for each track
3. Wait for your "Go" to generate detailed sub-tasks
4. Save separate task files per track:
   - `tasks/tasks-[feature-name]-frontend.md`
   - `tasks/tasks-[feature-name]-fastapi.md`
   - `tasks/tasks-[feature-name]-adk-agents.md`
   - `tasks/tasks-[feature-name]-integration.md` (if needed)

### Step 3: Work Through Tasks

Tell the AI to work through one track at a time, one sub-task at a time:

```text
Start on task 1.1 from @tasks/tasks-[feature-name]-frontend.md
```

The AI completes the sub-task, checks it off in the markdown file, and waits for you to review before moving on.

Every parent task ends with three mandatory steps before moving to the next:

```
1.1  Implementation sub-task
1.2  Implementation sub-task
1.3  Write unit tests
1.4  Write task summary   → tasks/task_summaries/
1.5  Code review           → tasks/code_reviews/
1.6  Code cleanup          → remove temp files, verify clean directory
     ↓
2.0  Next parent task begins
```

**Task Summary:** Captures what was built, key decisions, insights, outcomes, and open issues. Written by the AI immediately after the implementation sub-tasks are complete.

**Code Review:** The AI walks through the code file by file, explaining the approach, workflow, and patterns as if teaching a junior developer. You can ask questions, request changes, or approve. A best practices checklist is verified against project standards. The review document is saved after both sides are satisfied.

**Code Cleanup:** The AI scans the project directory for any temporary files, debug scripts, scratch notes, backup copies, or anything not in the established project structure. It presents the list for your confirmation, then removes them. This keeps the project directory clean and modular.

### Step 4: Integrate

After all track-specific tasks are done, work through the integration task file to connect everything end-to-end.

```text
Start on task 1.1 from @tasks/tasks-[feature-name]-integration.md
```

## Files in This Directory

| File | Purpose |
|------|---------|
| `create-prd.md` | Guides the AI in generating a PRD with track-aware requirements |
| `generate-tasks.md` | Takes a PRD and generates per-track task checklists with built-in summary and review steps |

## Project Reference Documents

These docs live at the project root and are referenced during PRD creation and task generation:

| File | Purpose |
|------|---------|
| `agentic_intake_project_overview.md` | High-level project context, MVP roadmap, document index |
| `agentic_intake_requirements_mvp1.md` | MVP1 architecture, API contract, agent hierarchy, adapters |
| `agentic_intake_mvp2_requirements_1.md` | MVP2 duplicate detection requirements |
| `agentic_intake_frontend_ui_requirements.md` | Frontend pages, components, visual design, accessibility |
| `agentic_intake_logging_auditing.md` | Four audit streams, compliance, logging strategy |
| `CLAUDE.md` | Coding standards, project structure, patterns, documentation rules |

## Example `/tasks` Directory After a Feature

```
tasks/
├── create-prd.md                                        # PRD generation template
├── generate-tasks.md                                    # Task list generation template
├── README.md                                            # This file
├── prd-mvp1-intake-system.md                            # PRD for the feature
├── tasks-mvp1-intake-system-frontend.md                 # Frontend task checklist
├── tasks-mvp1-intake-system-fastapi.md                  # FastAPI task checklist
├── tasks-mvp1-intake-system-adk-agents.md               # ADK agents task checklist
├── tasks-mvp1-intake-system-integration.md              # Cross-track integration checklist
├── task_summaries/
│   ├── summary-mvp1-intake-system-frontend-task-1.md    # What was built, decisions, outcomes
│   ├── summary-mvp1-intake-system-frontend-task-2.md
│   ├── summary-mvp1-intake-system-adk-agents-task-1.md
│   └── ...
└── code_reviews/
    ├── review-mvp1-intake-system-frontend-task-1.md     # File-by-file review, best practices check
    ├── review-mvp1-intake-system-frontend-task-2.md
    ├── review-mvp1-intake-system-adk-agents-task-1.md
    └── ...
```

## Tips

- **Be specific** in your initial feature description. Reference the requirements docs.
- **Review parent tasks** before saying "Go" — it's easier to fix the plan at the high level.
- **Work one track at a time** to keep the AI focused and avoid context switching.
- **Check off tasks as you go** — this gives the AI (and you) a clear picture of progress.
- **Don't skip summaries or code reviews** — they build a knowledge base that compounds over time.
- **Integration comes last** — each track should work with mocks before connecting to the real thing.
