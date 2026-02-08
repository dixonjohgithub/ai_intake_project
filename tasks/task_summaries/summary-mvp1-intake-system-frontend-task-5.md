# Task Summary: SSE Stream Handler & State Management

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 5.0 — SSE Stream Handler & State Management
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`

## What Was Built

Built the Zustand chat store and the useChat hook that together manage the full lifecycle of a conversational intake session. The chatStore holds all state (messages, streaming status, progress, submission results, errors, tool calls) with typed actions for each mutation. The useChat hook sends user messages via POST, reads the SSE stream response using the ReadableStream API, parses `data:` lines, and dispatches each event type to the correct store action. Wrote 29 unit tests covering all store actions and all SSE event type handling.

## Key Decisions

- **Decision:** Used `useChatStore.getState()` in useChat instead of hook-based selectors
  - **Why:** The SSE event handler needs to call store actions during stream processing, which happens outside of React's render cycle. `getState()` provides direct access to actions without needing to be inside a component render. This is the recommended Zustand pattern for non-reactive action access.
  - **Alternatives considered:** Passing store actions as hook dependencies — would create unnecessary re-renders and closure issues with the stream reader.

- **Decision:** Used a `useRef` flag (`assistantMessageStarted`) to track whether the first message chunk has been received
  - **Why:** The SSE stream sends multiple `message` events per response. The first creates a new assistant message (`startAssistantMessage`), while subsequent ones append (`appendToAssistantMessage`). A ref persists across the async stream reads without triggering re-renders.
  - **Alternatives considered:** Checking the store state on each chunk to see if an assistant message exists — more expensive and creates a race condition between rapid chunks.

- **Decision:** Added `toolCallName` to the store (not in the original task spec's state list)
  - **Why:** Task 5.10 requires storing the tool call name for display (e.g., "Submitting to Jira..."). A dedicated field in the store is cleaner than overloading another field. It's cleared in the `finally` block and on `reset`.
  - **Alternatives considered:** Storing tool calls on the message — over-engineering since only the latest tool call matters for the UI indicator.

- **Decision:** The `finally` block always sets `isStreaming` to false
  - **Why:** Ensures the UI always returns to an interactive state even if the `[DONE]` signal is missed, the stream is interrupted, or an error occurs. This is a safety net — the `[DONE]` handler also sets it to false during normal flow.
  - **Alternatives considered:** Only setting false on `[DONE]` — risky if the stream drops without sending `[DONE]`.

- **Decision:** Used native `ReadableStream` reader instead of `EventSource`
  - **Why:** `EventSource` only supports GET requests. The chat endpoint requires POST with a JSON body. The `fetch` + `ReadableStream` approach supports POST while still parsing SSE format.
  - **Alternatives considered:** `EventSource` — not viable due to POST requirement.

## Key Insights

- Zustand stores can be tested without React components by calling `useChatStore.getState()` directly. The `reset()` call in `beforeEach` ensures test isolation since Zustand stores are singletons.
- The `TextDecoder` with `{ stream: true }` option correctly handles multi-byte characters that may be split across chunks. Without this flag, UTF-8 characters at chunk boundaries would be corrupted.
- Mock `ReadableStream` in tests can be created with a simple `pull` controller that enqueues pre-encoded chunks. This is simpler than mocking the full `fetch` response internals.

## Key Outcomes

- Zustand chatStore with 11 actions: addUserMessage, startAssistantMessage, appendToAssistantMessage, attachUIControl, setProgress, setCurrentStep, setSubmissionResult, setToolCallName, setError, setStreaming, reset
- useChat hook with sendMessage that handles all 7 SSE event types plus [DONE]
- Full SSE stream parsing with line-by-line processing and buffer management
- Error handling for network failures, non-OK responses, and malformed SSE data
- 29 new unit tests (93 total across all tasks)

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `frontend/src/stores/chatStore.ts` | Created | Zustand store with all chat session state and actions |
| `frontend/src/hooks/useChat.ts` | Created | SSE stream handler hook with event dispatching |
| `frontend/src/stores/chatStore.test.ts` | Created | 17 tests for all store actions |
| `frontend/src/hooks/useChat.test.ts` | Created | 12 tests for SSE event handling and error cases |

## Dependencies and Impact

- No new dependencies added. Uses existing Zustand installation.
- All 93 tests pass (64 prior + 29 new).
- The store and hook are ready to be consumed by the IntakePage and ChatWindow components.
- ChatWindow (Task 4.0) can now be connected to real data via `useChatStore` selectors.

## Open Issues or TODOs

- The progress `steps` array in `setProgress` is set to an empty array because the SSE `progress` event doesn't include step status data. Step status comes from the `getSessionStatus` REST endpoint and the `step_change` SSE event. The sidebar component (Task 7.0) will need to combine both sources.
- The `sendMessage` function does not implement retry logic. If a request fails, the user sees the error but must manually retry. A retry button can be added in Task 8.0 (error handling).
- `useCallback` dependencies include `sessionId` and `userId` — if either changes, the callback is recreated. This is correct because a new session would need a new endpoint URL.
