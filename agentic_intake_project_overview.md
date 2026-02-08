# Agentic Intake System — Project Overview

## The Problem

Product and technology organizations rely on intake processes to capture new work requests — feature ideas, analytics requests, automation proposals, support tickets. These intakes feed into ticketing platforms like Jira and ServiceNow where work gets planned, prioritized, and executed.

Today, most intake processes use static forms (Google Forms, Jira intake forms, ServiceNow catalog items). These forms collect information, but they don't ensure quality. Submitters leave fields blank, provide vague descriptions, skip critical context, and create duplicate requests for work that already exists. The result is a constant back-and-forth between intake reviewers and submitters to get the information needed to actually plan the work. This wastes time on both sides and delays the start of real work.

Meanwhile, different product teams each have their own intake requirements — different questions, different validation criteria, different ticketing platforms. Building and maintaining a custom intake experience per team is expensive and fragile.

## The Solution

An **agentic conversational intake system** that replaces static forms with a dynamic chat interface powered by AI agents. Instead of filling out a form and hoping it's good enough, the user has a guided conversation with an AI assistant that:

- Asks questions one at a time, adapting tone and context based on prior answers
- Validates each response against configurable quality criteria and asks follow-up questions when answers are insufficient
- Helps users who are stuck by synthesizing what they've already said and suggesting answers
- Detects potential duplicate work before submission, surfacing existing tickets and contact information so users can collaborate instead of creating redundant requests
- Submits the completed intake to the team's ticketing platform with properly structured, validated data

The system is **configuration-driven**. Each product team defines their intake as a YAML file (or MongoDB document) — their questions, validation criteria, platform target, and duplicate detection settings. The backend is universal. Adding a new intake means adding a config file, not writing code.

## Architecture at a Glance

The system is two independent applications connected by an API:

```
┌─────────────────────────────────────┐
│  FRONTEND (React)                   │
│                                     │
│  Intake Catalog → Card grid of      │
│  available intakes, searchable      │
│                                     │
│  Conversational Intake → Chat UI    │
│  with step progress, inline         │
│  controls, streaming responses      │
│                                     │
│  Knows nothing about agents,        │
│  configs, or platforms              │
└──────────────────┬──────────────────┘
                   │ HTTP / SSE
                   │ (API Contract)
┌──────────────────┴──────────────────┐
│  BACKEND (FastAPI + Google ADK)     │
│                                     │
│  Agent orchestration → question     │
│  flow, validation, assistance,      │
│  duplicate detection, submission    │
│                                     │
│  Config-driven → YAML files or      │
│  MongoDB, one per intake            │
│                                     │
│  Platform adapters → Jira,          │
│  ServiceNow, webhooks via REST API  │
│                                     │
│  Knows nothing about React, UI,     │
│  or how responses are rendered      │
└─────────────────────────────────────┘
```

## MVP Roadmap

The project is delivered in two milestones. MVP1 covers the core intake experience. MVP2 adds duplicate detection. Both share the same frontend and backend architecture.

### MVP1 — Intake Quality

The foundation. A user selects an intake from the catalog, has a guided conversation with the AI assistant, and the completed intake is submitted to the target platform with validated, well-structured data.

**Key capabilities:**
- Conversational question flow (text, dropdown, multi-select)
- Response validation against configurable criteria with contextual retry guidance
- "I don't know" assistance — the agent helps the user answer
- Optional question skipping with configurable defaults
- Field aggregation — multiple questions can map to the same platform field
- Platform submission via adapter pattern (Jira fully implemented, ServiceNow and webhook stubbed)
- Streaming responses via SSE for a real-time chat experience

### MVP2 — Duplicate Detection

Before submitting, the system searches the target platform for existing tickets that may represent duplicate or overlapping work. Three detection layers — exact, fuzzy, and semantic matching — find potential duplicates and present them to the user with contact information for the ticket owners.

**Key capabilities:**
- Exact match (JQL / platform query for identical titles)
- Fuzzy match (keyword search + token-level similarity scoring)
- Semantic match (Gemini text embeddings + cosine similarity)
- LLM-powered ranking to filter noise and identify true duplicates vs. merely related work
- User decision flow: collaborate with existing ticket owner, proceed with submission, or request more detail
- Opt-in per intake config — backward compatible with MVP1 configs

---

## Document Index

The project requirements are spread across four documents. Each has a specific scope and audience.

