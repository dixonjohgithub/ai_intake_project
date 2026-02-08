# Agentic Intake System — MVP2: Duplicate Detection

## Overview

MVP2 extends the intake system with duplicate detection. Before submitting a new intake to the ticketing platform, the system searches for existing tickets that may represent duplicate or overlapping work. It uses three detection layers — exact, fuzzy, and semantic matching — to find potential duplicates and presents them to the user with contact information, enabling collaboration and asset reuse instead of redundant submissions.

### Prerequisites

- MVP1 fully implemented and working (conversational intake, validation, platform submission).
- All MVP1 agent hierarchy, adapter pattern, YAML config format, API contract, and frontend chat UI carry forward unchanged.

### MVP Roadmap Context

- **MVP1**: Intake quality — conversational intake, validation, assistance, and platform submission.
- **MVP2 (this document)**: Duplicate detection — exact, fuzzy, and semantic duplicate search before submission, with contact info for collaboration and asset reuse.

---

## Core Requirements

### Functional Requirements

1. **Duplicate Detection Before Submission**: After all intake questions are answered and aggregated, search the target platform for existing tickets that may be duplicates before creating a new ticket.
2. **Three Detection Layers**: Support exact match (field-level comparison), fuzzy match (token-level similarity), and semantic match (meaning-level similarity via embeddings).
3. **Jira Issue Type Targeting**: For Jira, duplicate detection targets Epics and Features/Stories (configurable per intake). Tasks and sub-tasks are implementation details and are excluded from duplicate comparison.
4. **Confidence Scoring**: Each potential duplicate receives a confidence score (0.0 to 1.0) with the match type (exact, fuzzy, semantic) and which fields matched.
5. **Contact Information**: Each duplicate candidate includes contact details (assignee, reporter, project lead) so the user can reach out for collaboration.
6. **User Decision Flow**: Present duplicates to the user and let them decide: (a) it is a duplicate — collaborate with the existing ticket owner, (b) it is not a duplicate — proceed with submission, or (c) unsure — see more details before deciding.
7. **Configurable Per Intake**: Duplicate detection is opt-in per product YAML config. Products that don't need it continue to work exactly as in MVP1.
8. **Lookback Window**: Only search for duplicates within a configurable time window (default 180 days) to avoid matching against old, completed work.
9. **Backward Compatible**: Existing MVP1 YAML configs work unchanged. If `duplicate_detection` is absent or `enabled: false`, the system skips detection entirely and submits directly (MVP1 behavior).

### Non-Functional Requirements

1. **Detection Performance**: Exact and fuzzy searches complete within 5 seconds. Semantic search completes within 15 seconds.
2. **Graceful Degradation**: If semantic search fails (API error, embedding unavailable), the system proceeds with exact and fuzzy results only — does not block submission.
3. **Platform-Agnostic Design**: Duplicate search uses the same adapter interface as submission. Each platform adapter implements its own search strategy appropriate to the platform's API.

---

## System Architecture Changes (MVP2)

The system boundary between frontend and backend is unchanged from MVP1. The API contract is extended with one new SSE event type. All duplicate detection logic lives in the backend.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                                                                       │
│  FRONTEND (React Application)                                         │
│                                                                       │
│  MVP2 additions:                                                      │
│    - DuplicateCandidateCard component                                 │
│    - DuplicateCandidateList component                                 │
│    - DuplicateActionButtons component                                 │
│    - Handle "duplicate_candidates" SSE event type                     │
│                                                                       │
│  Still knows NOTHING about:                                           │
│    - How duplicates are detected (JQL, fuzzy, embeddings)             │
│    - Adapter pattern or platform APIs                                 │
│    - Confidence scoring algorithms                                    │
│    - YAML config duplicate_detection section                          │
│                                                                       │
└──────────────────────────┬──────────────────────────────────────────────┘
                           │
                    HTTP / SSE (same endpoints, extended events)
                           │
┌──────────────────────────┴──────────────────────────────────────────────┐
│                                                                       │
│  BACKEND (FastAPI + Google ADK Application)                            │
│                                                                       │
│  MVP2 additions:                                                      │
│    - Duplicate Detection SequentialAgent in submission pipeline        │
│    - Duplicate Ranker LlmAgent                                        │
│    - Duplicate Review LlmAgent                                        │
│    - Platform search FunctionTool (adapter.search_duplicates)         │
│    - Semantic search FunctionTool (Gemini embeddings)                 │
│    - Extended adapter interface (search_duplicates, get_ticket_text)  │
│    - Jira adapter JQL search + fuzzy scoring                          │
│    - YAML duplicate_detection config section + Pydantic schema        │
│    - New SSE event: "duplicate_candidates"                            │
│                                                                       │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## API Contract Extensions (MVP2)

