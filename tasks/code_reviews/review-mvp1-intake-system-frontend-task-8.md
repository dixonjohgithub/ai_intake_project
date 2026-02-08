# Code Review: Submission Success & Error Handling

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 8.0 — Submission Success & Error Handling
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-8.md`

## Code Structure Overview

```
Error Handling Architecture
  ├── SubmissionSuccess — success card (green check, ticket link, back button)
  ├── ChatWindow — inline error display + submission success rendering
  │     ├── Error alert with role="alert", AlertCircle icon
  │     ├── Retryable error → Retry button → onRetry callback
  │     ├── SubmissionSuccess card (when submissionResult present)
  │     └── ChatInput hidden after submission
  ├── useChat — retry with exponential backoff
  │     ├── performStreamRequest (extracted helper)
  │     ├── Retry loop: 0 → MAX_RETRIES (3)
  │     ├── Backoff: 1s, 2s, 4s (RETRY_DELAYS constant)
  │     ├── HTTP errors break immediately (no retry)
  │     └── sendMessage(text, { skipAddMessage }) for retry
  ├── chatStore — errorRetryable, lastUserMessage fields
  ├── IntakePage
  │     ├── 404 detection → redirect with navigation state
  │     ├── Network error → "Backend unavailable" + Retry
  │     ├── handleRetry → sendMessage(lastUserMessage, { skipAddMessage })
  │     ├── beforeunload guard (browser navigation)
  │     └── useBlocker guard + confirmation dialog (in-app navigation)
  └── CatalogPage
        ├── Navigation state error banner (from 404 redirect)
        └── Backend unavailable detection (network errors)