### 1. MVP1 Requirements — Backend & Architecture

**File:** `agentic_intake_requirements.md`

The foundational architecture document. Covers everything needed to build the backend agent system and defines the API contract that the frontend consumes.

**What's in it:**
- Core functional and non-functional requirements
- System architecture boundary diagram (frontend vs. backend responsibilities)
- Complete API contract: all REST endpoints, all SSE event types, request/response schemas
- YAML configuration file format with full examples (Jira, ServiceNow, webhook)
- YAML schema reference (all fields, types, validation rules)
- Platform integration approach (REST API vs. MCP decision and rationale)
- Agent hierarchy and ADK patterns (Root Orchestrator → Intake Loop → Question Cycle → Submission Agent)
- Session state schema
- Submission adapter pattern (base interface, Jira adapter, ServiceNow adapter, registry)
- Backend project structure and implementation (Pydantic models, SSE endpoint, tools)
- Tech stack tables (frontend and backend)
- Local development setup and environment variables

**Audience:** Backend engineers, architects, and anyone who needs to understand the full system design.

---

### 2. MVP2 Requirements — Duplicate Detection

**File:** `agentic_intake_mvp2_requirements.md`

Extends MVP1 with duplicate detection. Covers everything needed to add the detection pipeline to the backend and the candidate display to the frontend.

**What's in it:**
- Duplicate detection functional requirements
- Three-layer detection strategy (exact → fuzzy → semantic) with confidence scoring
- What gets compared (Jira Epics/Stories, summary, description, labels)
- YAML `duplicate_detection` config section (opt-in, backward compatible)
- Agent hierarchy changes (Submission Agent pipeline extended with Detection, Ranker, Review agents)
- Adapter interface extensions (`search_duplicates()`, `get_ticket_text()` with default no-op implementations)
- Jira adapter JQL search and fuzzy scoring implementation
- Semantic search implementation (Gemini text-embedding-004, cosine similarity, graceful degradation)
- Duplicate search orchestrator tool
- Updated session state and Pydantic schema
- API contract extension: new `duplicate_candidates` SSE event type
- Frontend component additions (DuplicateCandidateCard, action buttons)
- Step-by-step transition checklist from MVP1 → MVP2
- Updated backend and frontend project structures

**Audience:** Backend engineers adding duplicate detection, frontend engineers building candidate display.

---

### 3. Frontend UI Requirements

**File:** `agentic_intake_frontend_ui_requirements.md`

Detailed UI specifications for the React frontend application. Covers both pages, visual design, component structure, and the configuration loading strategy.

**What's in it:**
- **Intake Catalog (Landing Page):** Hero section, searchable card grid, card layout (icon, name, description, enabled/disabled status), demo grid setup (1 enabled + 3 disabled cards), responsive behavior
- **Conversational Intake Page:** Horizontal step indicator, progress bar, step context banner, chat message area with streaming, inline UI controls (dropdown pills, multi-select chips), sidebar (progress ring, help panel), chat input, submission success state, error handling
- **Configuration loading strategy:** How configs flow from backend to frontend (the frontend never reads config files), MVP approach (YAML on filesystem), production approach (MongoDB), `ConfigService` abstraction layer with `FileConfigService` and `MongoConfigService`, MongoDB document structure
- **API contract extensions:** Enhanced `GET /api/configs` with display metadata, enhanced session status with steps, new `step_change` SSE event
- **YAML config extensions:** `steps` section for grouping questions into phases, `description`, `icon`, `enabled` fields
- Updated frontend project structure with page/component/hook organization
- Visual design notes (color palette, typography, iconography)
- Accessibility requirements (keyboard navigation, ARIA, WCAG 2.1 AA)

**Audience:** Frontend engineers, UI/UX designers, product managers reviewing the user experience.

---

### 4. Logging & Auditing Requirements

**File:** `agentic_intake_logging_auditing.md`

Defines the logging and auditing strategy for compliance, debugging, and observability. Covers structured logging for all LLM decisions, agent interactions, user conversations, and platform API calls.