All MVP1 endpoints and SSE events remain unchanged. MVP2 adds one new SSE event type.

### New SSE Event: `duplicate_candidates`

Sent during the submission phase when potential duplicates are found. The frontend renders candidate cards with action buttons.

```json
{
  "type": "duplicate_candidates",
  "candidates": [
    {
      "ticket_id": "ALPHA-42",
      "ticket_url": "https://company.atlassian.net/browse/ALPHA-42",
      "title": "Mobile app authentication redesign",
      "description_snippet": "Redesign the auth flow for mobile platforms to support...",
      "status": "In Progress",
      "issue_type": "Epic",
      "match_type": "semantic",
      "confidence": 0.87,
      "matched_fields": ["summary", "description"],
      "contact": {
        "assignee_name": "Jane Smith",
        "assignee_email": "jane.smith@company.com",
        "reporter_name": "Bob Jones",
        "reporter_email": "bob.jones@company.com",
        "project_lead_name": null,
        "project_lead_email": null
      }
    }
  ],
  "actions": [
    {"label": "This is a duplicate — I'll collaborate", "value": "collaborate"},
    {"label": "Not a duplicate — proceed with submission", "value": "proceed"},
    {"label": "Tell me more about these matches", "value": "more_info"}
  ]
}
```

**Frontend behavior:** Render `DuplicateCandidateCard` for each candidate and `DuplicateActionButtons` for the actions. When the user clicks an action, send the action `value` as a regular chat message via `POST /api/chat/{session_id}`.

**Backend behavior:** The Duplicate Review Agent interprets the user's choice and either ends the intake (collaborate), continues to submission (proceed), or provides more detail (more_info).

### Updated TypeScript Types (Frontend)

```typescript
// Additions to src/types/index.ts

export interface DuplicateContact {
  assignee_name: string | null;
  assignee_email: string | null;
  reporter_name: string | null;
  reporter_email: string | null;
  project_lead_name: string | null;
  project_lead_email: string | null;
}

export interface DuplicateCandidate {
  ticket_id: string;
  ticket_url: string;
  title: string;
  description_snippet: string;
  status: string;
  issue_type: string;
  match_type: 'exact' | 'fuzzy' | 'semantic';
  confidence: number;
  matched_fields: string[];
  contact: DuplicateContact;
}

export interface SSEDuplicateCandidatesEvent {
  type: 'duplicate_candidates';
  candidates: DuplicateCandidate[];
  actions: { label: string; value: string }[];
}

// Updated union type
export type SSEEvent =
  | SSEMessageEvent
  | SSEUIControlEvent
  | SSEProgressEvent
  | SSEToolCallEvent
  | SSESubmissionResultEvent
  | SSEErrorEvent
  | SSEDuplicateCandidatesEvent;  // MVP2

// Updated Message type
export interface Message {
  role: 'user' | 'assistant';
  content: string;
  uiControl?: SSEUIControlEvent;
  submissionResult?: SSESubmissionResultEvent;
  duplicateCandidates?: SSEDuplicateCandidatesEvent;  // MVP2
}
```

---

## Duplicate Detection Strategy

### Three Detection Layers

Each layer catches what the others miss. They run in sequence because each is progressively more expensive, and early high-confidence matches can short-circuit later searches.

```
User's Aggregated Intake
        │
        ▼
┌─────────────────────────┐
│  LAYER 1: EXACT MATCH   │  Fast — field-level comparison
│                         │  Matches: same title, same project, same requester
│                         │  Method: Platform query (JQL / ServiceNow GlideRecord)
│                         │  Confidence: 95-100%
└────────┬────────────────┘
         │ No exact match found
         ▼
┌─────────────────────────┐
│  LAYER 2: FUZZY MATCH   │  Medium — token-level similarity
│                         │  Matches: similar titles, overlapping keywords
│                         │  Method: Platform text search + fuzzy scoring (difflib)
│                         │  Confidence: 70-94%
└────────┬────────────────┘
         │ No strong fuzzy match found
         ▼
┌─────────────────────────┐
│  LAYER 3: SEMANTIC MATCH│  Expensive — meaning-level similarity
│                         │  Matches: same intent, different wording
│                         │  Method: Gemini text-embedding-004 + cosine similarity
│                         │  Confidence: scored 0-100%
└────────┬────────────────┘
         │
         ▼
   Deduplicated results ranked by confidence
```

### What Gets Compared (Jira Context)

Duplicate detection targets **Epics** and **Features/Stories** — not tasks or sub-tasks, which are implementation-level items, not intake-level duplicates.

