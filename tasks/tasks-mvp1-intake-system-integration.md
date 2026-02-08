# MVP1 Conversational Intake System — Integration Tasks

## Track

**Integration (cross-track)**

## Prerequisites

- [ ] Frontend tasks complete (`tasks/tasks-mvp1-intake-system-frontend.md`)
- [ ] FastAPI tasks complete (`tasks/tasks-mvp1-intake-system-fastapi.md`)
- [ ] ADK Agent tasks complete (`tasks/tasks-mvp1-intake-system-adk-agents.md`)

## Relevant Files

- `frontend/src/services/api.ts` - Frontend API client (verify it works against real backend).
- `frontend/src/hooks/useChat.ts` - SSE stream handler (verify it parses real backend events).
- `backend/app/routes/chat.py` - Chat SSE endpoint (wire real agent runner).
- `backend/app/routes/sessions.py` - Session endpoints (verify config loading from real YAML files).
- `backend/app/routes/config.py` - Config endpoint (verify catalog from real config files).
- `backend/app/agents/orchestrator.py` - Agent hierarchy (wire into Runner).
- `backend/app/main.py` - Main app entry point (final wiring).
- `backend/app/configs/*.yaml` - All 12 YAML config files.
- `backend/logs/*.log` - Log files (verify all 4 streams produce events).
- `README.md` - Project README (update with final setup and architecture).

### Notes

- Integration testing requires both the frontend and backend running locally.
- Start the backend first: `cd backend && uvicorn app.main:app --reload --port 8000`
- Start the frontend second: `cd frontend && npm run dev`
- The frontend proxies `/api` to the backend via Vite config — no CORS issues in dev.
- For Jira submission testing, real Jira credentials are needed in `backend/.env`. For testing without Jira, ensure the mock agent flag (`USE_MOCK_AGENT=true`) works for the full flow.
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
  - [ ] 0.1 Create and checkout a new branch: `git checkout -b feature/mvp1-intake-system-integration`
  - [ ] 0.2 Merge or rebase the three track branches (frontend, fastapi, adk-agents) into this integration branch