**What's in it:**
- Four log streams: application log, agent audit log, conversation audit log, platform audit log
- Complete event taxonomy — every loggable event with fields and triggers
- Structured JSON (JSONL) format with common fields (timestamp, trace_id, session_id)
- Detailed example log entries for LLM requests/responses, validation decisions, user messages, platform submissions, session summaries
- Tracing and correlation: `session_id` for full conversations, `trace_id` for single request/response cycles
- Implementation: JSON formatter, AuditLogger utility class, ADK callback integration, adapter integration
- Privacy and sanitization rules (what's logged in full vs. redacted)
- Log rotation (MVP) and retention policy (production — 1 year for audit logs)
- Debugging workflows with `jq` examples for common questions ("why was this answer rejected?", "why wasn't a duplicate detected?", "what did the user see?")
- Production progression: local files → Cloud Logging → ELK/Splunk

**Audience:** Backend engineers, security/compliance reviewers, operations teams.

---

### 5. Project Overview (This Document)

**File:** `agentic_intake_project_overview.md`

The document you're reading now. Provides the high-level project context, explains the problem and solution, summarizes the MVP roadmap, and serves as an index into the other documents.

**Audience:** Anyone new to the project. Stakeholders, leadership, new team members, reviewers.

---

## How the Documents Relate

```
┌──────────────────────────────────────────────────────────────────┐
│                                                                  │
│  PROJECT OVERVIEW (this doc)                                     │
│  Problem, solution, roadmap, document index                      │
│                                                                  │
├──────┬──────────────────┬──────────────────┬─────────────────────┤
│      │                  │                  │                     │
│      ▼                  ▼                  ▼                     ▼
│  ┌──────────┐  ┌──────────────┐  ┌──────────────┐  ┌───────────────┐
│  │  MVP1     │  │  MVP2         │  │  Frontend UI  │  │  Logging &    │
│  │  Require- │  │  Requirements │  │  Requirements │  │  Auditing     │
│  │  ments    │  │               │  │               │  │               │
│  │           │  │  Extends MVP1 │  │  Landing page │  │  4 log streams│
│  │  Backend  │  │  with dup     │  │  Intake page  │  │  Agent audit  │
│  │  arch,    │  │  detection    │  │  Config load  │  │  Conversation │
│  │  API      │  │  pipeline     │  │  Visual       │  │  audit        │
│  │  contract │  │               │  │  design       │  │  Platform     │
│  │  Agents   │  │  Backward     │  │               │  │  audit        │
│  │  YAML     │  │  compatible   │  │  Consumes     │  │               │
│  │  Adapters │  │  with MVP1    │  │  API from     │  │  Cross-cutting│
│  │           │  │               │  │  MVP1         │  │  — applies to │
│  │  Founda-  │  │               │  │               │  │  all backend  │
│  │  tion     │  │               │  │               │  │  components   │
│  └──────────┘  └──────────────┘  └──────────────┘  └───────────────┘
```

- **MVP1** is the foundation. Read it first.
- **MVP2** builds on MVP1. It only documents what changes — everything else carries forward.
- **Frontend UI** consumes the API contract from MVP1 (and MVP2's SSE extension). It also introduces new config fields (`steps`, `description`, `icon`, `enabled`) that feed the landing page and stepper UI.
- **This overview** ties them together and provides entry points for different audiences.

## Key Architectural Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Frontend ↔ Backend boundary | Strict separation via API contract | Independent development, testability, deployability |
| Agent framework | Google ADK | Multi-agent orchestration, tool calling, session management, Gemini integration |
| Platform integration | REST API via adapter pattern (not MCP) | Deterministic operations, testability, platform parity |
| Config storage (MVP) | YAML files on filesystem | Zero infrastructure, easy to demo |
| Config storage (production) | MongoDB | Dynamic catalog, multi-instance, versioning |
| Duplicate detection embeddings | Gemini text-embedding-004 | Same API key as agent LLM, no extra infrastructure |
| Frontend framework | React 18 + TypeScript + Vite | Industry standard, fast dev experience |
| Streaming | Server-Sent Events (SSE) | Simpler than WebSockets for unidirectional agent→client streaming |

## Getting Started

1. **New to the project?** Read this overview, then skim MVP1 for the architecture.
2. **Backend engineer?** Start with MVP1 requirements. Add MVP2 when ready.
3. **Frontend engineer?** Start with the Frontend UI Requirements, reference MVP1 for the API contract.
4. **Adding a new intake?** Follow the YAML config format in MVP1. Drop the file in the backend configs directory.
5. **Adding a new platform?** Follow the adapter pattern in MVP1. Implement `submit()` and `validate_connection()`.
