# MVP1 Conversational Intake System — Frontend Tasks

## Track

**Frontend (React + TypeScript)**

## Dependencies

- Can begin immediately — no dependencies on other tracks for scaffolding, layout, and catalog page.
- Chat page SSE handling can be built against mock data or the API contract spec while the backend is in progress.
- Integration testing (connecting to real backend) happens in the integration track after both sides are built.

## Relevant Files

- `frontend/src/App.tsx` - Root component with React Router setup.
- `frontend/src/pages/CatalogPage.tsx` - Intake catalog landing page.
- `frontend/src/pages/IntakePage.tsx` - Conversational intake page.
- `frontend/src/components/layout/Header.tsx` - Brand header bar.
- `frontend/src/components/layout/Footer.tsx` - Footer.
- `frontend/src/components/layout/PageLayout.tsx` - Wrapper with header + footer.
- `frontend/src/components/catalog/HeroSection.tsx` - Hero banner with background image.
- `frontend/src/components/catalog/SearchBar.tsx` - Search/filter input.
- `frontend/src/components/catalog/IntakeCard.tsx` - Single intake card (enabled/disabled).
- `frontend/src/components/catalog/IntakeCardGrid.tsx` - Responsive grid of IntakeCards.
- `frontend/src/components/intake/ChatWindow.tsx` - Main chat container.
- `frontend/src/components/intake/MessageBubble.tsx` - Individual message display.
- `frontend/src/components/intake/ChatInput.tsx` - Text input + send button.
- `frontend/src/components/intake/TypingIndicator.tsx` - Agent thinking animation.
- `frontend/src/components/intake/DropdownSelect.tsx` - Inline dropdown for choices.
- `frontend/src/components/intake/MultiSelect.tsx` - Inline multi-select chips.
- `frontend/src/components/intake/StepIndicator.tsx` - Horizontal stepper.
- `frontend/src/components/intake/ProgressBar.tsx` - Linear progress bar.
- `frontend/src/components/intake/StepContextBanner.tsx` - Current step info banner.
- `frontend/src/components/intake/Sidebar.tsx` - Progress ring + help panel.
- `frontend/src/components/intake/SubmissionSuccess.tsx` - Success card with ticket link.
- `frontend/src/hooks/useChat.ts` - SSE connection, message state, stream parsing.
- `frontend/src/hooks/useIntakeCatalog.ts` - Fetch + filter intake configs.
- `frontend/src/services/api.ts` - REST API client.
- `frontend/src/stores/chatStore.ts` - Zustand store for session & messages.
- `frontend/src/types/index.ts` - TypeScript interfaces for API contract types.
- `frontend/vite.config.ts` - Vite config with proxy.
- `frontend/tailwind.config.js` - Tailwind configuration.
- `frontend/tsconfig.json` - TypeScript configuration.

### Notes

- Run tests with `npx vitest` from the `frontend/` directory.
- Follow the project coding standards in `CLAUDE.md`: every function needs a JSDoc comment with description, `@param`, and `@returns`. Code must be commented and readable by a junior developer.
- Use named exports (not default exports) except for page-level components if required by routing.
- No `any` types in TypeScript. Define explicit interfaces for all props, state, and API responses.
- No `console.log` in committed code. Use proper error boundaries.
- **Task summaries** are saved to `tasks/task_summaries/` after each parent task's implementation sub-tasks are complete.
- **Code reviews** are saved to `tasks/code_reviews/` after each task summary.
- **Code cleanup** is performed after each code review — remove all temporary files, debug scripts, scratch notes, and anything not in the established project structure.
- All three steps are mandatory before moving to the next parent task.

## Instructions for Completing Tasks

**IMPORTANT:** As you complete each task, you must check it off in this markdown file by changing `- [ ]` to `- [x]`. This helps track progress and ensures you don't skip any steps.

Example:
- `- [ ] 1.1 Read file` → `- [x] 1.1 Read file` (after completing)

Update the file after completing each sub-task, not just after completing an entire parent task.

