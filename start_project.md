Here's the complete command to kick off MVP1 development:

```text
Use @create-prd.md to create a PRD.

Here's the feature I want to build: MVP1 conversational intake system. A chat-based 
intake that replaces static forms with a dynamic conversational interface. The system 
walks users through product-specific intake questions one at a time, validates responses 
against configurable criteria, offers assistance when users say "I don't know", supports 
required and optional questions with text, dropdown, and multi-select types, and submits 
completed intakes to Jira via the adapter pattern. Each product team defines their intake 
process in a YAML config file. The frontend is a React SPA with two pages: an intake 
catalog landing page with a searchable card grid, and a conversational intake page with 
a chat interface, step progress indicator, and sidebar. The backend is FastAPI + Google 
ADK with a multi-agent hierarchy (orchestrator, intake loop, question cycle, validation, 
assistance, and submission agents). Communication between frontend and backend is via 
REST endpoints and Server-Sent Events (SSE). MVP1 is local development only — no auth, 
no Docker, no cloud deployment.

Reference these project docs for context:
- @agentic_intake_project_overview.md (project overview and MVP roadmap)
- @agentic_intake_requirements_mvp1.md (MVP1 architecture, API contract, agent hierarchy)
- @agentic_intake_frontend_ui_requirements.md (frontend UI specs)
- @agentic_intake_logging_auditing.md (logging and audit requirements)
- @CLAUDE.md (coding standards and project conventions)
```

After the AI generates the PRD and you approve it, follow up with:

```text
Take @tasks/prd-mvp1-intake-system.md and create tasks using @generate-tasks.md

Reference these for implementation details:
- @agentic_intake_requirements_mvp1.md (API contract, agent hierarchy, adapter pattern)
- @agentic_intake_frontend_ui_requirements.md (component structure, file paths)
- @CLAUDE.md (coding standards — every function needs docstrings, code must be commented)
```

Then start working through the tasks:

```text
Start on task 1.1 from @tasks/tasks-mvp1-intake-system-adk-agents.md
```