| Intake Field | Compared Against | Detection Layer |
|-------------|-----------------|-----------------|
| Summary / title | Epic & Feature summaries | Exact + Fuzzy |
| Description (business problem + technical requirements) | Epic & Feature descriptions | Fuzzy + Semantic |
| Platform / component labels | Epic labels, components | Exact |
| Request type labels | Epic labels | Exact |
| Priority | Epic priority | Informational only (not a match criterion) |

### Confidence Scoring

| Match Type | Score Range | Meaning |
|-----------|------------|---------|
| Exact | 0.95 - 1.0 | Title or key fields match exactly or near-exactly |
| Fuzzy | 0.70 - 0.94 | Significant keyword and token overlap |
| Semantic | 0.75 - 1.0 | Embedding cosine similarity above threshold |

Only candidates above the configurable `confidence_threshold` (default 0.75) are shown to the user.

---

## YAML Configuration Changes (Backend Only)

### New `duplicate_detection` Section

Added as an optional top-level section. Existing MVP1 configs work unchanged without it.

```yaml
product: "Product Alpha"

platform:
  type: "jira"
  config:
    project_key: "ALPHA"
    issue_type: "Intake Request"
    base_url: "https://yourcompany.atlassian.net"

# ============================================================
# DUPLICATE DETECTION (MVP2)
# ============================================================
# Controls how the system checks for duplicate intakes before
# submission. Remove this section or set enabled: false to skip.
#
# target_issue_types: Which issue types to compare against.
#   For Jira, typically Epics and Stories.
# lookback_days: How far back to search for duplicates.
# confidence_threshold: Minimum score (0.0-1.0) to show a match.
# semantic_search: Enable embedding-based semantic matching.
#   Requires Gemini API access. Falls back gracefully if unavailable.
# match_fields: Which aggregated fields to use for matching,
#   with relative weights for scoring.
# ============================================================
duplicate_detection:
  enabled: true
  target_issue_types: ["Epic", "Story"]
  lookback_days: 180
  confidence_threshold: 0.75
  semantic_search: true
  match_fields:
    - platform_field: "summary"
      weight: 0.4
    - platform_field: "description"
      weight: 0.4
    - platform_field: "labels"
      weight: 0.2

questions:
  # ... same as MVP1, unchanged ...

field_aggregation:
  # ... same as MVP1, unchanged ...
```

### ServiceNow with Duplicate Detection

```yaml
product: "Product Beta"

platform:
  type: "servicenow"
  config:
    instance: "yourcompany.service-now.com"
    table: "sc_request"
    category: "Software Intake"
    assignment_group: "Product Beta Team"

duplicate_detection:
  enabled: true
  target_issue_types: ["sc_request", "sc_req_item"]
  lookback_days: 90
  confidence_threshold: 0.80
  semantic_search: true
  match_fields:
    - platform_field: "description"
      weight: 0.6
    - platform_field: "short_description"
      weight: 0.4

questions:
  # ...
```

### Updated YAML Schema Reference (MVP2 Additions Only)

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `duplicate_detection` | object | no | — | Duplicate detection configuration. Omit to disable. |
| `duplicate_detection.enabled` | boolean | yes | — | Enable or disable duplicate detection |
| `duplicate_detection.target_issue_types` | list[string] | yes | — | Issue types to compare against (e.g., ["Epic", "Story"]) |
| `duplicate_detection.lookback_days` | integer | no | 180 | How far back to search |
| `duplicate_detection.confidence_threshold` | float | no | 0.75 | Minimum score to show a candidate (0.0 - 1.0) |
| `duplicate_detection.semantic_search` | boolean | no | true | Enable embedding-based semantic matching |
| `duplicate_detection.match_fields` | list | no | all text fields | Which fields to compare, with weights |
| `duplicate_detection.match_fields[].platform_field` | string | yes | — | Field name to match against |
| `duplicate_detection.match_fields[].weight` | float | no | 1.0 | Relative weight for scoring (0.0 - 1.0) |

---

## Backend — Agent Architecture Changes

### What Stays the Same from MVP1

Everything above the Submission Agent is identical:

- Root Orchestrator (LlmAgent)
- Intake Loop (LoopAgent — outer)
- Question Cycle (LoopAgent — inner)
- Question Sequence (SequentialAgent) with Ask, Router, Validation, Assist agents
- State Updater (FunctionTool)

### Updated Agent Hierarchy

Only the Submission Agent pipeline is extended:

```
ROOT ORCHESTRATOR (LlmAgent)                          ← unchanged
├── INTAKE LOOP (LoopAgent — outer)                   ← unchanged
│   └── QUESTION CYCLE (LoopAgent — inner)            ← unchanged
│       └── QUESTION SEQUENCE (SequentialAgent)       ← unchanged
│           ├── ASK AGENT                             ← unchanged
│           ├── ROUTER AGENT                          ← unchanged
│           └── STATE UPDATER                         ← unchanged
│
└── SUBMISSION AGENT (SequentialAgent)                ← EXTENDED
    ├── AGGREGATION (FunctionTool)                    ← unchanged
    │
    ├── DUPLICATE DETECTION (SequentialAgent)          ← NEW
    │   ├── PLATFORM SEARCH (FunctionTool)            ← NEW
    │   │     Queries platform for exact + fuzzy matches.
    │   │     Uses adapter.search_duplicates() via REST API.
    │   │
    │   ├── SEMANTIC SEARCH (FunctionTool)            ← NEW
    │   │     Generates Gemini embedding of intake summary.
    │   │     Retrieves existing tickets via adapter.get_ticket_text().
    │   │     Computes cosine similarity.
    │   │     Skipped if semantic_search = false. Falls back on errors.
    │   │
    │   └── DUPLICATE RANKER (LlmAgent)               ← NEW
    │         Evaluates all candidates. Filters noise.
    │         Ranks by true duplication likelihood.
    │
    ├── DUPLICATE REVIEW (LlmAgent)                    ← NEW
    │     If duplicates found: presents candidates, handles user decision.
    │     If no duplicates: skips to Review Agent.
    │     Emits "duplicate_candidates" SSE event for frontend rendering.
    │
    ├── REVIEW AGENT (LlmAgent)                       ← unchanged
    └── PLATFORM SUBMIT (FunctionTool)                ← unchanged
```

### Why Each New Component

| Component | ADK Pattern | Reason |
|-----------|------------|--------|
| Duplicate Detection | SequentialAgent | Fixed ordered steps: platform search → semantic search → rank |
| Platform Search | FunctionTool | Deterministic — constructs query, calls adapter, parses results |
| Semantic Search | FunctionTool | Deterministic — generates embeddings, computes similarity |
| Duplicate Ranker | LlmAgent | Requires reasoning — is this truly a duplicate or just related? |
| Duplicate Review | LlmAgent | Conversational — presents results, handles user decision |

### Updated Communication Flow

```
All questions answered
        │
        ▼
AGGREGATION — build platform payload
        │
        ▼
Check config: duplicate_detection.enabled?
        │
        ├── false (or absent) → skip to REVIEW AGENT (MVP1 behavior)
        │
        └── true
                │
                ▼
        PLATFORM SEARCH → SEMANTIC SEARCH → DUPLICATE RANKER
                │
                ├── Candidates found (above threshold)
                │       │
                │       ▼
                │   DUPLICATE REVIEW
                │       │ (emits "duplicate_candidates" SSE event)
                │       │
                │       ├── User: "collaborate" → show contact info, end intake
                │       ├── User: "more_info" → show detail, ask again
                │       └── User: "proceed" → continue to REVIEW AGENT
                │
                └── No candidates → REVIEW AGENT → PLATFORM SUBMIT
```

---

## Backend — Adapter Interface Changes

The `SubmissionAdapter` base class gets two new methods with default no-op implementations so MVP1 adapters don't break.

### Updated Base Adapter

```python
# app/adapters/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

@dataclass
class SubmissionResult:
    success: bool
    ticket_id: str | None
    ticket_url: str | None
    error: str | None = None

@dataclass
class DuplicateContact:
    assignee_name: str | None = None
    assignee_email: str | None = None
    reporter_name: str | None = None
    reporter_email: str | None = None
    project_lead_name: str | None = None
    project_lead_email: str | None = None

@dataclass
class DuplicateCandidate:
    ticket_id: str
    ticket_url: str
    title: str
    description_snippet: str
    status: str
    issue_type: str
    match_type: str                        # "exact", "fuzzy", "semantic"
    confidence: float                      # 0.0 - 1.0
    matched_fields: list[str] = field(default_factory=list)
    contact: DuplicateContact = field(default_factory=DuplicateContact)

class SubmissionAdapter(ABC):
    """Base interface all platform adapters implement."""

    # --- MVP1 methods ---

    @abstractmethod
    async def submit(self, payload: dict, platform_config: dict) -> SubmissionResult:
        ...

    @abstractmethod
    async def validate_connection(self, platform_config: dict) -> bool:
        ...

    # --- MVP2 methods (default no-op for backward compatibility) ---

    async def search_duplicates(
        self, payload: dict, platform_config: dict, search_config: dict,
    ) -> list[DuplicateCandidate]:
        return []

    async def get_ticket_text(
        self, platform_config: dict, search_config: dict,
    ) -> list[dict]:
        return []
```