- [ ] 1.0 Connect frontend to FastAPI backend
  - [ ] 1.1 Remove any frontend API mocks or hardcoded data — ensure all API calls in `src/services/api.ts` point to the real `/api` endpoints via the Vite proxy. If any mock flags or test data were used during frontend development, remove them
  - [ ] 1.2 Start both applications locally (backend on 8000, frontend on 5173). Verify `GET /api/configs` returns all 12 configs and the catalog page renders the card grid correctly with 1 enabled and 11 disabled cards
  - [ ] 1.3 Verify clicking the enabled card ("Product Feature Intake") calls `POST /api/sessions`, receives a session_id, and navigates to `/intake/{session_id}`
  - [ ] 1.4 Verify `GET /api/sessions/{session_id}/status` returns correct initial state (0 questions answered, all steps upcoming) and the IntakePage renders with the step indicator, progress bar, and sidebar
  - [ ] 1.5 Verify the search bar on the catalog page filters cards correctly (matches name and description, includes disabled cards in results)
  - [ ] 1.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-integration-task-1.md`
  - [ ] 1.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-integration-task-1.md`
  - [ ] 1.8 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 2.0 Connect FastAPI to ADK Agent runner
  - [ ] 2.1 Remove the mock agent response handler from the chat endpoint (if `USE_MOCK_AGENT` was used during FastAPI development). Wire the real ADK Runner with the root orchestrator agent into `POST /api/chat/{session_id}`. Ensure the Runner is created with the correct `app_name`, `session_service`, and agent
  - [ ] 2.2 Verify session state flows correctly: send an initial empty/greeting message to start the conversation. Confirm the agent reads the config from session state and presents the first question
  - [ ] 2.3 Verify SSE events are produced correctly from real agent events: `message` events contain the agent's text, `tool_call` events are emitted when agents invoke tools, `[DONE]` is emitted at the end of each stream
  - [ ] 2.4 Verify `ui_control` events are emitted for dropdown and multi-select questions with correct options from the YAML config
  - [ ] 2.5 Verify `progress` events are emitted after each question is answered/skipped with correct counts
  - [ ] 2.6 Verify `step_change` events are emitted when transitioning between steps defined in the YAML config
  - [ ] 2.7 Wire the ADK logging callbacks into the Runner — create `AgentLoggingCallbacks` with the request's `AuditLogger` and pass to the Runner. Verify that `agent_audit.log` captures LLM requests/responses during a chat exchange
  - [ ] 2.8 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-integration-task-2.md`
  - [ ] 2.9 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-integration-task-2.md`
  - [ ] 2.10 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 3.0 End-to-end testing
  - [ ] 3.1 **Full happy path**: Navigate to catalog → click "Product Feature Intake" → complete all 8 questions through the chat interface (provide valid answers that pass validation) → confirm the review summary → verify Jira ticket is created (or mock submission succeeds). Document each step and the expected/actual result
  - [ ] 3.2 **Validation retry flow**: Answer a text question with an insufficient response (too short, missing keywords). Verify the agent rejects it with specific guidance. Provide an improved answer. Verify it passes on the second attempt. Verify attempt count increments correctly
  - [ ] 3.3 **Assistance flow**: On a question, type "I don't know". Verify the Assist Agent responds with a suggested answer based on prior context and the question's guideline. Accept or modify the suggestion and proceed
  - [ ] 3.4 **Skip optional question**: When an optional question is presented, type "skip". Verify the question is skipped with the configured default value. Verify required questions cannot be skipped
  - [ ] 3.5 **Dropdown selection**: When a dropdown question is presented, verify pill/button options appear in the chat. Click an option. Verify the selection is sent as a message and the agent processes it. Verify the control becomes read-only
  - [ ] 3.6 **Multi-select selection**: When a multi-select question is presented, verify chip options appear. Toggle multiple selections. Click Submit. Verify values are sent and processed
  - [ ] 3.7 **Progress tracking**: Throughout the flow, verify the step indicator updates (active → completed → next step active), the progress bar fills proportionally, the sidebar ring percentage increases, and the step context banner updates on step transitions
  - [ ] 3.8 **Submission success**: After all questions are answered and the user confirms, verify the submission_result SSE event is received, the SubmissionSuccess card appears with ticket ID and link, the chat input is hidden, and the progress ring shows 100%
  - [ ] 3.9 **Logging verification**: After completing a full intake, check all 4 log files: (1) `app.log` — startup events, request/response logs. (2) `agent_audit.log` — LLM requests/responses, tool calls, validation decisions. (3) `conversation_audit.log` — all user messages and assistant responses in order, session_start and session_complete events. (4) `platform_audit.log` — Jira API request/response, submission event. Verify trace_id and session_id correlate events correctly
  - [ ] 3.10 **Error handling**: Test session not found (navigate to `/intake/invalid-id`). Verify redirect to catalog with error. Stop the backend and verify the frontend shows "Backend is unavailable" error state
  - [ ] 3.11 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-integration-task-3.md`
  - [ ] 3.12 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-integration-task-3.md`
  - [ ] 3.13 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 4.0 Update README
  - [ ] 4.1 Update `README.md` at the project root with: (1) **Project description** — what the Agentic Intake System does and the problem it solves. (2) **Architecture overview** — the two-app boundary (React frontend + FastAPI/ADK backend), communication via REST + SSE, the agent hierarchy at a high level. (3) **Tech stack** — frontend (React, TypeScript, Vite, Tailwind, shadcn/ui, Zustand, Lucide) and backend (FastAPI, Google ADK, Gemini, Pydantic, PyYAML, atlassian-python-api). (4) **Setup instructions** — prerequisites (Python 3.12+, Node 18+, Google API key, Jira credentials), backend setup (venv, pip install, .env), frontend setup (npm install), running locally (uvicorn + npm run dev). (5) **Environment variables** — table of all backend .env variables with descriptions. (6) **Current MVP status** — MVP1 complete, what it includes, what's next (MVP2 duplicate detection). (7) **Project structure** — directory layout for frontend and backend. (8) **Adding a new intake** — how to create a YAML config. (9) **Adding a new platform** — how to implement an adapter
  - [ ] 4.2 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-integration-task-4.md`
  - [ ] 4.3 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-integration-task-4.md`
  - [ ] 4.4 **Code cleanup** → remove temp files, verify clean directory structure
