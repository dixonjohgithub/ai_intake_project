# Task Summary: Submission Success & Error Handling

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 8.0 — Submission Success & Error Handling
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`

## What Was Built

Built the SubmissionSuccess component and integrated comprehensive error handling across the frontend. Added SSE connection retry with exponential backoff, session not found detection with redirect, inline retryable error display with a Retry button, backend unavailable detection for network failures, and navigation guards to prevent accidental data loss. Updated ChatWindow to display the success card and hide the input after submission. Wrote 13 new unit tests covering submission success, error display, and retry behavior.

## Key Decisions

- **Decision:** SSE connection retries use a `performStreamRequest` helper extracted from `sendMessage`
  - **Why:** The retry loop needs to re-attempt the fetch+stream without re-adding the user message to the store. Extracting the network call into a separate function keeps the retry logic clean and the user message is only added once.
  - **Alternatives considered:** Passing a skip flag through the entire sendMessage chain — more convoluted.

- **Decision:** HTTP errors (4xx/5xx) break out of the retry loop immediately, only network errors retry
  - **Why:** An HTTP error like 500 is a server-side issue unlikely to resolve in 1-4 seconds. Network errors (TypeError: Failed to fetch) are transient and retrying makes sense. Retrying server errors would add unnecessary load.
  - **Alternatives considered:** Retrying all errors — would create unnecessary retry delay for clear server failures.

- **Decision:** Navigation state (`location.state.error`) is used to pass error messages from IntakePage to CatalogPage on 404 redirect
  - **Why:** React Router's state object is the standard way to pass ephemeral messages across navigations. It doesn't persist on refresh (cleared immediately in useEffect) and doesn't require a global store.
  - **Alternatives considered:** A toast notification system — beyond MVP1 scope. Query parameters — visible in URL and would need cleanup.

- **Decision:** `sendMessage` accepts an `options.skipAddMessage` flag for retry
  - **Why:** When the user clicks Retry on a retryable error, the last message is already in the chat. Re-sending should not duplicate it. The flag lets IntakePage's `handleRetry` re-send without adding a duplicate message bubble.
  - **Alternatives considered:** A separate `retryLastMessage` function — would duplicate the sendMessage logic.

- **Decision:** The Zustand store tracks `errorRetryable` and `lastUserMessage` as separate state fields
  - **Why:** The `errorRetryable` flag tells ChatWindow whether to show the Retry button. `lastUserMessage` lets IntakePage re-send without needing to track it locally. Both are cleared on reset.
  - **Alternatives considered:** Embedding retry info in the error string — fragile and not type-safe.

## Key Insights

- The `setError(null)` on success path needed careful handling: on the first attempt (no retry), the error should NOT be cleared because SSE error events during the stream (e.g., agent errors) should persist. Only the "Connection lost. Retrying..." message should be cleared on successful retry.
- The existing useChat tests for `fetch` failure needed updating because the retry loop with real `setTimeout` delays caused 5s test timeouts. Using `vi.useFakeTimers()` and advancing through the delays solved this cleanly.
- React Router v6's `useBlocker` hook requires a callback that returns a boolean. The blocker object has `state`, `reset()`, and `proceed()` methods for building a custom confirmation dialog.
- The `window.onbeforeunload` handler only needs to call `e.preventDefault()` — modern browsers no longer support custom messages and show their own dialog.

## Key Outcomes

- SubmissionSuccess component with green checkmark, ticket link, thank-you text, and Back to Home button
- ChatWindow shows SubmissionSuccess and hides ChatInput when submission is complete
- SSE retry with exponential backoff (1s, 2s, 4s) — max 3 retries for network failures only
- Session not found (404) redirects to CatalogPage with error banner
- Inline retryable error display with Retry button in ChatWindow
- Backend unavailable detection for network errors in both CatalogPage and IntakePage
- Navigation guards: `beforeunload` for browser chrome, React Router `useBlocker` for in-app navigation
- 13 new unit tests (144 total across all tasks)

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `frontend/src/components/intake/SubmissionSuccess.tsx` | Created | Success card with checkmark, ticket link, and back button |
| `frontend/src/components/intake/ChatWindow.tsx` | Modified | Added SubmissionSuccess rendering, ChatInput hiding, inline error display |
| `frontend/src/hooks/useChat.ts` | Modified | Added retry with exponential backoff, performStreamRequest helper, skipAddMessage option |
| `frontend/src/stores/chatStore.ts` | Modified | Added errorRetryable, lastUserMessage fields; updated setError signature |
| `frontend/src/pages/IntakePage.tsx` | Modified | Added 404 redirect, handleRetry, navigation guards (beforeunload + useBlocker) |
| `frontend/src/pages/CatalogPage.tsx` | Modified | Added navigation state error display, backend unavailable detection |
| `frontend/src/components/intake/SubmissionSuccess.test.tsx` | Created | 5 tests for SubmissionSuccess |
| `frontend/src/components/intake/ErrorHandling.test.tsx` | Created | 8 tests for error display and submission in ChatWindow |
| `frontend/src/hooks/useChat.test.ts` | Modified | Updated 2 tests for retry behavior (fake timers), test names updated |

## Dependencies and Impact

- No new dependencies added. Uses existing React Router (`useBlocker`, `useLocation`, navigation state) and Lucide React (`CheckCircle2`, `AlertCircle`).
- All 144 tests pass (131 prior + 13 new).
- The ChatWindow component now accepts 3 additional props: `submissionResult`, `error`/`errorRetryable`, and `onRetry`.
- The `sendMessage` function now accepts an optional second parameter `options` with `skipAddMessage`.
- The `setError` store action now accepts an optional second parameter `retryable`.

## Open Issues or TODOs

- CatalogPage still uses `alert()` for session creation errors — marked as TODO for a proper toast component.
- The navigation state error banner on CatalogPage is a simple inline alert. Could be upgraded to a toast notification system in a future task.
- The retry mechanism retries the entire HTTP request. If the backend partially processed the request before disconnection, this could lead to duplicate processing. The backend should be idempotent for chat requests.
- The `beforeunload` dialog text is browser-controlled and cannot be customized in modern browsers.