**IMPORTANT:** Every parent task ends with three mandatory steps:
1. **Write task summary** → save to `tasks/task_summaries/`. See the Task Summary Documents section in `generate-tasks.md` for the required format.
2. **Code review** → walk through the code with the user, then save the review document to `tasks/code_reviews/`. See the Code Review Documents section in `generate-tasks.md` for the required format.
3. **Code cleanup** → remove all temporary files, debug scripts, scratch markdown, backup copies, and any files not in the established project structure. Present the list to the user for confirmation before deleting. See the Code Cleanup section in `generate-tasks.md`.

Do not start the next parent task until all three are complete.

## Tasks

- [x] 0.0 Create feature branch
  - [x] 0.1 Create and checkout a new branch: `git checkout -b feature/mvp1-intake-system-frontend`

- [x] 1.0 Project scaffolding & base configuration
  - [x] 1.1 Initialize a new Vite + React + TypeScript project in `frontend/` using `npm create vite@latest frontend -- --template react-ts`
  - [x] 1.2 Install Tailwind CSS and configure `tailwind.config.js` with content paths pointing to `./src/**/*.{ts,tsx}`
  - [x] 1.3 Install and initialize shadcn/ui. Configure the `components.json` with the project's color palette (brand red `#CC0000`, gold `#D4A843`)
  - [x] 1.4 Install React Router v6 (`react-router-dom`). Set up `BrowserRouter` in `App.tsx` with two routes: `/` for `CatalogPage` and `/intake/:sessionId` for `IntakePage`
  - [x] 1.5 Install Zustand for state management
  - [x] 1.6 Install Lucide React (`lucide-react`) for icons
  - [x] 1.7 Configure Vite proxy in `vite.config.ts` — proxy `/api` to `http://localhost:8000` with `changeOrigin: true`
  - [x] 1.8 Create `src/types/index.ts` with all TypeScript interfaces from the API contract: `IntakeConfigSummary` (with description, icon, enabled, steps), `SessionInfo`, `SessionStatus`, `StepInfo`, `StepStatus`, all SSE event types (`SSEMessageEvent`, `SSEUIControlEvent`, `SSEProgressEvent`, `SSEStepChangeEvent`, `SSEToolCallEvent`, `SSESubmissionResultEvent`, `SSEErrorEvent`), the `SSEEvent` union type, and the `Message` UI state type
  - [x] 1.9 Create `src/services/api.ts` with functions: `getConfigs()` (GET /api/configs → `IntakeConfigSummary[]`), `createSession(userId, product)` (POST /api/sessions → `SessionInfo`), `getSessionStatus(sessionId)` (GET /api/sessions/{id}/status → `SessionStatus`). Each function must have a JSDoc comment
  - [x] 1.10 Create the icon map constant in `src/components/catalog/iconMap.ts` — maps icon string identifiers (sparkles, chart-bar, cog, headphones, code, shield, database, users, brain, cloud, file-check, zap) to Lucide icon components, with a `FileText` default fallback
  - [x] 1.11 Write unit tests for `api.ts` (mock fetch, verify correct URLs and request bodies)
  - [x] 1.12 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-1.md`
  - [x] 1.13 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-1.md`
  - [x] 1.14 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 2.0 Shared layout components
  - [x] 2.1 Create `src/components/layout/Header.tsx` — brand red background (`#CC0000`), company logo placeholder (left), title "Welcome to the AI Intake Assistant" (center-left), white text. Fixed height. JSDoc on component
  - [x] 2.2 Create `src/components/layout/Footer.tsx` — light gray background, centered text "(c) 2026 Company Name. All rights reserved." JSDoc on component
  - [x] 2.3 Create `src/components/layout/PageLayout.tsx` — wrapper component that renders Header at top, children in the main area (flex-grow), and Footer at bottom. Full viewport height layout. JSDoc on component
  - [x] 2.4 Update `App.tsx` to wrap routes in `PageLayout`
  - [x] 2.5 Write unit tests for Header (renders title), Footer (renders copyright), PageLayout (renders children between header and footer)
  - [x] 2.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-2.md`
  - [x] 2.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-2.md`
  - [x] 2.8 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 3.0 Intake Catalog page
  - [x] 3.1 Create `src/components/catalog/IntakeCard.tsx` — accepts props: id, product, description, icon, enabled, questionCount, onSelect. Renders: icon from icon map, product name (bold), description (muted, 2-3 lines with line-clamp), bottom accent bar (gold `#D4A843` if enabled, gray `#CCCCCC` if disabled), question count badge (e.g., "8 questions"). Enabled state: clickable, `cursor: pointer`, hover shadow + scale(1.02). Disabled state: opacity 0.5-0.6, `cursor: not-allowed`, "Coming Soon" badge overlay, no hover effect. `role="button"`, `tabIndex={0}`, `aria-disabled` on disabled cards. JSDoc on component
  - [x] 3.2 Create `src/components/catalog/IntakeCardGrid.tsx` — accepts `configs` array and `onSelect` callback. Renders IntakeCards in a responsive CSS grid: 4 columns at >=1200px, 3 at >=768px, 2 at >=480px, 1 on mobile. If configs is empty, show "No intakes match your search." empty state. JSDoc on component
  - [x] 3.3 Create `src/components/catalog/SearchBar.tsx` — accepts `value` and `onChange` props. Renders: search icon (left, Lucide `Search`), text input with placeholder "Search intakes...", clear button (x icon, Lucide `X`) visible when value is non-empty. Centered, max-width ~600px, rounded border, `aria-label="Search intakes"`. JSDoc on component
  - [x] 3.4 Create `src/components/catalog/HeroSection.tsx` — full-width section with background image (`/images/hero-bg.jpg` or a CSS gradient fallback), dark overlay for text readability, white text. Main heading: "GenAI, Automation, and Data Analytics Intake Management". Welcome line: "Welcome, User!". Subtitle: "How can we help you today?". JSDoc on component
  - [x] 3.5 Create `src/hooks/useIntakeCatalog.ts` — custom hook that: fetches configs from `getConfigs()` on mount, maintains `searchQuery` state, filters configs by case-insensitive substring match on product name and description, returns `{ configs, searchQuery, setSearchQuery, isLoading, error }`. JSDoc on hook
  - [x] 3.6 Create `src/pages/CatalogPage.tsx` — assembles HeroSection + SearchBar + IntakeCardGrid. Uses `useIntakeCatalog` hook. On enabled card click: shows loading spinner on card, calls `createSession(userId, configId)`, navigates to `/intake/{sessionId}` on success. Shows error toast on failure. JSDoc on component
  - [x] 3.7 Add a placeholder hero background image at `frontend/public/images/hero-bg.jpg` (or use a CSS gradient as fallback)
  - [x] 3.8 Write unit tests for: IntakeCard (renders enabled state, renders disabled state, click handler called on enabled, click handler not called on disabled), SearchBar (renders input, clear button appears on input, calls onChange), useIntakeCatalog (fetches configs, filters by search query)
  - [x] 3.9 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-3.md`
  - [x] 3.10 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-3.md`
  - [x] 3.11 **Code cleanup** → remove temp files, verify clean directory structure