### Jira Adapter — Duplicate Search

```python
# app/adapters/jira_adapter.py (MVP2 additions)
from difflib import SequenceMatcher

class JiraAdapter(SubmissionAdapter):

    # ... MVP1 methods unchanged ...

    async def search_duplicates(
        self, payload: dict, platform_config: dict, search_config: dict,
    ) -> list[DuplicateCandidate]:
        jira = self._get_client(platform_config)
        candidates = []
        project_key = platform_config["project_key"]
        issue_types = search_config.get("target_issue_types", ["Epic", "Story"])
        lookback_days = search_config.get("lookback_days", 180)
        issue_type_clause = ",".join([f'"{it}"' for it in issue_types])
        seen_keys = set()

        # LAYER 1: EXACT MATCH via JQL
        summary = payload.get("summary", "")
        if summary:
            jql = (
                f'project = {project_key} '
                f'AND issuetype in ({issue_type_clause}) '
                f'AND summary ~ "\\"{summary}\\"" '
                f'AND created >= -{lookback_days}d '
                f'ORDER BY created DESC'
            )
            results = jira.jql(jql, limit=10, fields=[
                "summary", "description", "status", "issuetype",
                "assignee", "reporter", "project"
            ])
            for issue in results.get("issues", []):
                seen_keys.add(issue["key"])
                candidates.append(self._to_candidate(
                    issue, platform_config, match_type="exact", confidence=0.95
                ))

        # LAYER 2: FUZZY MATCH via keyword search
        keywords = self._extract_keywords(payload)
        if keywords:
            keyword_query = " OR ".join([f'text ~ "{kw}"' for kw in keywords[:5]])
            jql = (
                f'project = {project_key} '
                f'AND issuetype in ({issue_type_clause}) '
                f'AND ({keyword_query}) '
                f'AND created >= -{lookback_days}d '
                f'ORDER BY created DESC'
            )
            results = jira.jql(jql, limit=20, fields=[
                "summary", "description", "status", "issuetype",
                "assignee", "reporter", "project"
            ])
            for issue in results.get("issues", []):
                if issue["key"] in seen_keys:
                    continue
                score = self._fuzzy_score(payload, issue)
                if score >= 0.70:
                    seen_keys.add(issue["key"])
                    candidates.append(self._to_candidate(
                        issue, platform_config, match_type="fuzzy", confidence=score
                    ))

        return candidates

    async def get_ticket_text(
        self, platform_config: dict, search_config: dict,
    ) -> list[dict]:
        jira = self._get_client(platform_config)
        project_key = platform_config["project_key"]
        issue_types = search_config.get("target_issue_types", ["Epic", "Story"])
        lookback_days = search_config.get("lookback_days", 180)
        issue_type_clause = ",".join([f'"{it}"' for it in issue_types])

        jql = (
            f'project = {project_key} '
            f'AND issuetype in ({issue_type_clause}) '
            f'AND created >= -{lookback_days}d '
            f'ORDER BY created DESC'
        )
        results = jira.jql(jql, limit=100, fields=[
            "summary", "description", "status", "issuetype", "assignee", "reporter"
        ])

        tickets = []
        for issue in results.get("issues", []):
            desc = issue["fields"].get("description") or ""
            tickets.append({
                "ticket_id": issue["key"],
                "text": f"{issue['fields']['summary']}. {desc[:500]}",
                "issue": issue,
            })
        return tickets

    def _to_candidate(self, issue, platform_config, match_type, confidence):
        fields = issue["fields"]
        assignee = fields.get("assignee") or {}
        reporter = fields.get("reporter") or {}
        return DuplicateCandidate(
            ticket_id=issue["key"],
            ticket_url=f"{platform_config['base_url']}/browse/{issue['key']}",
            title=fields.get("summary", ""),
            description_snippet=(fields.get("description") or "")[:200],
            status=fields.get("status", {}).get("name", "Unknown"),
            issue_type=fields.get("issuetype", {}).get("name", "Unknown"),
            match_type=match_type,
            confidence=confidence,
            matched_fields=["summary", "description"],
            contact=DuplicateContact(
                assignee_name=assignee.get("displayName"),
                assignee_email=assignee.get("emailAddress"),
                reporter_name=reporter.get("displayName"),
                reporter_email=reporter.get("emailAddress"),
            ),
        )

    def _extract_keywords(self, payload):
        text = f"{payload.get('summary', '')} {payload.get('description', '')}"
        stop_words = {
            "the", "a", "an", "is", "are", "was", "were", "we", "our",
            "this", "that", "for", "and", "or", "to", "in", "of", "with",
            "have", "has", "been", "will", "would", "should", "can", "need",
        }
        words = text.lower().split()
        return [w for w in words if len(w) > 3 and w not in stop_words][:10]

    def _fuzzy_score(self, payload, issue):
        intake_text = f"{payload.get('summary', '')} {payload.get('description', '')}"
        issue_text = f"{issue['fields'].get('summary', '')} {issue['fields'].get('description', '') or ''}"
        return SequenceMatcher(None, intake_text.lower(), issue_text.lower()).ratio()
```

