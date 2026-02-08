# Task Summary: Chat Core Components

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 4.0 — Chat Core Components
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`

## What Was Built

Built the four core chat components that form the conversational intake interface: MessageBubble for individual message rendering, TypingIndicator for streaming feedback, ChatInput for user text entry with keyboard controls, and ChatWindow to assemble them all into a scrollable chat experience. Wrote 26 unit tests covering all four components.

## Key Decisions

- **Decision:** Used a left border accent (brand red) on user messages instead of right-aligning them
  - **Why:** The task spec requires both user and assistant messages to be left-aligned. The left border accent provides clear visual distinction between roles without breaking the left-aligned layout.
  - **Alternatives considered:** Right-aligning user messages (common in consumer chat apps) — rejected because the spec explicitly says left-aligned for both.

- **Decision:** Used `whitespace-pre-wrap` on message content instead of a markdown renderer
  - **Why:** MVP1 messages are plain text from the agent. A full markdown renderer (like react-markdown) would add a dependency for functionality not yet needed. `whitespace-pre-wrap` preserves line breaks in multi-line responses.
  - **Alternatives considered:** Installing react-markdown — can be added later if the agent starts sending markdown-formatted responses.

- **Decision:** ChatInput disables the send button when text is empty or whitespace-only
  - **Why:** Prevents accidental empty sends. The disabled state is computed from `disabled || !text.trim()` so the button visually grays out when there's nothing to send.
  - **Alternatives considered:** Always-enabled button that just no-ops — rejected because visual feedback is clearer.

- **Decision:** ChatWindow disables input while streaming (`isStreaming` prop)
  - **Why:** Prevents the user from sending overlapping messages while the agent is still responding. The backend processes one message at a time per session.
  - **Alternatives considered:** Queuing messages — over-engineering for MVP1.

## Key Insights

- The `animate-bounce` Tailwind utility provides a smooth bounce animation out of the box. Staggering the three dots with `animationDelay` inline styles (0ms, 150ms, 300ms) creates the wave typing effect without custom keyframes.
- The `sr-only` class on the "AI assistant is typing" text ensures screen readers announce the streaming state while keeping the visual display clean with just the dots.
- Using `role="log"` with `aria-live="polite"` on the message container follows WAI-ARIA best practices for chat interfaces — new messages are announced by screen readers without interrupting user focus.

## Key Outcomes

- MessageBubble with role labels, conditional timestamps, and distinct styling per role
- TypingIndicator with staggered bouncing dots and screen reader support
- ChatInput with Enter-to-send, Shift+Enter for new lines, auto-focus, and disabled state
- ChatWindow assembling all components with auto-scroll and accessibility attributes
- 26 new unit tests (64 total across all tasks)

## Files Created or Modified

| File | Action | Description |
|------|--------|-------------|
| `frontend/src/components/intake/MessageBubble.tsx` | Created | Chat message bubble with role-based styling |
| `frontend/src/components/intake/TypingIndicator.tsx` | Created | Animated typing dots with accessibility |
| `frontend/src/components/intake/ChatInput.tsx` | Created | Text input with send button and keyboard controls |
| `frontend/src/components/intake/ChatWindow.tsx` | Created | Chat container assembling messages, typing, and input |
| `frontend/src/components/intake/MessageBubble.test.tsx` | Created | 6 tests for MessageBubble |
| `frontend/src/components/intake/TypingIndicator.test.tsx` | Created | 3 tests for TypingIndicator |
| `frontend/src/components/intake/ChatInput.test.tsx` | Created | 9 tests for ChatInput |
| `frontend/src/components/intake/ChatWindow.test.tsx` | Created | 8 tests for ChatWindow |

## Dependencies and Impact

- No new dependencies added. Uses existing Lucide React (`SendHorizontal` icon).
- All 64 tests pass (38 prior + 26 new).
- Components are ready to be integrated into the IntakePage once the SSE stream handler and state management are built in Task 5.0.

## Open Issues or TODOs

- Message content uses `whitespace-pre-wrap` for plain text. If the agent starts sending markdown, a markdown renderer (react-markdown) should be added.
- ChatWindow currently uses array index as the React key for messages. This is acceptable because messages are append-only (never reordered or deleted), but a unique message ID from the store would be better once the Zustand store is built in Task 5.0.
- UI controls (dropdown, multi-select) will be wired into ChatWindow in Task 6.0.
- Submission result display will be added in Task 8.0.
