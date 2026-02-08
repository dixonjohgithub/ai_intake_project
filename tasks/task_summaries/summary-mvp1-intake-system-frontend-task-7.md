# Task Summary: Progress Tracking & Sidebar

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 7.0 — Progress Tracking & Sidebar
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`

## What Was Built

Built the four progress tracking components (StepIndicator, ProgressBar, StepContextBanner, Sidebar) and the full IntakePage that assembles the entire conversational intake experience. The IntakePage loads session status on mount, initializes the chat store with progress data, sends a greeting message to trigger the agent, and renders the chat window alongside the sidebar with progress ring and help tips. Wrote 22 unit tests covering all four progress/sidebar components.

## Key Decisions

- **Decision:** StepIndicator is hidden on mobile (`hidden md:flex`) while ProgressBar provides step info at all breakpoints
  - **Why:** The horizontal stepper doesn't fit well on narrow screens. The ProgressBar shows "Step X of Y" text and a fill bar that works at any width, so mobile users still see their progress.
  - **Alternatives considered:** A vertical stepper on mobile — too much vertical space for what's essentially supplementary navigation.

- **Decision:** Sidebar is hidden below `lg` breakpoint (`hidden lg:block`)
  - **Why:** On tablet and mobile, the chat area needs the full width. The sidebar's progress ring and help tips are nice-to-have but not essential for completing the intake. The ProgressBar at the top provides the key progress information.
  - **Alternatives considered:** A collapsible drawer — adds complexity for minimal benefit in MVP1.

- **Decision:** SVG progress ring uses `stroke-dasharray` / `stroke-dashoffset` technique
  - **Why:** This is the standard approach for SVG circular progress indicators. It requires only two circles (track + fill) and simple math. No external library needed.
  - **Alternatives considered:** Using a CSS `conic-gradient` — less control over the gap/cap styling and not as cross-browser reliable for this use case.

- **Decision:** IntakePage sends "Hello" as the initial greeting message
  - **Why:** The backend agent needs an initial user message to trigger its first response (welcome message + first question). "Hello" is natural and appears in the chat history as the user's opening message.
  - **Alternatives considered:** An empty string — might confuse the agent. A hidden system message — would require special handling in the chat display.

- **Decision:** IntakePage resets the chat store on unmount
  - **Why:** Prevents stale messages from appearing if the user navigates back to a different session. The cleanup function in useEffect calls `reset()` to clear all store state.
  - **Alternatives considered:** Persisting messages across navigation — would require per-session state management which is beyond MVP1 scope.

## Key Insights

- The `rotate(-90 64 64)` transform on the progress ring's fill circle rotates the starting point from 3 o'clock (SVG default) to 12 o'clock, which is the expected visual starting position for a progress indicator.
- `RING_CIRCUMFERENCE` and the offset calculation are extracted as module-level constants to keep the render function clean and make the math explicit.
- The `cancelled` flag pattern in IntakePage's useEffect prevents state updates on unmount, same pattern used in useIntakeCatalog. This is especially important here because the effect sends a greeting message that triggers an async SSE stream.

## Key Outcomes

- StepIndicator with completed (green check), active (brand red), and upcoming (gray) states
- ProgressBar with step labels, question count, ARIA progressbar role, and brand red fill
- StepContextBanner with red left border accent, step number/name display
- Sidebar with SVG progress ring (percentage + "Complete" label) and 4 help tips
- IntakePage assembling all components with session loading, store initialization, and chat integration
- 22 new unit tests (131 total across all tasks)

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `frontend/src/components/intake/StepIndicator.tsx` | Created | Horizontal stepper with numbered circles and connecting lines |
| `frontend/src/components/intake/ProgressBar.tsx` | Created | Linear progress bar with ARIA attributes |
| `frontend/src/components/intake/StepContextBanner.tsx` | Created | Red-accented banner showing current step context |
| `frontend/src/components/intake/Sidebar.tsx` | Created | SVG progress ring and help tips panel |
| `frontend/src/pages/IntakePage.tsx` | Modified | Full implementation replacing placeholder |
| `frontend/src/components/intake/StepIndicator.test.tsx` | Created | 6 tests for StepIndicator |
| `frontend/src/components/intake/ProgressBar.test.tsx` | Created | 5 tests for ProgressBar |
| `frontend/src/components/intake/StepContextBanner.test.tsx` | Created | 4 tests for StepContextBanner |
| `frontend/src/components/intake/Sidebar.test.tsx` | Created | 7 tests for Sidebar |

## Dependencies and Impact

- No new dependencies added. Uses existing Lucide React (`Check`, `Loader2` icons).
- All 131 tests pass (109 prior + 22 new).
- The IntakePage is now the fully functional conversational intake page when accessing `/intake/:sessionId`.
- The full user flow is now in place: CatalogPage → card click → session creation → IntakePage.

## Open Issues or TODOs

- `DEFAULT_USER_ID` is hardcoded to `'user-default'` in IntakePage. Will be replaced when auth is implemented.
- The IntakePage doesn't yet handle submission success display or error recovery — those are covered in Task 8.0.
- The `StepContextBanner` doesn't receive `stepDescription` from the SSE events yet — the `step_change` event has a `step_description` field but the store's `currentStep` only stores `id` and `name`. This can be extended when the description is needed.
- The stepper step statuses are initialized from `getSessionStatus` but not updated in real-time from SSE events. Progress events update the answered/total counts, and step_change events update the current step name, but the step status array (completed/active/upcoming) comes only from the initial load.