- [x] 4.0 Chat core components
  - [x] 4.1 Create `src/components/intake/MessageBubble.tsx` — accepts `role` ("user" | "assistant"), `content` (string), `timestamp` (optional string). Renders: role label ("AI ASSISTANT" or "USER") above the bubble, timestamp (12px, muted gray), message content with markdown-safe rendering. Assistant messages: left-aligned, light gray background (`#F7F7F7`). User messages: left-aligned, white background, distinguishable from assistant via role label and subtle styling difference. Rounded corners. JSDoc on component
  - [x] 4.2 Create `src/components/intake/TypingIndicator.tsx` — renders "AI ASSISTANT" label and three animated bouncing dots. Shown when `isStreaming` is true. CSS animation for the dots (staggered bounce). JSDoc on component
  - [x] 4.3 Create `src/components/intake/ChatInput.tsx` — accepts `onSend` callback and `disabled` boolean. Renders: textarea with placeholder "Type your response here...", send button (Lucide `SendHorizontal` or arrow icon) on the right. Enter sends message (calls `onSend` with trimmed text, clears input). Shift+Enter inserts a new line. Disabled state: grayed out, input not editable, send button not clickable. Auto-focus on mount. Footer hint text below: "Press Enter to send, Shift+Enter for new line". JSDoc on component
  - [x] 4.4 Create `src/components/intake/ChatWindow.tsx` — accepts `messages` array, `isStreaming`, `onSend`, and optional `uiControl`/`submissionResult` display logic (these will be wired in later tasks). Renders: scrollable message list container with `role="log"` and `aria-live="polite"`, auto-scrolls to bottom on new messages (useEffect with ref), maps messages to MessageBubble, shows TypingIndicator when streaming, ChatInput at the bottom. JSDoc on component
  - [x] 4.5 Write unit tests for: MessageBubble (renders user message, renders assistant message, renders timestamp), ChatInput (calls onSend on Enter, does not send on Shift+Enter, disabled state prevents sending), TypingIndicator (renders dots), ChatWindow (renders messages, shows typing indicator when streaming)
  - [x] 4.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-4.md`
  - [x] 4.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-4.md`
  - [x] 4.8 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 5.0 SSE stream handler & state management
  - [x] 5.1 Create `src/stores/chatStore.ts` — Zustand store with state: `messages` (Message[]), `isStreaming` (boolean), `progress` ({answered, total, currentStepIndex, steps}), `submissionResult` ({ticketId, ticketUrl} | null), `currentStep` (StepInfo | null), `error` (string | null). Actions: `addUserMessage`, `startAssistantMessage`, `appendToAssistantMessage`, `attachUIControl`, `setProgress`, `setCurrentStep`, `setSubmissionResult`, `setError`, `setStreaming`, `reset`. JSDoc on store and each action
  - [x] 5.2 Create `src/hooks/useChat.ts` — custom hook that accepts `sessionId` and `userId`. Implements `sendMessage(text)` function that: adds user message to store, sets streaming true, POSTs to `/api/chat/{sessionId}`, reads the response as a ReadableStream, parses SSE `data:` lines, dispatches each event type to the correct store action. JSDoc on hook and sendMessage
  - [x] 5.3 Implement `message` event handling in useChat — accumulate chunks into the current assistant message. If no assistant message exists yet, create one via `startAssistantMessage`. Subsequent chunks call `appendToAssistantMessage`
  - [x] 5.4 Implement `ui_control` event handling — call `attachUIControl` to attach the control data to the last assistant message in the store
  - [x] 5.5 Implement `progress` event handling — call `setProgress` with answered/total/index from the event
  - [x] 5.6 Implement `step_change` event handling — call `setCurrentStep` with step info from the event
  - [x] 5.7 Implement `submission_result` event handling — if status is "submitted", call `setSubmissionResult` with ticketId and ticketUrl
  - [x] 5.8 Implement `error` event handling — call `setError` with the error message
  - [x] 5.9 Implement `[DONE]` handling — set streaming to false
  - [x] 5.10 Implement `tool_call` event handling — optionally store tool call name for display (e.g., "Submitting to Jira...")
  - [x] 5.11 Write unit tests for: chatStore (all actions modify state correctly), useChat (mock fetch with SSE response, verify correct store dispatches for each event type)
  - [ ] 5.12 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-5.md`
  - [ ] 5.13 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-5.md`
  - [ ] 5.14 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 6.0 Inline UI controls
  - [ ] 6.1 Create `src/components/intake/DropdownSelect.tsx` — accepts `options` (label/value pairs), `onSelect` callback, `disabled` boolean. Renders options as clickable pill/button elements in a flex-wrap layout. On click: highlights the selected pill, calls `onSelect(value)`, sets internal state to `selected` which disables all pills (read-only). Selected pill gets a distinct style (filled background, brand color). Unselected pills are muted. JSDoc on component
  - [ ] 6.2 Create `src/components/intake/MultiSelect.tsx` — accepts `options` (label/value pairs), `onSubmit` callback, `disabled` boolean. Renders options as toggleable chip/tag elements. Clicking a chip toggles its selected state (filled vs outlined). Includes a "Submit Selection" button that calls `onSubmit(selectedValues)` and transitions the entire control to read-only. Selected chips remain visible, unselected chips are hidden or muted. JSDoc on component
  - [ ] 6.3 Update `ChatWindow.tsx` to render inline UI controls — after each assistant MessageBubble, check if `message.uiControl` exists. If `control === "dropdown"`, render DropdownSelect. If `control === "multi-select"`, render MultiSelect. Pass `onSelect`/`onSubmit` that calls `sendMessage` with the selected value(s). Disable the control if `isStreaming` is true or if the message is not the latest assistant message
  - [ ] 6.4 Write unit tests for: DropdownSelect (renders options, click selects and disables, calls onSelect), MultiSelect (renders options, toggle selection, submit sends selected values, becomes read-only after submit)
  - [ ] 6.5 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-6.md`
  - [ ] 6.6 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-6.md`
  - [ ] 6.7 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 7.0 Progress tracking & sidebar
  - [ ] 7.1 Create `src/components/intake/StepIndicator.tsx` — accepts `steps` array (id, name, status: completed/active/upcoming) and `currentStepIndex`. Renders a horizontal stepper: each step has a numbered circle and label connected by horizontal lines. Active step: brand red circle, bold label. Completed: green checkmark in circle, muted label. Upcoming: gray circle, muted label. Responsive — abbreviated labels on tablet, hidden on mobile (replaced by text in ProgressBar). JSDoc on component
  - [ ] 7.2 Create `src/components/intake/ProgressBar.tsx` — accepts `currentStep` (number), `totalSteps` (number), `stepName` (string), `questionsAnswered` (number), `totalQuestions` (number). Renders: left label "Step {current} of {total}", right label with step name, linear bar with brand red fill proportional to questionsAnswered/totalQuestions, gray track. Uses `role="progressbar"` with `aria-valuenow`, `aria-valuemin="0"`, `aria-valuemax={totalQuestions}`. JSDoc on component
  - [ ] 7.3 Create `src/components/intake/StepContextBanner.tsx` — accepts `stepNumber`, `totalSteps`, `stepName`, `stepDescription`. Renders a banner with a red accent left border. Bold text: "Step {N} of {M}: {stepName}". Description text below in muted color. Positioned at the top of the chat area. JSDoc on component
  - [ ] 7.4 Create `src/components/intake/Sidebar.tsx` — accepts `questionsAnswered`, `totalQuestions`. Renders: (1) Circular progress ring (SVG donut chart) with percentage in the center and "Complete" label below. (2) Help panel with heading "Need Help?", body "Our AI assistant is here to guide you through each step.", bulleted tips: "Answer questions at your own pace", "Say 'I don't know' and the assistant will help", "Skip optional questions when prompted", "Your progress is automatically saved". Collapsible on tablet, hidden on mobile. JSDoc on component
  - [ ] 7.5 Create `src/pages/IntakePage.tsx` — the main conversational intake page. On mount: fetch session status via `getSessionStatus(sessionId)`. If not found, redirect to `/` with error. Render: intake title + subtitle (from session status), StepIndicator (from steps), ProgressBar, main content area split into chat (left, ~65-70%) and Sidebar (right, ~30-35%). Chat area contains: StepContextBanner, ChatWindow (connected to useChat hook). Passes sendMessage from useChat to ChatWindow. Initializes conversation by sending an empty/greeting message on mount to trigger the first agent response. JSDoc on component
  - [ ] 7.6 Write unit tests for: StepIndicator (renders steps with correct states), ProgressBar (renders correct fill percentage, correct labels), Sidebar (renders progress ring, renders help tips), StepContextBanner (renders step info)
  - [ ] 7.7 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-7.md`
  - [ ] 7.8 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-7.md`
  - [ ] 7.9 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 8.0 Submission success & error handling
  - [ ] 8.1 Create `src/components/intake/SubmissionSuccess.tsx` — accepts `ticketId` and `ticketUrl`. Renders a success card: green checkmark icon (Lucide `CheckCircle2`), heading "Your intake has been submitted!", ticket ID as a clickable link (opens `ticketUrl` in a new tab), body text "Thank you for your submission. You can close this page.", "Back to Home" button that navigates to `/`. JSDoc on component
  - [ ] 8.2 Update `ChatWindow.tsx` to render SubmissionSuccess when `submissionResult` is present in the store. Hide ChatInput when submission is complete. Update progress ring to 100%
  - [ ] 8.3 Implement SSE connection failure handling in `useChat.ts` — if the fetch call fails or the stream disconnects unexpectedly, show an error toast "Connection lost. Retrying..." and retry with exponential backoff (1s, 2s, 4s). Max 3 retry attempts. After max retries, show persistent error message
  - [ ] 8.4 Implement session not found handling in `IntakePage.tsx` — if `getSessionStatus` returns 404 or the session is not found, redirect to `/` and show an error toast "Session not found. Please start a new intake."
  - [ ] 8.5 Implement submission error display — when an `error` SSE event with `retryable: true` arrives, show the error message inline in the chat with a "Retry" button. On retry, re-send the last user message
  - [ ] 8.6 Implement backend unavailable state — if `getConfigs()` or `getSessionStatus()` fails with a network error, show a full-page error: "Backend is unavailable. Please try again later." with a "Retry" button
  - [ ] 8.7 Implement navigation guards — add a confirmation dialog when the user clicks the back button or browser back while an intake is in progress: "You have an intake in progress. Are you sure you want to leave? Your progress is saved." Use `window.onbeforeunload` for browser navigation and React Router's navigation blocker for in-app navigation
  - [ ] 8.8 Write unit tests for: SubmissionSuccess (renders ticket link, back button navigates), error handling (retry on connection failure, session not found redirect)
  - [ ] 8.9 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-8.md`
  - [ ] 8.10 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-8.md`
  - [ ] 8.11 **Code cleanup** → remove temp files, verify clean directory structure