---

## Backend — Semantic Search

```python
# app/agents/tools/semantic_search.py
import numpy as np
import google.generativeai as genai
from app.adapters.base import DuplicateCandidate, DuplicateContact
import logging

logger = logging.getLogger(__name__)

async def semantic_duplicate_search(
    intake_text: str,
    existing_tickets: list[dict],
    threshold: float = 0.80,
) -> list[DuplicateCandidate]:
    """Compare intake against existing tickets using Gemini embeddings.
    Returns empty list on any error (graceful degradation)."""
    if not existing_tickets:
        return []

    try:
        intake_result = genai.embed_content(
            model="models/text-embedding-004", content=intake_text,
        )
        intake_embedding = np.array(intake_result["embedding"])

        ticket_texts = [t["text"] for t in existing_tickets]
        ticket_result = genai.embed_content(
            model="models/text-embedding-004", content=ticket_texts,
        )
        ticket_embeddings = [np.array(e) for e in ticket_result["embedding"]]

        results = []
        for i, ticket in enumerate(existing_tickets):
            similarity = float(
                np.dot(intake_embedding, ticket_embeddings[i])
                / (np.linalg.norm(intake_embedding) * np.linalg.norm(ticket_embeddings[i]))
            )
            if similarity >= threshold:
                issue = ticket.get("issue", {})
                fields = issue.get("fields", {})
                assignee = fields.get("assignee") or {}
                reporter = fields.get("reporter") or {}
                results.append(DuplicateCandidate(
                    ticket_id=ticket["ticket_id"],
                    ticket_url=ticket.get("ticket_url", ""),
                    title=fields.get("summary", ticket["text"][:100]),
                    description_snippet=ticket["text"][:200],
                    status=fields.get("status", {}).get("name", "Unknown"),
                    issue_type=fields.get("issuetype", {}).get("name", "Unknown"),
                    match_type="semantic",
                    confidence=similarity,
                    matched_fields=["summary", "description"],
                    contact=DuplicateContact(
                        assignee_name=assignee.get("displayName"),
                        assignee_email=assignee.get("emailAddress"),
                        reporter_name=reporter.get("displayName"),
                        reporter_email=reporter.get("emailAddress"),
                    ),
                ))

        results.sort(key=lambda x: x.confidence, reverse=True)
        return results[:10]

    except Exception as e:
        logger.warning(f"Semantic search failed, skipping: {e}")
        return []
```

---

## Backend — Duplicate Detection Orchestrator

```python
# app/agents/tools/duplicate_search.py
from app.adapters.registry import get_adapter
from app.agents.tools.semantic_search import semantic_duplicate_search

async def search_for_duplicates(state: dict) -> dict:
    """Runs all duplicate detection layers. Called as FunctionTool."""
    config = state["config"]
    dup_config = config.get("duplicate_detection", {})

    if not dup_config.get("enabled", False):
        return {"candidates": [], "skipped": True}

    platform_type = config["platform"]["type"]
    platform_config = config["platform"]["config"]
    payload = state["submission_payload"]
    adapter = get_adapter(platform_type)
    all_candidates = []
    seen_ids = set()

    # Layers 1+2: Platform search (exact + fuzzy)
    platform_candidates = await adapter.search_duplicates(
        payload=payload, platform_config=platform_config, search_config=dup_config,
    )
    for c in platform_candidates:
        if c.ticket_id not in seen_ids:
            seen_ids.add(c.ticket_id)
            all_candidates.append(c)

    # Layer 3: Semantic search
    if dup_config.get("semantic_search", True):
        existing_tickets = await adapter.get_ticket_text(
            platform_config=platform_config, search_config=dup_config,
        )
        intake_text = f"{payload.get('summary', '')} {payload.get('description', '')}"
        threshold = dup_config.get("confidence_threshold", 0.75)
        semantic_candidates = await semantic_duplicate_search(
            intake_text=intake_text, existing_tickets=existing_tickets, threshold=threshold,
        )
        for c in semantic_candidates:
            if c.ticket_id not in seen_ids:
                seen_ids.add(c.ticket_id)
                all_candidates.append(c)

    # Filter and rank
    threshold = dup_config.get("confidence_threshold", 0.75)
    filtered = [c for c in all_candidates if c.confidence >= threshold]
    filtered.sort(key=lambda x: x.confidence, reverse=True)

    # Store in session state (top 5)
    state["duplicate_candidates"] = [
        {
            "ticket_id": c.ticket_id, "ticket_url": c.ticket_url,
            "title": c.title, "description_snippet": c.description_snippet,
            "status": c.status, "issue_type": c.issue_type,
            "match_type": c.match_type, "confidence": c.confidence,
            "matched_fields": c.matched_fields,
            "contact": {
                "assignee_name": c.contact.assignee_name,
                "assignee_email": c.contact.assignee_email,
                "reporter_name": c.contact.reporter_name,
                "reporter_email": c.contact.reporter_email,
                "project_lead_name": c.contact.project_lead_name,
                "project_lead_email": c.contact.project_lead_email,
            },
        }
        for c in filtered[:5]
    ]

    return {"candidates_found": len(filtered), "candidates": state["duplicate_candidates"], "skipped": False}
```

