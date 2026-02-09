# Agentic Intake System

An AI-powered conversational intake system that replaces static product intake forms with a dynamic chat interface. Users complete intake questions through a guided conversation with intelligent agents that validate responses, offer assistance, and submit completed intakes to ticketing platforms (Jira, ServiceNow, etc.).

## MVP Status

**MVP1 — Complete.** Conversational intake with validation, assistance, and platform submission.

**MVP2 — Next.** Duplicate detection before submission (exact, fuzzy, and semantic matching).

## Architecture

This is a two-application system with a strict boundary between frontend and backend:

```
┌─────────────────────┐         ┌──────────────────────┐
│     FRONTEND         │         │   BACKEND             │
│                      │         │                       │
│  React + TypeScript  │◄──────►│  FastAPI + Google ADK  │
│  Chat UI, Catalog    │ REST + │  Agents, Validation,   │
│  SSE Consumption     │  SSE   │  Adapters, Configs     │
└─────────────────────┘         └──────────────────────┘
```

The frontend is a pure API consumer — no business logic, no agent awareness, no platform knowledge. The backend orchestrates a multi-agent pipeline via Google ADK:

```
Root Orchestrator
├── Greeter Agent — collects user name and email
├── Intake Loop — iterates over all questions
│   └── Question Cycle
│       ├── Ask Agent — presents the question
│       ├── Router Agent — classifies user response
│       │   ├── Validation Agent — evaluates answer quality
│       │   └── Assist Agent — helps stuck users
│       └── Completion Checker — exits when answered/skipped
└── Submission Agent — aggregates answers and submits to platform
```

## Tech Stack

**Frontend:** React 19, TypeScript 5.9, Vite 7, Tailwind CSS, shadcn/ui, Zustand, React Router v7, Lucide React

**Backend:** Python 3.12+, FastAPI, Google ADK, Gemini 2.0 Flash, Pydantic, PyYAML, atlassian-python-api

## Prerequisites

- **Python 3.12+** with pip
- **Node.js 18+** with npm
- **Google API Key** for Gemini (get one at [AI Studio](https://aistudio.google.com/apikey))
- **Jira credentials** (optional — only needed for real ticket submission)

## Setup

### Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your API keys (see Environment Variables below)
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install
```

## Running Locally

Start the backend first, then the frontend:

```bash
# Terminal 1 — Backend (port 8000)
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend (port 5173)
cd frontend
npm run dev
```

Open [http://localhost:5173](http://localhost:5173) in your browser. The Vite dev server proxies `/api` requests to the backend automatically.

## Environment Variables

All backend environment variables are configured in `backend/.env`:

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GOOGLE_API_KEY` | Yes | — | Gemini API key for ADK agents and LLM calls |
| `GOOGLE_GENAI_USE_VERTEXAI` | No | `FALSE` | Set `TRUE` to use Vertex AI instead of direct Gemini API |
| `GEMINI_MODEL` | No | `gemini-2.0-flash` | Model name used by all agents |
| `USE_CORPORATE_CLIENT` | No | `false` | Set `true` to use a corporate proxy for model access |
| `USE_MOCK_AGENT` | No | `true` | Set `true` to bypass real agents (no API key needed) |
| `JIRA_BASE_URL` | For Jira | — | Jira Cloud instance URL (e.g., `https://company.atlassian.net`) |
| `JIRA_USER_EMAIL` | For Jira | — | Jira service account email |
| `JIRA_API_TOKEN` | For Jira | — | Jira API token |
| `SNOW_USERNAME` | Future | — | ServiceNow service account username |
| `SNOW_PASSWORD` | Future | — | ServiceNow service account password |

## Running Tests

```bash
# Backend tests (from backend/)
source venv/bin/activate
pytest

# Frontend tests (from frontend/)
npx vitest run
```

## Project Structure

```
├── README.md
├── CLAUDE.md                        # AI coding instructions
├── frontend/
│   └── src/
│       ├── pages/                   # CatalogPage, IntakePage
│       ├── components/
│       │   ├── layout/              # Header, Footer, PageLayout
│       │   ├── catalog/             # IntakeCard, SearchBar, CardGrid
│       │   └── intake/              # ChatWindow, ChatInput, ProgressBar,
│       │                            # Sidebar, StepIndicator, DropdownSelect,
│       │                            # MultiSelect, SubmissionSuccess
│       ├── hooks/                   # useChat (SSE streaming)
│       ├── services/                # API client (api.ts)
│       ├── stores/                  # Zustand (chatStore)
│       └── types/                   # TypeScript interfaces
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI entry point
│   │   ├── logging_config.py        # Structured JSON logging
│   │   ├── routes/                  # chat.py, sessions.py, config.py
│   │   ├── agents/                  # orchestrator.py, ask/router/validation/
│   │   │   │                        # assist/submission agents
│   │   │   └── tools/               # config_loader, submit_tool, aggregation,
│   │   │                            # state_tools, skip_tool
│   │   ├── adapters/                # base.py, jira_adapter, test_adapter,
│   │   │                            # servicenow_adapter, webhook_adapter
│   │   ├── configs/                 # Product YAML configuration files (12 intakes)
│   │   ├── models/                  # Pydantic schemas
│   │   └── services/                # config_service, audit_logger
│   ├── tests/                       # pytest test suite
│   ├── logs/                        # Structured JSON log files (gitignored)
│   └── requirements.txt
└── tasks/                           # Task lists, summaries, code reviews
    ├── task_summaries/
    └── code_reviews/
```

## Adding a New Intake

Each intake product is defined by a YAML configuration file in `backend/app/configs/`. To create a new intake:

1. Copy `_template.yaml` to a new file (e.g., `my_intake.yaml`)
2. Fill in the product name, description, icon, and platform config
3. Define questions with types (`text`, `dropdown`, `multi-select`), validation criteria, and platform field mappings
4. Optionally define steps to group questions into phases
5. Configure field aggregation for combining multiple answers into single platform fields
6. Set `enabled: true` when ready

The system loads all YAML files from the configs directory at startup. Invalid configs are logged but don't prevent other configs from loading.

## Adding a New Platform

All ticketing platforms implement the `SubmissionAdapter` base class in `backend/app/adapters/base.py`:

1. Create a new adapter file (e.g., `my_platform_adapter.py`) implementing `submit()` and `validate_connection()`
2. Register it in `backend/app/adapters/registry.py`
3. Reference the platform type in your YAML config's `platform.type` field

The adapter pattern keeps platform-specific logic isolated from agents and routes.

## Logging

The backend produces four structured JSON log streams in `backend/logs/`:

| Log File | Purpose |
|----------|---------|
| `app.log` | Application events: startup, config loading, HTTP requests/responses |
| `agent_audit.log` | All LLM calls, tool invocations, agent transfers, validation decisions |
| `conversation_audit.log` | User messages and assistant responses in presentation order |
| `platform_audit.log` | External API calls to Jira, ServiceNow, webhooks |

All entries are JSON (one object per line) with `session_id` and `trace_id` for correlation. See `agentic_intake_logging_auditing.md` for the full logging specification.
