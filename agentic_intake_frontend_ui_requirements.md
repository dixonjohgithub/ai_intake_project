# Agentic Intake System — Frontend UI Requirements

## Overview

This document defines the frontend UI requirements for the Agentic Intake System. The frontend is a standalone React application that communicates with the backend exclusively through the API contract defined in the MVP1 architecture document. It has two primary pages: the **Intake Catalog** (landing page) and the **Conversational Intake** (chat page).

The visual style is inspired by the existing legacy intake system but replaces static forms with a dynamic conversational interface powered by the backend agent system.

### Reference

- **MVP1 Requirements**: Architecture, API contract, SSE event types, backend agent hierarchy.
- **MVP2 Requirements**: Duplicate detection SSE event, duplicate candidate cards.
- **Legacy screenshots**: Landing page with card grid, conversational intake page with step progress and chat.

---

## Page 1: Intake Catalog (Landing Page)

### Purpose

The landing page is the entry point. It shows every intake application registered in the system as a card in a searchable grid. Users browse or search for the intake they need, click a card, and are taken to the conversational intake page with the correct configuration loaded.

### Layout

```
┌──────────────────────────────────────────────────────────────────────┐
│  HEADER BAR (red/brand bar)                                          │
│  Logo  |  "Welcome to the AI Intake Assistant"                       │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  HERO SECTION (full-width, background image)                         │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │  GenAI, Automation, and Data Analytics                        │  │
│  │  Intake Management                                            │  │
│  │                                                                │  │
│  │  Welcome, {User Name}!                                        │  │
│  │  How can we help you today?                                   │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────────┐  │
│  │  🔍  Search intakes...                                        │  │
│  └────────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  INTAKE CARD GRID (responsive, filterable)                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌────────┐  │
│  │  ✦ icon      │  │  📊 icon     │  │  ⚙ icon      │  │  🎧    │  │
│  │              │  │              │  │              │  │        │  │
│  │  Submit a    │  │  Request     │  │  Automation  │  │  Req.  │  │
│  │  Gen AI Idea │  │  Analytics   │  │  Intake      │  │  Supp. │  │
│  │              │  │  Support     │  │              │  │        │  │
│  │  Propose use │  │  Request     │  │  Submit an   │  │  Submit│  │
│  │  cases for   │  │  data and    │  │  intake to   │  │  a req │  │
│  │  generative  │  │  insights    │  │  automate    │  │  to our│  │
│  │  AI...       │  │  to manage   │  │  your ops... │  │  team  │  │
│  │              │  │  your ops... │  │              │  │        │  │
│  │  ━━━━━━━━━━  │  │  ━━━━━━━━━━  │  │  ━━━━━━━━━━  │  │  ━━━━  │  │
│  │  (gold bar)  │  │  (disabled)  │  │  (disabled)  │  │ (dis.) │  │
│  │  ENABLED     │  │  DISABLED    │  │  DISABLED    │  │ DISABL │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  └────────┘  │
│                                                                      │
│  FOOTER                                                              │
│  © 2026 Company Name. All rights reserved.                          │
└──────────────────────────────────────────────────────────────────────┘
```

### Functional Requirements

#### IC-1: Intake Card Grid

The grid displays one card per registered intake, sourced from the backend via `GET /api/configs`.

Each card shows:
- **Icon**: A visual icon representing the intake category. For MVP, use a default icon per intake or allow the config to specify one from a predefined set (e.g., `sparkles`, `chart-bar`, `cog`, `headphones`).
- **Intake Name**: The product display name from the config (e.g., "Submit a Gen AI Idea").
- **Description**: A brief 1-2 sentence description of the intake purpose.
- **Status indicator**: A colored bottom bar — gold/accent for enabled intakes, gray for disabled/coming-soon intakes.
- **Question count badge** (optional): Small badge showing "8 questions" or similar, so users know the scope before starting.

Cards are rendered in a responsive grid: 4 columns on desktop (≥1200px), 3 on tablet (≥768px), 2 on small tablet (≥480px), 1 on mobile.

#### IC-2: Card Interaction

- **Enabled cards**: Clickable. On click, create a new session via `POST /api/sessions` with the intake ID, then navigate to `/intake/{session_id}`.
- **Disabled cards**: Not clickable. Display with reduced opacity (0.5-0.6) and a "Coming Soon" badge overlay. Cursor changes to `not-allowed`. No hover effect.
- **Hover effect (enabled only)**: Subtle shadow elevation and slight scale transform (1.02) to indicate interactivity.
- **Loading state**: After clicking an enabled card, show a brief loading spinner on the card while the session is being created.

