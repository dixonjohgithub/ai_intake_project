# Agentic Intake System

An agentic conversational intake system that replaces static product intake forms with a dynamic chat interface. Users complete intake questions through a guided conversation, responses are validated, and completed intakes are submitted to ticketing platforms (Jira, ServiceNow, etc.).

## Status

🚧 **MVP1 — In Progress**

## Architecture

```
┌─────────────────────┐     ┌─────────────────────┐     ┌─────────────────────┐
│     FRONTEND        │     │   FASTAPI BACKEND    │     │    ADK AGENTS       │
│                     │     │                      │     │                     │
│  React + TypeScript │◄───►│  Routes, SSE,        │◄───►│  Orchestrator,      │
│  Chat UI, Catalog   │ API │  Sessions, Config    │     │  Validation, Tools, │
│  SSE Consumption    │     │  Loading             │     │  Adapters           │
└─────────────────────┘     └──────────────────────┘     └─────────────────────┘
```

## Tech Stack

**Frontend:** React 18+, TypeScript, Vite, Tailwind CSS, shadcn/ui, Zustand, React Router v6

**Backend:** Python 3.12+, FastAPI, Google ADK, Gemini 2.0 Flash, Pydantic, PyYAML

## Setup

_Setup instructions will be added as MVP1 development progresses._

## Project Structure

```
├── CLAUDE.md                    # AI coding instructions (Cursor/Claude)
├── .github/
│   └── copilot-instructions.md  # AI coding instructions (VS Code/Copilot)
├── frontend/                    # React SPA
│   └── src/
│       ├── pages/
│       ├── components/
│       ├── hooks/
│       ├── services/
│       ├── stores/
│       └── types/
├── backend/                     # FastAPI + ADK
│   ├── app/
│   │   ├── routes/
│   │   ├── agents/
│   │   ├── adapters/
│   │   ├── configs/
│   │   └── models/
│   └── tests/
└── tasks/                       # PRDs, task lists, summaries, reviews
    ├── task_summaries/
    └── code_reviews/
```

## Development Workflow

See `tasks/README.md` for the full AI-assisted development workflow.
