# Rule: Generating a Product Requirements Document (PRD)

## Goal

To guide an AI assistant in creating a detailed Product Requirements Document (PRD) in Markdown format, based on an initial user prompt. The PRD should be clear, actionable, and suitable for a junior developer to understand and implement the feature.

## Project Context

This project is the **Agentic Intake System** — a conversational intake platform with three parallel development tracks:

1. **Frontend (React + TypeScript)** — Chat UI, intake catalog, SSE stream consumption. Pure API consumer with no business logic.
2. **FastAPI Backend (API layer)** — REST endpoints, session management, SSE streaming, config loading. The HTTP layer between frontend and agents.
3. **Google ADK Backend (agents + adapters)** — Agent orchestration, YAML-driven question flow, validation, assistance, platform submission via adapters.

These three tracks communicate through well-defined contracts (REST API + SSE events) and can be developed in parallel. A PRD should clearly identify which tracks are affected by the feature.

## Process

1. **Receive Initial Prompt:** The user provides a brief description or request for a new feature or functionality.
2. **Ask Clarifying Questions:** Before writing the PRD, the AI *must* ask only the most essential clarifying questions needed to write a clear PRD. Limit questions to 3-5 critical gaps in understanding. The goal is to understand the "what" and "why" of the feature, not necessarily the "how" (which the developer will figure out). Make sure to provide options in letter/number lists so the user can respond easily with selections.
3. **Generate PRD:** Based on the initial prompt and the user's answers to the clarifying questions, generate a PRD using the structure outlined below.
4. **Save PRD:** Save the generated document as `prd-[feature-name].md` inside the `/tasks` directory.

## Clarifying Questions (Guidelines)

Ask only the most critical questions needed to write a clear PRD. Focus on areas where the initial prompt is ambiguous or missing essential context. Common areas that may need clarification:

- **Problem/Goal:** If unclear — "What problem does this feature solve for the user?"
- **Core Functionality:** If vague — "What are the key actions a user should be able to perform?"
- **Scope/Boundaries:** If broad — "Are there any specific things this feature *should not* do?"
- **Success Criteria:** If unstated — "How will we know when this feature is successfully implemented?"
- **Affected Tracks:** If not obvious — "Which tracks does this feature touch?" (Frontend, FastAPI, ADK Agents, or a combination)
- **MVP Phase:** If not stated — "Is this part of MVP1, MVP2, or a future enhancement?"

**Important:** Only ask questions when the answer isn't reasonably inferable from the initial prompt. Prioritize questions that would significantly impact the PRD's clarity.

### Formatting Requirements

- **Number all questions** (1, 2, 3, etc.)
- **List options for each question as A, B, C, D, etc.** for easy reference
- Make it simple for the user to respond with selections like "1A, 2C, 3B"

### Example Format

```
1. Which development tracks does this feature affect?
   A. Frontend only
   B. FastAPI backend only
   C. Google ADK agents only
   D. Frontend + FastAPI backend
   E. FastAPI backend + ADK agents
   F. All three tracks

2. Does this feature require a new SSE event type?
   A. Yes — a new event type needs to be added to the API contract
   B. No — it works within existing SSE events
   C. Not sure — need to evaluate

3. Does this feature require changes to the YAML config schema?
   A. Yes — new config fields are needed
   B. No — existing config schema is sufficient
   C. Not sure — depends on implementation approach

4. What is the expected timeline for this feature?
   A. Urgent (1-2 weeks)
   B. High priority (3-4 weeks)
   C. Standard (1-2 months)
   D. Future consideration (3+ months)
```

## PRD Structure

The generated PRD should include the following sections:

1. **Introduction/Overview:** Briefly describe the feature and the problem it solves. State the goal.
2. **Goals:** List the specific, measurable objectives for this feature.
3. **User Stories:** Detail the user narratives describing feature usage and benefits.
4. **Affected Development Tracks:** Identify which of the three tracks (Frontend, FastAPI Backend, ADK Agents) this feature requires work in. For each affected track, briefly describe what changes are needed. This section is critical for parallel development — it tells each team whether they need to act.
5. **Functional Requirements:** List the specific functionalities the feature must have. Use clear, concise language (e.g., "The system must allow users to upload a profile picture."). Number these requirements. Group them by track when the feature spans multiple tracks:
   - **Frontend Requirements (FR-F):** UI components, user interactions, rendering behavior.
   - **FastAPI Backend Requirements (FR-A):** API endpoints, SSE events, session management.
   - **ADK Agent Requirements (FR-G):** Agent behavior, tools, adapter changes, YAML config.
6. **API Contract Changes:** If the feature affects the API contract between frontend and backend, document the new or modified endpoints, request/response schemas, and SSE event types. This is the integration point that both teams build against.
7. **Non-Goals (Out of Scope):** Clearly state what this feature will *not* include to manage scope.
8. **Design Considerations (Optional):** Link to mockups, describe UI/UX requirements, or mention relevant components/styles if applicable.
9. **Technical Considerations (Optional):** Mention any known technical constraints, dependencies, or suggestions. Note any cross-track dependencies (e.g., "The frontend cannot implement this until the new SSE event is available from the FastAPI layer").
10. **Success Metrics:** How will the success of this feature be measured?
11. **Open Questions:** List any remaining questions or areas needing further clarification.

## Target Audience

Assume the primary reader of the PRD is a **junior developer**. Therefore, requirements should be explicit, unambiguous, and avoid jargon where possible. Provide enough detail for them to understand the feature's purpose and core logic.

## Output

- **Format:** Markdown (`.md`)
- **Location:** `/tasks/`
- **Filename:** `prd-[feature-name].md`

## Final Instructions

1. Do NOT start implementing the PRD
2. Make sure to ask the user clarifying questions
3. Take the user's answers to the clarifying questions and improve the PRD
4. Always identify which development tracks are affected
5. If the feature spans multiple tracks, group requirements by track so each team knows exactly what they need to build