#### IC-3: Search / Filter

A search input field sits above the card grid, centered, with a search icon and placeholder text "Search intakes...".

- Filters the grid in real time as the user types (client-side filtering — no API call).
- Matches against intake name and description (case-insensitive, substring match).
- If no intakes match the search, show an empty state: "No intakes match your search."
- Clearing the search restores the full grid.
- The search box has a clear button (×) when text is present.
- Disabled cards are included in search results (they may be relevant to show users what's planned).

#### IC-4: Demo Grid Setup

For the initial demo, the grid contains 4-6 cards:

| Card | Name | Description | Enabled | Icon |
|------|------|-------------|---------|------|
| 1 | Submit a Gen AI Idea | Propose use cases for generative AI to enhance operations & customer experience | **Yes** | sparkles |
| 2 | Request Analytics Support | Request data and insights to manage your operations | No | chart-bar |
| 3 | Automation Intake | Submit an intake to automate your operations and processes | No | cog |
| 4 | Request Support | Submit a request to our support team | No | headphones |

Card 1 is connected to a real backend config (`genai_idea_intake.yaml`). Cards 2-4 are disabled placeholders that demonstrate the grid at scale.

The disabled cards can be hardcoded on the frontend for the demo, or the backend can return them as configs with an `enabled: false` flag. The recommended approach is the backend returns all configs including disabled ones, so the catalog is always driven by the API.

#### IC-5: Hero Section

The hero section sits above the card grid with a full-width background image and overlaid text. It contains:
- Main heading (large): "GenAI, Automation, and Data Analytics Intake Management"
- Welcome line: "Welcome, {User Name}!" (for MVP, "Welcome, User!" or pull from auth context when available)
- Subtitle: "How can we help you today?"

Visual style matches the legacy screenshot: forest/nature background image with dark overlay for text readability, white text.

#### IC-6: Header & Footer

- **Header**: Brand bar at top — company logo (left), application title "Welcome to the AI Intake Assistant" (center-left). Red/brand-colored background.
- **Footer**: Simple centered text — "© 2026 Company Name. All rights reserved." Light gray background.

Both are consistent across all pages.

---

## Page 2: Conversational Intake Page

### Purpose

The intake page is where the user completes the intake through a conversational chat interface. It loads the configuration for the selected intake and guides the user through questions one at a time via the backend agent system.

### Layout

```
┌──────────────────────────────────────────────────────────────────────┐
│  HEADER BAR (same as landing page)                                   │
│  Logo  |  "Welcome to the AI Intake Assistant"                       │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  INTAKE TITLE + SUBTITLE                                             │
│  "Submit Your GenAI Idea"                                            │
│  "Let's work together to develop your generative AI use case"        │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  STEP INDICATOR (horizontal stepper)                                 │
│  ① Introduction  ──  ② Business Case  ──  ③ Technical  ──  ④ ...    │
│     (active)            (upcoming)          (upcoming)               │
│                                                                      │
│  PROGRESS BAR                                                        │
│  Step 2 of 5  ████████░░░░░░░░░░░░░░  Business Case                │
│                                                                      │
├──────────────────────────┬───────────────────────────────────────────┤
│                          │                                           │
│  MAIN CHAT AREA          │  SIDEBAR                                  │
│  (left, ~65-70% width)   │  (right, ~30-35% width)                  │
│                          │                                           │
│  ┌─ Step context ──────┐ │  ┌─ Overall Progress ──────┐             │
│  │ Step 2 of 5:        │ │  │                          │             │
│  │ Business Case       │ │  │    ┌──────────┐          │             │
│  │ We'll explore the   │ │  │    │   25%    │          │             │
│  │ business value...   │ │  │    │ Complete │          │             │
│  └─────────────────────┘ │  │    └──────────┘          │             │
│                          │  │                          │             │
│  ┌─ AI ASSISTANT ──────┐ │  └──────────────────────────┘             │
│  │ 02:34 PM            │ │                                           │
│  │                     │ │  ┌─ Need Help? ────────────┐             │
│  │ Great! Now let me   │ │  │ Our AI assistant is     │             │
│  │ ask about the       │ │  │ here to guide you       │             │
│  │ business value...   │ │  │ through each step.      │             │
│  └─────────────────────┘ │  │                          │             │
│                          │  │ • Answer at your pace   │             │
│  ┌─ USER ──────────────┐ │  │ • Say "I don't know"   │             │
│  │ 02:35 PM            │ │  │   for help             │             │
│  │                     │ │  │ • Skip optional Qs     │             │
│  │ We want to reduce   │ │  │ • Progress is saved    │             │
│  │ manual review time  │ │  │   automatically         │             │
│  │ for compliance...   │ │  └──────────────────────────┘             │
│  └─────────────────────┘ │                                           │
│                          │                                           │
│  ┌─ AI ASSISTANT ──────┐ │                                           │
│  │ [typing indicator]  │ │                                           │
│  └─────────────────────┘ │                                           │
│                          │                                           │
│  ┌─ DROPDOWN CONTROL ──┐ │                                           │
│  │ [Web App] [iOS]     │ │                                           │
│  │ [Android] [API]     │ │                                           │
│  └─────────────────────┘ │                                           │
│                          │                                           │
├──────────────────────────┴───────────────────────────────────────────┤
│                                                                      │
│  CHAT INPUT                                                          │
│  ┌──────────────────────────────────────────────────────────── ▶ ┐  │
│  │  Type your response here...                                    │  │
│  └────────────────────────────────────────────────────────────────┘  │
│  Press Enter to send, Shift+Enter for new line                      │
│                                                                      │
├──────────────────────────────────────────────────────────────────────┤
│  FOOTER                                                              │
└──────────────────────────────────────────────────────────────────────┘
```

### Functional Requirements

#### CI-1: Page Initialization

When the user navigates to `/intake/{session_id}`:
1. Fetch session status via `GET /api/sessions/{session_id}/status`.
2. Retrieve the intake title, subtitle, total questions, and current progress.
3. Send an empty or greeting message to `POST /api/chat/{session_id}` to trigger the first agent response (the welcome message + first question).
4. If the session is not found (invalid ID), redirect to the landing page with an error toast.

The page title and subtitle come from the config metadata returned by the session status endpoint. The frontend does not read YAML or config files — all config-derived information is served by the backend API.

#### CI-2: Intake Title & Subtitle

Displayed at the top of the page, below the header bar:
- **Title** (large, bold): The intake display name (e.g., "Submit Your GenAI Idea").
- **Subtitle** (smaller, muted): A brief description (e.g., "Let's work together to develop your generative AI use case").

Both are returned by the backend in the session/config response. The frontend renders them as-is.

#### CI-3: Step Indicator (Horizontal Stepper)

A horizontal stepper shows the high-level sections/phases of the intake. This is a visual grouping of questions into logical steps — not individual questions.

- Each step has a **number circle** and **label** (e.g., "1 Introduction", "2 Business Case").
- Steps are connected by horizontal lines.
- **Active step**: Colored circle (brand red), bold label.
- **Completed steps**: Checkmark in circle, muted label.
- **Upcoming steps**: Gray circle, muted label.

Step groupings come from the backend. The YAML config supports an optional `steps` section that groups questions into named phases. If no steps are defined, the stepper is hidden and only the progress bar is shown.

#### CI-4: Progress Bar

Below the stepper, a linear progress bar shows fine-grained question progress:
- Left label: "Step N of M" (current step number / total steps).
- Right label: Step name (e.g., "Business Case").
- Filled portion: Proportional to `questions_answered / total_questions` from the `progress` SSE event.
- Color: Brand red fill, gray track.

#### CI-5: Step Context Banner

At the top of the chat area, a small banner with a colored left border (red accent) shows the current step:
- **Bold**: "Step 2 of 5: Business Case"
- **Description**: "We'll explore the business value and impact of your idea."

This updates as the user progresses through steps. The step context comes from the backend (either via the session status or a dedicated SSE event).

#### CI-6: Chat Message Area

The central chat area where the conversation happens. This is the core interaction surface.

- **Scrollable container**: Messages are displayed in chronological order, newest at the bottom. Auto-scrolls to the latest message.
- **Message bubbles**: Each message has a role label ("AI ASSISTANT" or "USER"), timestamp, and content.
- **Assistant messages**: Left-aligned, light background (white or light gray), rounded corners.
- **User messages**: Right-aligned or left-aligned with a different background shade to distinguish from assistant. (The legacy design uses left-aligned for both with role labels — follow that pattern for consistency.)
- **Streaming**: Assistant messages appear character by character as SSE `message` events arrive, providing a real-time typing effect.
- **Typing indicator**: While the assistant is generating a response (`isStreaming === true`), show an animated typing indicator (three bouncing dots) with the "AI ASSISTANT" label.

#### CI-7: Inline UI Controls

When the backend sends a `ui_control` SSE event, the frontend renders an interactive control inline in the chat, below the assistant's question message.

**Dropdown questions**: Render as a set of clickable pill/button options. One selection allowed. On click, the selection is sent as a chat message and the options become disabled (showing the selected one highlighted).

**Multi-select questions**: Render as toggleable chip/tag options. Multiple selections allowed. Include a "Submit" button to confirm the selection. On submit, the selected values are sent as a chat message.

After the user makes a selection, the UI control becomes read-only (not interactive) to prevent re-selection.

#### CI-8: Sidebar — Overall Progress

A right sidebar (hidden on mobile, collapsible) shows:
- **Circular progress indicator**: A donut/ring chart showing overall completion percentage. Large percentage number in the center, "Complete" label below.
- Updated from `progress` SSE events.

#### CI-9: Sidebar — Help Panel

Below the progress ring, a static help panel:
- **Heading**: "Need Help?"
- **Body**: "Our AI assistant is here to guide you through each step."
- **Tips** (bulleted):
  - "Answer questions at your own pace"
  - "Say 'I don't know' and the assistant will help"
  - "Skip optional questions when prompted"
  - "Your progress is automatically saved"

#### CI-10: Chat Input

A text input area at the bottom of the page, full-width:
- Placeholder: "Type your response here..."
- Send button (arrow icon) on the right.
- **Enter** to send, **Shift+Enter** for new line.
- Disabled while `isStreaming === true` (prevents sending while agent is responding).
- Footer hint below input: "Press Enter to send, Shift+Enter for new line"
- Auto-focus on page load.

#### CI-11: Submission Success State

When the backend sends a `submission_result` SSE event with `status: "submitted"`:
- Display a success card in the chat area with:
  - Green checkmark icon
  - "Your intake has been submitted!"
  - Ticket ID as a clickable link (opens the ticket in the platform in a new tab)
  - "Thank you for your submission. You can close this page."
- Hide the chat input (no more messages needed).
- Update the progress ring to 100%.
- Optionally show a "Back to Home" button that navigates to the landing page.

#### CI-12: Duplicate Detection (MVP2)

When the backend sends a `duplicate_candidates` SSE event:
- Render `DuplicateCandidateCard` components in the chat area (see MVP2 doc for card layout).
- Render action buttons: "This is a duplicate — I'll collaborate", "Not a duplicate — proceed", "Tell me more".
- On action click, send the action value as a chat message.

#### CI-13: Error Handling

- **SSE connection failure**: Show a toast/banner — "Connection lost. Retrying..." with automatic retry (exponential backoff, max 3 attempts).
- **Session not found**: Redirect to landing page with error message.
- **Submission error**: Show error message inline in chat with a "Retry" button.
- **Backend unavailable**: Full-page error state with "Backend is unavailable. Please try again later."

#### CI-14: Responsive Behavior

- **Desktop (≥1200px)**: Full layout with sidebar visible.
- **Tablet (768-1199px)**: Sidebar collapses to a toggleable drawer. Stepper shows abbreviated labels.
- **Mobile (<768px)**: Sidebar hidden (accessible via hamburger menu). Stepper replaced by a simple "Step 2 of 5" text. Chat area takes full width.

#### CI-15: Navigation

- **Back button**: In the header or as a breadcrumb, allows returning to the landing page. Show a confirmation dialog: "You have an intake in progress. Are you sure you want to leave? Your progress is saved."
- **Browser back**: Same confirmation dialog.
- **URL structure**: `/` for landing page, `/intake/{session_id}` for intake page.

---

## Configuration Loading Strategy

### How It Works

The frontend never reads configuration files. All configuration is loaded by the backend and exposed through the API. Here is the flow:

```
USER clicks card on landing page
         │
         ▼
Frontend calls  ────────────►  Backend: POST /api/sessions
  { product: "genai_idea" }              │
                                         ▼
                              Backend loads config for "genai_idea"
                              (from filesystem or database)
                                         │
                                         ▼
                              Backend creates ADK session
                              with config loaded into state
                                         │
                                         ▼
Frontend receives  ◄────────  { session_id: "sess-abc-123",
                                product: "Submit a Gen AI Idea",
                                total_questions: 12 }
         │
         ▼
Frontend navigates to /intake/sess-abc-123
         │
         ▼
Frontend calls  ────────────►  Backend: POST /api/chat/sess-abc-123
  { message: "", user_id }     Agent reads config from session state
                               and begins the intake conversation
```

The frontend only knows:
- The intake ID (from `GET /api/configs`)
- The display metadata (name, description, question count)
- The session ID (from `POST /api/sessions`)

It does not know about YAML files, Pydantic models, or how configs are stored.

### Backend Config Storage: MVP vs Production

#### MVP — Local Filesystem (YAML Files)

For MVP and demo purposes, configs live as YAML files in the backend project directory:

```
backend/app/configs/
├── genai_idea_intake.yaml       # enabled — real config
├── analytics_support.yaml       # can exist but marked enabled: false
├── automation_intake.yaml       # can exist but marked enabled: false
└── request_support.yaml         # can exist but marked enabled: false
```

The backend scans this directory on startup, validates each file, and serves the catalog via `GET /api/configs`. This approach is simple, requires no infrastructure, and is easy to demo.

Pros:
- Zero infrastructure — just files on disk.
- Easy to edit — YAML is human-readable, version-controllable.
- Fast to demo — drop in a new file and restart.

Cons:
- Requires backend restart to pick up new configs (or a hot-reload mechanism).
- No access control — anyone with filesystem access can edit.
- Doesn't scale beyond a single backend instance.

#### Production — MongoDB

For production with many intakes, multiple environments, and teams managing their own configs, MongoDB is the right storage layer. Here's why and how:

**Why MongoDB over filesystem:**
- **Dynamic catalog**: New intakes can be added without redeploying the backend. An admin UI or API can create/edit configs stored as documents.
- **Multi-instance**: Multiple backend instances read from the same database — no filesystem sync needed.
- **Metadata and access control**: Each config document can include metadata (owner, team, created date, enabled/disabled status) alongside the intake definition.
- **Versioning**: Store config versions. Roll back to a previous version if an edit breaks something.
- **Audit trail**: Track who changed what and when.

**MongoDB document structure:**

```json
{
  "_id": "genai_idea_intake",
  "product": "Submit a Gen AI Idea",
  "description": "Propose use cases for generative AI to enhance operations & customer experience",
  "icon": "sparkles",
  "enabled": true,
  "version": 3,
  "created_by": "admin@company.com",
  "created_at": "2026-01-15T10:00:00Z",
  "updated_at": "2026-02-01T14:30:00Z",

  "platform": {
    "type": "jira",
    "config": {
      "project_key": "GENAI",
      "issue_type": "Epic",
      "base_url": "https://company.atlassian.net"
    }
  },

  "steps": [
    { "id": "intro", "name": "Introduction", "question_ids": ["q1"] },
    { "id": "business", "name": "Business Case", "question_ids": ["q2", "q3"] },
    { "id": "technical", "name": "Technical Details", "question_ids": ["q4", "q5", "q6"] },
    { "id": "feasibility", "name": "Feasibility", "question_ids": ["q7"] },
    { "id": "risk", "name": "Risk Assessment", "question_ids": ["q8"] }
  ],

  "questions": [
    {
      "id": "q1",
      "text": "Could you briefly describe your GenAI idea in 2-3 sentences?",
      "type": "text",
      "required": true,
      "platform_field": "summary",
      "criteria": {
        "min_length": 20,
        "guideline": "Provide a concise description of the GenAI use case."
      }
    }
  ],

  "field_aggregation": { },

  "duplicate_detection": {
    "enabled": true,
    "target_issue_types": ["Epic"],
    "lookback_days": 180,
    "confidence_threshold": 0.75,
    "semantic_search": true
  }
}
```

**Backend loading strategy with MongoDB:**

```python
# app/services/config_service.py
from motor.motor_asyncio import AsyncIOMotorClient

class ConfigService:
    def __init__(self, mongo_uri: str, db_name: str = "intake_system"):
        self.client = AsyncIOMotorClient(mongo_uri)
        self.db = self.client[db_name]
        self.configs = self.db["intake_configs"]

    async def list_configs(self, include_disabled: bool = True) -> list[dict]:
        """Returns catalog of all configs for the landing page."""
        query = {} if include_disabled else {"enabled": True}
        cursor = self.configs.find(query, {
            "_id": 1, "product": 1, "description": 1, "icon": 1,
            "enabled": 1, "questions": {"$size": "$questions"},
        })
        return await cursor.to_list(length=100)

    async def get_config(self, config_id: str) -> dict | None:
        """Loads a full config for session creation."""
        return await self.configs.find_one({"_id": config_id})
```

**Environment variable:**
```env
# Production
MONGO_URI=mongodb://localhost:27017
MONGO_DB=intake_system
```

#### Recommended Progression

| Phase | Config Storage | Reason |
|-------|---------------|--------|
| MVP / Demo | YAML files on filesystem | Zero infrastructure, fast to iterate |
| Pilot (multi-team) | MongoDB | Dynamic catalog, no redeploy for new intakes |
| Production | MongoDB + admin API | Full CRUD, versioning, access control |

#### Abstraction Layer

To support both storage backends without changing agent code, the backend uses a `ConfigService` interface:

```python
# app/services/config_service.py
from abc import ABC, abstractmethod

class ConfigService(ABC):
    @abstractmethod
    async def list_configs(self) -> list[dict]:
        """Return catalog entries for the landing page."""
        ...

    @abstractmethod
    async def get_config(self, config_id: str) -> dict | None:
        """Return full config for session creation."""
        ...

class FileConfigService(ConfigService):
    """Loads from YAML files. Used in MVP."""
    def __init__(self, config_dir: str = "app/configs"):
        self.config_dir = config_dir

    async def list_configs(self) -> list[dict]:
        # Scan directory, parse YAML, return catalog entries
        ...

    async def get_config(self, config_id: str) -> dict | None:
        # Load specific YAML file
        ...

class MongoConfigService(ConfigService):
    """Loads from MongoDB. Used in production."""
    def __init__(self, mongo_uri: str, db_name: str):
        ...
```

The backend selects the service at startup based on environment:

```python
# app/main.py
import os

if os.environ.get("MONGO_URI"):
    config_service = MongoConfigService(os.environ["MONGO_URI"], os.environ.get("MONGO_DB", "intake_system"))
else:
    config_service = FileConfigService("app/configs")
```

The frontend does not know or care which storage backend is in use. It calls `GET /api/configs` and gets the same response structure either way.

---

## Updated API Contract (Catalog Additions)

### `GET /api/configs`

Extended to include display metadata needed by the landing page cards.

**Response:**
```json
{
  "configs": [
    {
      "id": "genai_idea_intake",
      "product": "Submit a Gen AI Idea",
      "description": "Propose use cases for generative AI to enhance operations & customer experience",
      "icon": "sparkles",
      "enabled": true,
      "question_count": 8,
      "required_count": 6,
      "optional_count": 2,
      "steps": [
        { "id": "intro", "name": "Introduction" },
        { "id": "business", "name": "Business Case" },
        { "id": "technical", "name": "Technical Details" },
        { "id": "feasibility", "name": "Feasibility" },
        { "id": "risk", "name": "Risk Assessment" }
      ]
    },
    {
      "id": "analytics_support",
      "product": "Request Analytics Support",
      "description": "Request data and insights to manage your operations",
      "icon": "chart-bar",
      "enabled": false,
      "question_count": 0,
      "required_count": 0,
      "optional_count": 0,
      "steps": []
    }
  ]
}
```

### `GET /api/sessions/{session_id}/status`

Extended to include step information for the stepper component.

**Response:**
```json
{
  "session_id": "sess-abc-123",
  "product": "Submit a Gen AI Idea",
  "description": "Let's work together to develop your generative AI use case",
  "current_question_index": 3,
  "total_questions": 8,
  "questions_answered": 3,
  "questions_remaining": 5,
  "status": "in_progress",
  "current_step": {
    "index": 1,
    "id": "business",
    "name": "Business Case"
  },
  "steps": [
    { "id": "intro", "name": "Introduction", "status": "completed" },
    { "id": "business", "name": "Business Case", "status": "active" },
    { "id": "technical", "name": "Technical Details", "status": "upcoming" },
    { "id": "feasibility", "name": "Feasibility", "status": "upcoming" },
    { "id": "risk", "name": "Risk Assessment", "status": "upcoming" }
  ],
  "ticket_id": null,
  "ticket_url": null
}
```

### New SSE Event: `step_change`

Emitted when the user progresses to a new step (not every question — only step transitions).

```json
{
  "type": "step_change",
  "step_index": 2,
  "step_id": "technical",
  "step_name": "Technical Details",
  "step_description": "Let's dive into the technical requirements and architecture."
}
```

---

## YAML Config Extensions (Steps)

The `steps` section is optional. If present, questions are grouped into named phases for the stepper UI. If absent, the stepper is hidden.

```yaml
product: "Submit a Gen AI Idea"
description: "Propose use cases for generative AI to enhance operations & customer experience"
icon: "sparkles"

# ============================================================
# STEPS (optional)
# ============================================================
# Group questions into logical phases for the UI stepper.
# Each step has a name and a list of question IDs.
# If this section is omitted, the stepper is hidden and
# only the progress bar is shown.
# ============================================================
steps:
  - id: "intro"
    name: "Introduction"
    description: "We'll start with a brief introduction and understand the basics of your GenAI idea."
    question_ids: ["q1"]

  - id: "business"
    name: "Business Case"
    description: "We'll explore the business value and impact of your idea."
    question_ids: ["q2", "q3"]

  - id: "technical"
    name: "Technical Details"
    description: "Let's dive into the technical requirements and architecture."
    question_ids: ["q4", "q5", "q6"]

  - id: "feasibility"
    name: "Feasibility"
    description: "We'll assess the feasibility and resource requirements."
    question_ids: ["q7"]

  - id: "risk"
    name: "Risk Assessment"
    description: "Finally, we'll identify potential risks and mitigations."
    question_ids: ["q8"]

platform:
  type: "jira"
  config:
    project_key: "GENAI"
    issue_type: "Epic"
    base_url: "https://company.atlassian.net"

questions:
  # ... questions as before ...
```

---

## Frontend Project Structure (Updated)

```
frontend/
├── src/
│   ├── App.tsx                          # Root component, React Router setup
│   ├── pages/
│   │   ├── CatalogPage.tsx              # Landing page — intake card grid
│   │   └── IntakePage.tsx               # Conversational intake page
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Header.tsx               # Brand header bar
│   │   │   ├── Footer.tsx               # Footer
│   │   │   └── PageLayout.tsx           # Wrapper with header + footer
│   │   ├── catalog/
│   │   │   ├── HeroSection.tsx          # Hero banner with background image
│   │   │   ├── SearchBar.tsx            # Search/filter input
│   │   │   ├── IntakeCard.tsx           # Single intake card (enabled/disabled)
│   │   │   └── IntakeCardGrid.tsx       # Responsive grid of IntakeCards
│   │   ├── intake/
│   │   │   ├── StepIndicator.tsx        # Horizontal stepper
│   │   │   ├── ProgressBar.tsx          # Linear progress bar
│   │   │   ├── StepContextBanner.tsx    # Current step info banner
│   │   │   ├── ChatWindow.tsx           # Main chat container
│   │   │   ├── MessageBubble.tsx        # Individual message display
│   │   │   ├── ChatInput.tsx            # Text input + send button
│   │   │   ├── DropdownSelect.tsx       # Inline dropdown for choices
│   │   │   ├── MultiSelect.tsx          # Inline multi-select chips
│   │   │   ├── TypingIndicator.tsx      # Agent thinking animation
│   │   │   ├── SubmissionSuccess.tsx    # Success card with ticket link
│   │   │   └── Sidebar.tsx             # Progress ring + help panel
│   │   └── duplicate/                   # MVP2
│   │       ├── DuplicateCandidateCard.tsx
│   │       ├── DuplicateCandidateList.tsx
│   │       └── DuplicateActionButtons.tsx
│   ├── hooks/
│   │   ├── useChat.ts                   # SSE connection, message state
│   │   └── useIntakeCatalog.ts          # Fetch + filter intake configs
│   ├── services/
│   │   └── api.ts                       # REST API client
│   ├── stores/
│   │   └── chatStore.ts                 # Zustand store
│   └── types/
│       └── index.ts                     # TypeScript interfaces
├── public/
│   └── images/
│       └── hero-bg.jpg                  # Hero section background image
├── package.json
├── tsconfig.json
├── tailwind.config.js
└── vite.config.ts
```

---

## Frontend Routes

```typescript
// src/App.tsx
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { CatalogPage } from './pages/CatalogPage';
import { IntakePage } from './pages/IntakePage';
import { PageLayout } from './components/layout/PageLayout';

export default function App() {
  return (
    <BrowserRouter>
      <PageLayout>
        <Routes>
          <Route path="/" element={<CatalogPage />} />
          <Route path="/intake/:sessionId" element={<IntakePage />} />
        </Routes>
      </PageLayout>
    </BrowserRouter>
  );
}
```

---

## Key Component Implementations

### IntakeCard

```typescript
// src/components/catalog/IntakeCard.tsx
interface IntakeCardProps {
  id: string;
  product: string;
  description: string;
  icon: string;
  enabled: boolean;
  questionCount: number;
  onSelect: (id: string) => void;
}

// Renders:
// - Icon from predefined icon map (lucide-react)
// - Product name (bold)
// - Description (muted, 2-3 lines max with line-clamp)
// - Bottom accent bar: gold if enabled, gray if disabled
// - "Coming Soon" badge overlay if disabled
// - Question count badge (e.g., "8 questions")
// - Opacity 0.5 + cursor:not-allowed if disabled
// - Hover: shadow-lg + scale(1.02) if enabled
// - Click: calls onSelect(id) if enabled
```

### SearchBar

```typescript
// src/components/catalog/SearchBar.tsx
interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
}

// Renders:
// - Search icon (left)
// - Text input with placeholder "Search intakes..."
// - Clear button (×) when value is non-empty
// - Rounded, subtle border, centered above grid
// - Max width ~600px, horizontally centered
```

### useIntakeCatalog Hook

```typescript
// src/hooks/useIntakeCatalog.ts
export function useIntakeCatalog() {
  const [configs, setConfigs] = useState<IntakeConfigSummary[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    getConfigs().then(setConfigs).finally(() => setIsLoading(false));
  }, []);

  const filtered = useMemo(() => {
    if (!searchQuery.trim()) return configs;
    const q = searchQuery.toLowerCase();
    return configs.filter(c =>
      c.product.toLowerCase().includes(q) ||
      c.description.toLowerCase().includes(q)
    );
  }, [configs, searchQuery]);

  return { configs: filtered, searchQuery, setSearchQuery, isLoading };
}
```

---

## Visual Design Notes

### Color Palette (Inspired by Legacy)

| Element | Color | Usage |
|---------|-------|-------|
| Header bar | Brand red (#CC0000 or similar) | Top navigation bar |
| Hero text | White (#FFFFFF) | Overlaid on dark hero image |
| Card accent bar (enabled) | Gold/amber (#D4A843 or #F5A623) | Bottom bar of active cards |
| Card accent bar (disabled) | Medium gray (#CCCCCC) | Bottom bar of disabled cards |
| Progress bar fill | Brand red (#CC0000) | Step progress, circular progress |
| Assistant message bg | Light gray (#F7F7F7) | Chat message background |
| User message bg | White (#FFFFFF) | Chat message background |
| Primary button | Brand red | Send button, action buttons |
| Step indicator (active) | Brand red | Active step circle |
| Step indicator (complete) | Green (#28A745) or brand red with check | Completed step |
| Step indicator (upcoming) | Light gray (#E0E0E0) | Upcoming step circle |

### Typography

- **Headings**: System font stack or company brand font (e.g., Wells Fargo Sans). Bold weight.
- **Body**: 14-16px, regular weight, good line height (1.5) for readability.
- **Chat messages**: 14-15px, slightly tighter line height. Monospace or code-like styling not needed.
- **Timestamps**: 12px, muted gray.

### Iconography

Use Lucide React icons for consistency. Predefined icon map for intake cards:

```typescript
const ICON_MAP: Record<string, LucideIcon> = {
  'sparkles': Sparkles,       // Gen AI
  'chart-bar': BarChart3,     // Analytics
  'cog': Settings,            // Automation
  'headphones': Headphones,   // Support
  'code': Code,               // Engineering
  'shield': Shield,           // Security
  'database': Database,       // Data
  'users': Users,             // HR / People
  'default': FileText,        // Fallback
};
```

---

## Accessibility Requirements

- All interactive elements are keyboard navigable (Tab, Enter, Escape).
- Cards are focusable with `role="button"` and `tabIndex={0}`.
- Disabled cards have `aria-disabled="true"` and descriptive `aria-label`.
- Search input has `aria-label="Search intakes"`.
- Chat messages use `role="log"` and `aria-live="polite"` for screen reader announcements of new messages.
- Progress bar uses `role="progressbar"` with `aria-valuenow`, `aria-valuemin`, `aria-valuemax`.
- Color contrast meets WCAG 2.1 AA standards (4.5:1 for text, 3:1 for large text).
- Focus indicators are visible on all interactive elements.