```

## File-by-File Review

### `src/components/intake/SubmissionSuccess.tsx`

**Purpose:** Success card displayed after ticket submission.

**Approach:** Static presentational component with `useNavigate` for the back button. Green `CheckCircle2` icon, ticket ID as an anchor with `target="_blank"` and `rel="noopener noreferrer"`, and a brand-red "Back to Home" button.

**Documentation:** Full JSDoc with both `@param` descriptions and `@returns`.

**Readability:** Clean and simple. A purely visual component with no conditional logic beyond the `navigate` call.

**Issues Found:**
- None — code meets standards.

### `src/components/intake/ChatWindow.tsx`

**Purpose:** Extended to handle error display and submission success.

**Approach:** Three new props: `submissionResult`, `error`/`errorRetryable`, `onRetry`. Error display uses `role="alert"` with `AlertCircle` icon. Only shown when not streaming (avoids flickering during retry). Submission result renders `SubmissionSuccess` and conditionally hides `ChatInput`.

**Walkthrough:** The rendering order is: messages → typing indicator → error alert (if error and not streaming) → submission success (if result present). ChatInput is rendered only when no submission result. The error alert has a `role="alert"` for screen reader announcement.

**Documentation:** JSDoc updated to describe all 7 props including the 3 new ones. The error and submission behaviors are explained in the component description.

**Readability:** The conditional rendering uses clear `{condition && <Component>}` patterns. Error display is a self-contained block with AlertCircle icon, message, and optional Retry button.

**Issues Found:**
- None — code meets standards.

### `src/hooks/useChat.ts`

**Purpose:** Extended with retry logic for SSE connection failures.

**Approach:** Extracted `performStreamRequest` helper from the original `sendMessage` body. The retry loop runs `0..MAX_RETRIES` (4 attempts total). Network errors retry with exponential backoff. HTTP errors (4xx/5xx with "Chat request failed:" prefix) break immediately. A `delay` helper uses `setTimeout` wrapped in a Promise. The `sendMessage` function accepts an optional `options.skipAddMessage` flag for retry scenarios.

**Walkthrough:** Three module-level constants: `MAX_RETRIES`, `RETRY_DELAYS`, and the `delay` helper. Inside `sendMessage`, the user message is added (unless skipped), then the retry loop begins. On each retry, "Connection lost. Retrying..." is set as the error, the `assistantMessageStarted` ref is reset, and the delay is awaited. On success, only the retry error message is cleared (SSE event errors are preserved). On failure after all retries, `lastError.message` is set as the persistent error.

**Documentation:** JSDoc on `delay`, `performStreamRequest`, `sendMessage` (including the new `options` param). Constants have JSDoc comments.

**Readability:** The extracted `performStreamRequest` keeps the retry loop clean. The HTTP error check (`startsWith('Chat request failed:')`) is a simple heuristic that correctly distinguishes server responses from network failures. The retry error clearing logic on line 249-253 has a clear comment explaining why only the retry message is cleared.

**Issues Found:**
- None — code meets standards.

### `src/stores/chatStore.ts`

**Purpose:** Extended with `errorRetryable` and `lastUserMessage` fields.

**Approach:** Two new state fields: `errorRetryable` (boolean, defaults to false) and `lastUserMessage` (string | null, defaults to null). `addUserMessage` now tracks the last message. `setError` accepts an optional `retryable` parameter and clears `errorRetryable` when error is null.

**Documentation:** JSDoc on both new fields in the `ChatState` interface. `setError` JSDoc updated with `@param retryable`.

**Readability:** The `error ? retryable : false` guard in `setError` prevents stale `errorRetryable` values when the error is cleared. The `lastUserMessage` tracking in `addUserMessage` is a single-line addition.

**Issues Found:**
- None — code meets standards.

### `src/pages/IntakePage.tsx`

**Purpose:** Extended with 404 handling, backend unavailable state, retry, and navigation guards.

**Approach:** The `loadSession` catch block checks for "404" in the error message and redirects to `/` with navigation state. Network errors show "Backend is unavailable" with both a Retry button (reload) and Back to Home. `handleRetry` clears the error and re-sends with `skipAddMessage`. Two navigation guards: `beforeunload` event listener (browser chrome) and `useBlocker` with a confirmation dialog modal (in-app navigation).

**Walkthrough:** The `isIntakeInProgress` flag is `messages.length > 0 && !submissionResult`. The `beforeunload` effect adds/removes the listener based on this flag. The `useBlocker` hook receives a stable `shouldBlock` callback via `useCallback`. When blocked, a fixed-position modal with semi-transparent overlay shows "Leave this intake?" with Stay and Leave buttons. The blocker's `reset()` stays on the page, `proceed()` navigates away.

**Documentation:** JSDoc on `handleRetry`. Inline comments on `isIntakeInProgress`, `beforeunload` effect, and `useBlocker`.

**Readability:** The navigation guard section is clearly separated with comments. The blocker dialog is inline JSX rather than a separate component — appropriate for a one-off modal. The error state section uses `isNetworkError` as a named boolean for clarity.

**Issues Found:**
- None — code meets standards.

### `src/pages/CatalogPage.tsx`

**Purpose:** Extended with navigation state error display and backend unavailable detection.

**Approach:** Reads `location.state.error` in a useEffect and displays it as a dismissible banner above the hero section. The navigation state is immediately cleared with `navigate(pathname, { replace: true, state: {} })` to prevent persistence on refresh. The error display section detects network errors and shows "Backend is unavailable" instead of raw error text.

**Documentation:** Inline comments on the navigation state effect and network error detection.

**Readability:** The `navError` state with `useEffect` is a clean pattern for consuming and clearing navigation state. The dismiss button with `aria-label` provides accessibility.

**Issues Found:**
- None — code meets standards.

### Test Files

**SubmissionSuccess.test.tsx:** 5 tests covering success heading, ticket link (href, target, rel), body text, green checkmark SVG, and Back to Home navigation.

**ErrorHandling.test.tsx:** 8 tests split into two describe blocks — error handling (error display, retryable Retry button, non-retryable no Retry, Retry click callback, no error during streaming) and submission success (SubmissionSuccess rendering, ChatInput hiding, ChatInput present without submission).

**useChat.test.ts (updated):** 2 tests updated — "sets error when fetch fails after retries" now uses `vi.useFakeTimers()` to advance through retry delays, "sets error when response is not ok without retrying" name clarified to reflect HTTP errors don't retry.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | ✅ | All new functions and modified signatures documented |
| Comments explain "why" not "what" | ✅ | Retry logic, navigation guards, error clearing rationale explained |
| No `console.log` or `print()` | ✅ | None found |
| No `any` types in TypeScript | ✅ | All types explicit |
| Error handling on async operations | ✅ | Retry loop, 404 detection, network error detection |
| Descriptive variable/function names | ✅ | isIntakeInProgress, performStreamRequest, handleRetry, isNetworkError |
| No deep nesting (max 2-3 levels) | ✅ | Retry loop is flat, early returns maintained |
| Tests cover happy path | ✅ | 13 new tests across 2 files, 2 existing tests updated |
| No hardcoded strings for config values | ✅ | MAX_RETRIES, RETRY_DELAYS constants |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The submission success and error handling implementation is comprehensive, covering the full error spectrum: SSE connection failures (retry with backoff), HTTP errors (immediate fail), SSE agent errors (inline display with retry), session not found (redirect), backend unavailable (full-page error), and navigation guards (browser + React Router). The retry logic correctly distinguishes retryable network errors from non-retryable HTTP errors and preserves SSE event errors across the retry loop. All 144 tests pass. Ready to proceed to Task 9.0 (Responsive layout & accessibility).