- [ ] 9.0 Responsive layout & accessibility
  - [ ] 9.1 Implement responsive breakpoints across all components: **Desktop** (>=1200px) full layout with sidebar visible. **Tablet** (768-1199px) sidebar collapses to a toggleable drawer (hamburger or collapse button), StepIndicator shows abbreviated labels. **Mobile** (<768px) sidebar hidden (accessible via hamburger menu), StepIndicator replaced by simple "Step N of M" text, chat area takes full width, IntakeCardGrid switches to 1-2 columns
  - [ ] 9.2 Add ARIA attributes to all interactive elements: IntakeCards get `role="button"`, `tabIndex={0}`, `aria-label` with intake name, `aria-disabled="true"` on disabled cards. SearchBar input gets `aria-label="Search intakes"`. Chat message area gets `role="log"`, `aria-live="polite"`. ProgressBar gets `role="progressbar"`, `aria-valuenow`, `aria-valuemin="0"`, `aria-valuemax`. StepIndicator steps get `aria-current="step"` on the active step
  - [ ] 9.3 Implement keyboard navigation: all interactive elements reachable via Tab. Enter/Space activates buttons and cards. Escape closes modals/dropdowns. Visible focus indicators (outline or ring) on all focusable elements — ensure they're not suppressed by Tailwind's `outline-none`
  - [ ] 9.4 Verify color contrast meets WCAG 2.1 AA: text on brand red header (white on `#CC0000` = 4.6:1, passes), text on light gray backgrounds, disabled card text, muted timestamps. Use a contrast checker tool. Adjust any colors that fail 4.5:1 for normal text or 3:1 for large text
  - [ ] 9.5 Write accessibility tests: verify ARIA attributes are present on key elements, verify keyboard navigation works (card focus, enter to select), verify disabled cards are not activatable
  - [ ] 9.6 **Write task summary** → save to `tasks/task_summaries/summary-mvp1-intake-system-frontend-task-9.md`
  - [ ] 9.7 **Code review** → save to `tasks/code_reviews/review-mvp1-intake-system-frontend-task-9.md`
  - [ ] 9.8 **Code cleanup** → remove temp files, verify clean directory structure
