# Code Review: Chat Core Components

## Review Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 4.0 — Chat Core Components
- **Date Reviewed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`
- **Summary File:** `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-4.md`

## Code Structure Overview

```
ChatWindow
  ├── scrollable message area (role="log", aria-live="polite")
  │     ├── MessageBubble[] (per message)
  │     │     ├── role label ("AI ASSISTANT" / "USER")
  │     │     ├── optional timestamp
  │     │     └── message content
  │     └── TypingIndicator (when isStreaming)
  └── ChatInput
        ├── textarea (Enter sends, Shift+Enter new line)
        ├── send button (SendHorizontal icon)
        └── hint text
```

ChatWindow is the top-level container that composes all chat UI elements. Messages flow down from props into MessageBubble instances. User input flows up via the `onSend` callback. The typing indicator appears conditionally based on `isStreaming`.

## File-by-File Review

### `src/components/intake/MessageBubble.tsx`

**Purpose:** Renders an individual chat message with role label, optional timestamp, and styled bubble.

**Approach:** Destructures `role`, `content`, and optional `timestamp` from inline typed props. Uses an `isAssistant` boolean to branch styling. Role label gets brand red for user, gray for assistant. Bubble background is `#F7F7F7` for assistant, white with a left red border accent for user.

**Walkthrough:** The component computes `isAssistant`, `roleLabel`, and `bubbleStyles` at the top level. The JSX has two layers: a label row (role + optional timestamp) and the content bubble. Content uses `whitespace-pre-wrap` to preserve line breaks in multi-line responses.

**Documentation:** Full JSDoc with `@param` for all three props and `@returns`.

**Readability:** Clean and minimal. The `bubbleStyles` variable keeps the JSX readable by extracting the conditional class logic.

**Issues Found:**
- None — code meets standards.

### `src/components/intake/TypingIndicator.tsx`

**Purpose:** Animated bouncing dots shown while the assistant is streaming.

**Approach:** Static component with three `span` elements using Tailwind's `animate-bounce`. Staggered animation via inline `animationDelay` styles (0ms, 150ms, 300ms). All dots are `aria-hidden="true"` with a `sr-only` text span for screen readers.

**Documentation:** Full JSDoc with `@returns`.

**Readability:** Straightforward. The inline comment above the dots explains the stagger pattern. The `sr-only` text is clearly separated.

**Issues Found:**
- None — code meets standards.

### `src/components/intake/ChatInput.tsx`

**Purpose:** Text input with send button, keyboard controls, and auto-focus.

**Approach:** Local `text` state with `useRef` for the textarea. `useEffect` auto-focuses on mount. `handleSend` trims, validates, calls `onSend`, and clears. `handleKeyDown` intercepts Enter (sends) vs Shift+Enter (allows default new line).

**Walkthrough:** The textarea and button are in a flex row. The button is disabled when `disabled` is true or when `text.trim()` is empty. Both the disabled check and the visual styling use the same condition. The hint text sits below the flex row.

**Documentation:** Full JSDoc on the component and both handler functions with `@param`.

**Readability:** Clear separation of concerns. The disabled condition `disabled || !text.trim()` is used in both the `disabled` attribute and the className, keeping them in sync. No deep nesting.

**Issues Found:**
- None — code meets standards.

### `src/components/intake/ChatWindow.tsx`

**Purpose:** Assembles messages, typing indicator, and input into a scrollable chat window.

**Approach:** Uses `useRef` for the scroll container and `useEffect` to auto-scroll to bottom when `messages` or `isStreaming` change. Maps messages to MessageBubble components. Conditionally renders TypingIndicator. Renders ChatInput with `disabled={isStreaming}`.

**Walkthrough:** The outer div is a full-height flex column. The scroll area (`flex-1 overflow-y-auto`) grows to fill available space. ChatInput is pinned to the bottom with its border-top separator. The `role="log"` and `aria-live="polite"` attributes on the scroll container ensure accessibility compliance for chat interfaces.

**Documentation:** Full JSDoc with `@param` for all three props, `@returns`, and a note about future UI control wiring (Tasks 6.0 and 8.0).

**Readability:** Minimal and clear. The component does exactly one thing — compose the chat UI. No business logic.

**Issues Found:**
- Array index used as React key for messages. Acceptable here because messages are append-only (never reordered or removed). Will be improved when the Zustand store (Task 5.0) provides unique message IDs.

### Test Files

**MessageBubble.test.tsx:** 6 tests covering user/assistant rendering, timestamp presence/absence, gray background for assistant, and left border for user messages.

**TypingIndicator.test.tsx:** 3 tests covering the AI ASSISTANT label, three bounce-animated dots, and screen reader accessibility text.

**ChatInput.test.tsx:** 9 tests covering placeholder rendering, hint text, Enter sends with trimmed text, input clearing after send, Shift+Enter for new lines, whitespace-only rejection, disabled state, disabled click prevention, and button click sending.

**ChatWindow.test.tsx:** 8 tests covering message rendering, role labels, typing indicator visibility (shown/hidden), accessibility attributes, chat input presence, input disabled during streaming, and empty message state.

## Best Practices Checklist

| Check | Status | Notes |
|-------|--------|-------|
| All functions have docstrings/JSDoc | ✅ | All components and handlers documented |
| Comments explain "why" not "what" | ✅ | Comments on auto-focus, bubble styling rationale, accessibility |
| No `console.log` or `print()` | ✅ | None found |
| No `any` types in TypeScript | ✅ | All types explicit, inline prop types |
| Error handling on async operations | ✅ | N/A — no async operations in these components |
| Descriptive variable/function names | ✅ | isAssistant, roleLabel, bubbleStyles, handleSend, handleKeyDown |
| No deep nesting (max 2-3 levels) | ✅ | All components are flat |
| Tests cover happy path | ✅ | 26 tests across 4 files |
| No hardcoded strings for config values | ✅ | Color values match spec (#F7F7F7, #CC0000) |

## Changes Made During Review

| File | Change | Reason |
|------|--------|--------|
| None | — | Code passed review without changes |

## Final Assessment

The four chat core components are clean, well-documented, and thoroughly tested. MessageBubble provides clear visual distinction between roles. TypingIndicator uses a simple yet effective animation pattern. ChatInput handles all keyboard interactions correctly with proper disabled state management. ChatWindow composes everything with good accessibility attributes. All 64 tests pass. Ready to proceed to Task 5.0 (SSE stream handler & state management).