---

## Backend — Updated Pydantic Schema

```python
# Additions to app/models/schemas.py

class MatchField(BaseModel):
    platform_field: str
    weight: float = 1.0

class DuplicateDetectionConfig(BaseModel):
    enabled: bool = False
    target_issue_types: list[str] = ["Epic", "Story"]
    lookback_days: int = 180
    confidence_threshold: float = 0.75
    semantic_search: bool = True
    match_fields: Optional[list[MatchField]] = None

class IntakeConfig(BaseModel):
    product: str
    platform: PlatformConfig
    questions: list[Question]
    field_aggregation: Optional[dict[str, FieldAggregation]] = None
    duplicate_detection: Optional[DuplicateDetectionConfig] = None  # MVP2
```

---

## Backend — Updated Session State

```python
{
    # --- MVP1 fields (unchanged) ---
    "product": "Product Alpha",
    "config": { ... },
    "current_question_index": 0,
    "total_questions": 8,
    "current_question_validated": False,
    "current_question_attempts": 0,
    "current_guidance": None,
    "answers": { ... },
    "submission_payload": None,
    "ticket_id": None,
    "ticket_url": None,

    # --- MVP2 additions ---
    "duplicate_candidates": [ ... ],          # list of candidate dicts
    "duplicate_decision": None,               # "proceed" | "collaborate" | null
    "duplicate_collaboration_ticket": None    # ticket_id user chose to collaborate on
}
```

---

## Frontend — New Components

### Updated Project Structure

```
frontend/src/
├── components/
│   ├── ... (all MVP1 components unchanged) ...
│   ├── DuplicateCandidateCard.tsx      # NEW — one potential duplicate
│   ├── DuplicateCandidateList.tsx      # NEW — list of candidate cards
│   └── DuplicateActionButtons.tsx      # NEW — collaborate / proceed / more info
```

### DuplicateCandidateCard

Each card displays:
- **Ticket ID** as clickable link (opens in platform)
- **Title** of the existing ticket
- **Status badge** (In Progress, Backlog, Done, etc.)
- **Issue type badge** (Epic, Story, etc.)
- **Match confidence** with color-coded match type indicator (exact / fuzzy / semantic)
- **Contact section** with assignee and reporter names + email links
- **Description snippet** (expandable)

### Updated useChat Hook

```typescript
// Addition to src/hooks/useChat.ts — handle duplicate_candidates SSE event

if (parsed.type === 'duplicate_candidates') {
  setMessages(prev => {
    const updated = [...prev];
    const lastMsg = updated[updated.length - 1];
    if (lastMsg?.role === 'assistant') {
      lastMsg.duplicateCandidates = parsed;
    }
    return [...updated];
  });
}
```

### Updated ChatWindow

```tsx
// Addition to ChatWindow.tsx — render duplicate candidates

{msg.duplicateCandidates && (
  <div>
    <DuplicateCandidateList candidates={msg.duplicateCandidates.candidates} />
    <DuplicateActionButtons
      actions={msg.duplicateCandidates.actions}
      onAction={(value) => sendMessage(value)}
    />
  </div>
)}
```

---

## Updated Project Structures

### Backend

