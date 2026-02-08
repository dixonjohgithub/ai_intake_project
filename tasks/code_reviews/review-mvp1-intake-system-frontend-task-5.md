# Code Review: SSE Stream Handler & State Management

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 5.0 — SSE Stream Handler & State Management
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-5.md`

## Code Structure Overview

```
useChatStore (Zustand)
  ├── State: messages[], isStreaming, progress, submissionResult, currentStep, toolCallName, error
  └── Actions: addUserMessage, startAssistantMessage, appendToAssistantMessage,
               attachUIControl, setProgress, setCurrentStep, setSubmissionResult,
               setToolCallName, setError, setStreaming, reset

useChat(sessionId, userId)
  ├── assistantMessageStarted ref (tracks first chunk per response)
  ├── handleSSEEvent(event) → dispatches to store by event.type
  └── sendMessage(text)
        ├── addUserMessage → store
        ├── POST /api/chat/{sessionId}
        ├── ReadableStream → line-by-line SSE parsing
        │     ├── "data: [DONE]" → setStreaming(false)
        │     └── "data: {json}" → JSON.parse → handleSSEEvent
        └── finally → setStreaming(false)
```

Data flows from the user through `sendMessage` to the backend, then back through the SSE stream into the store. Components subscribe to store state via Zustand selectors. The store is the single source of truth for all chat UI state.

## File-by-File Review

### `src/stores/chatStore.ts`

**Purpose:** Centralized Zustand store for all chat session state and mutations.

**Approach:** Separates state shape (`ChatState`), action signatures (`ChatActions`), and initial state (`initialState`) into distinct interfaces/constants. Uses `create<ChatState & ChatActions>()` for full type safety. Each action is a named arrow function with JSDoc.

**Walkthrough:** The store initializes with empty messages, streaming false, zero progress, and null for optional fields. `addUserMessage` and `startAssistantMessage` both spread the messages array and append a new message with `createTimestamp()`. `appendToAssistantMessage` and `attachUIControl` iterate backward through messages to find the last assistant message — this reverse search is O(1) in practice since the last message is almost always the target. `setSubmissionResult` performs a conditional store: only stores the `{ticketId, ticketUrl}` tuple if status is "submitted" and both fields are present; also attaches the raw SSE event to the last assistant message for inline display. `reset` restores `initialState`.

**Documentation:** Full JSDoc on every action, the store itself, the `createTimestamp` helper, and both state interfaces.

**Readability:** Excellent. Each action is a single `set()` call with clear logic. The backward loop pattern for finding the last assistant message is consistent across `appendToAssistantMessage`, `attachUIControl`, and `setSubmissionResult`. Named intermediate variables make the logic transparent.

**Issues Found:**
- None — code meets standards.

### `src/hooks/useChat.ts`

**Purpose:** Custom hook that sends messages and processes the SSE response stream.

**Approach:** Uses `useChatStore.getState()` to access store actions outside of React's render cycle. A `useRef` flag tracks whether the first message chunk has been received for the current response. `handleSSEEvent` uses a switch statement to dispatch each SSE event type. `sendMessage` is wrapped in `useCallback` with `[sessionId, userId]` dependencies.

**Walkthrough:** On `sendMessage`:
1. Adds user message to store, sets streaming, clears error and tool call, resets the ref.
2. POSTs to `/api/chat/{sessionId}` with JSON body.
3. Validates response status and body existence.
4. Reads the `ReadableStream` chunk by chunk via `reader.read()`.
5. Appends decoded text to a buffer, splits on `\n`, processes complete lines.
6. For each line: checks for `[DONE]`, then parses `data:` JSON and dispatches.
7. After stream ends, processes any remaining buffered data.
8. `catch` sets error state; `finally` ensures streaming is always set to false.

The `handleSSEEvent` switch covers all 7 SSE event types: `message`, `ui_control`, `progress`, `step_change`, `submission_result`, `error`, and `tool_call`. Each case is annotated with the task number it implements.

**Documentation:** Full JSDoc on the hook, `handleSSEEvent`, and `sendMessage` with `@param` and `@returns`.

**Readability:** Clear. The stream-reading loop is well-commented. The buffer management pattern (split, pop last, process rest) is standard for line-oriented stream parsing. The task number comments in the switch cases provide traceability.

**Issues Found:**
- None — code meets standards.

### Test Files

**chatStore.test.ts:** 17 tests across 10 `describe` blocks covering: addUserMessage, startAssistantMessage, appendToAssistantMessage (including no-op case), attachUIControl, setProgress, setCurrentStep, setSubmissionResult (submitted + error cases), setToolCallName (set + clear), setError (set + clear), setStreaming (set + clear), and reset (verifies all fields return to initial).

**useChat.test.ts:** 12 tests covering: user message addition, correct POST request, message event handling (chunk accumulation), progress events, step_change events, ui_control events, submission_result events, error events, tool_call events, [DONE] handling, fetch failure, and non-OK response. Uses a `createMockStream` helper that builds a `ReadableStream` from string chunks and a `createMockResponse` wrapper for the Response constructor.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | ✅ | Store, all actions, hook, handlers all documented |
| Comments explain "why" not "what" | ✅ | Buffer management, ref usage, getState() rationale |
| No `console.log` or `print()` | ✅ | None found |
| No `any` types in TypeScript | ✅ | All types explicit; SSEEvent union for type narrowing |
| Error handling on async operations | ✅ | try/catch/finally in sendMessage, malformed JSON caught |
| Descriptive variable/function names | ✅ | handleSSEEvent, assistantMessageStarted, createTimestamp |
| No deep nesting (max 2-3 levels) | ✅ | Stream loop is 3 levels max (while → for → if) |
| Tests cover happy path | ✅ | 29 tests across 2 files |
| No hardcoded strings for config values | ✅ | API_BASE constant, initialState constant |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The Zustand store and useChat hook form a clean, well-tested state management layer. The store provides a complete set of typed actions for all SSE event types. The useChat hook correctly handles the full SSE stream lifecycle: POST, stream reading, line parsing, event dispatching, error handling, and cleanup. The separation of concerns between store (state mutations) and hook (stream processing + dispatch) is clear. All 93 tests pass. Ready to proceed to Task 6.0 (Inline UI controls).