```
backend/
├── app/
│   ├── main.py                         # unchanged
│   ├── routes/
│   │   ├── chat.py                     # EXTENDED — emit duplicate_candidates SSE event
│   │   ├── sessions.py                 # unchanged
│   │   └── config.py                   # unchanged
│   ├── agents/
│   │   ├── orchestrator.py             # unchanged
│   │   ├── ask_agent.py               # unchanged
│   │   ├── router_agent.py            # unchanged
│   │   ├── validation_agent.py        # unchanged
│   │   ├── assist_agent.py            # unchanged
│   │   ├── submission_agent.py        # EXTENDED — longer pipeline
│   │   ├── duplicate_ranker_agent.py  # NEW
│   │   ├── duplicate_review_agent.py  # NEW
│   │   └── tools/
│   │       ├── submit_tool.py         # unchanged
│   │       ├── state_tools.py         # unchanged
│   │       ├── skip_tool.py           # unchanged
│   │       ├── config_loader.py       # unchanged
│   │       ├── duplicate_search.py    # NEW
│   │       └── semantic_search.py     # NEW
│   ├── adapters/
│   │   ├── base.py                    # EXTENDED — new methods with defaults
│   │   ├── registry.py               # unchanged
│   │   ├── jira_adapter.py           # EXTENDED — JQL search + fuzzy scoring
│   │   └── servicenow_adapter.py     # EXTENDED — GlideRecord search
│   ├── configs/                       # EXTENDED — add duplicate_detection sections
│   └── models/
│       └── schemas.py                 # EXTENDED — DuplicateDetectionConfig
├── tests/
│   ├── ... (MVP1 tests unchanged) ...
│   ├── test_duplicate_search.py       # NEW
│   └── test_semantic_search.py        # NEW
├── .env
└── requirements.txt                   # EXTENDED — add numpy, google-generativeai
```

### Frontend

```
frontend/src/
├── pages/                              # unchanged
├── components/
│   ├── ... (MVP1 components unchanged) ...
│   ├── DuplicateCandidateCard.tsx      # NEW
│   ├── DuplicateCandidateList.tsx      # NEW
│   └── DuplicateActionButtons.tsx      # NEW
├── hooks/
│   └── useChat.ts                      # EXTENDED — handle duplicate_candidates event
├── services/
│   └── api.ts                          # unchanged
├── stores/
│   └── chatStore.ts                    # unchanged
└── types/
    └── index.ts                        # EXTENDED — DuplicateCandidate types
```

---

## Transition Checklist: MVP1 → MVP2

### Backend Steps

1. Extend `base.py` — add `search_duplicates()` and `get_ticket_text()` with default no-op implementations
2. Implement Jira search — JQL exact + fuzzy in `JiraAdapter`
3. Build `semantic_search.py` — Gemini embedding comparison
4. Build `duplicate_search.py` — orchestrates all three layers
5. Build `duplicate_ranker_agent.py` — LLM evaluates candidates
6. Build `duplicate_review_agent.py` — presents to user, handles decision
7. Extend `submission_agent.py` — insert Duplicate Detection between Aggregation and Review
8. Add `DuplicateDetectionConfig` to `schemas.py`
9. Extend `chat.py` — emit `duplicate_candidates` SSE event
10. Update `requirements.txt` — add `numpy`, `google-generativeai`
11. Add `duplicate_detection` section to product YAML configs that want it

### Frontend Steps

1. Add TypeScript types — `DuplicateCandidate`, `DuplicateContact`, `SSEDuplicateCandidatesEvent`
2. Build `DuplicateCandidateCard.tsx`
3. Build `DuplicateCandidateList.tsx`
4. Build `DuplicateActionButtons.tsx`
5. Extend `useChat.ts` — handle `duplicate_candidates` SSE event
6. Extend `ChatWindow.tsx` — render duplicate components when present

### Backward Compatibility Verification

- MVP1 YAML configs (without `duplicate_detection`) must work unchanged
- MVP1 frontend behavior must be identical when no duplicates are detected
- Adapter `search_duplicates()` default returns empty list — no breakage

---

## Additional Backend Dependencies (MVP2)

```
# Add to requirements.txt
numpy>=1.26.0
google-generativeai>=0.8.0
```

---

## Environment Variables

No new environment variables required. Semantic search uses the same `GOOGLE_API_KEY` already configured for ADK/Gemini in MVP1.

| Variable | Required For | Description |
|----------|-------------|-------------|
| `GOOGLE_API_KEY` | All (MVP1 + MVP2) | Gemini API key — used for ADK agents AND text-embedding-004 |
| `JIRA_BASE_URL` | Jira adapter | Jira instance URL |
| `JIRA_API_TOKEN` | Jira adapter | Jira service account API token |
| `JIRA_USER_EMAIL` | Jira adapter | Jira service account email |
| `SNOW_USERNAME` | ServiceNow adapter | ServiceNow service account username |
| `SNOW_PASSWORD` | ServiceNow adapter | ServiceNow service account password |
