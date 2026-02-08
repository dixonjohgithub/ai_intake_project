# Task Summary: Responsive Layout & Accessibility

## Task Reference

- **Feature:** MVP1 Conversational Intake System
- **Track:** Frontend
- **Task:** 9.0 — Responsive Layout & Accessibility
- **Date Completed:** 2026-02-08
- **Task File:** `tasks/tasks-mvp1-intake-system-frontend.md`

## What Was Built

Responsive layout adaptations and WCAG 2.1 AA accessibility improvements across all frontend components.

### 9.1 — Responsive Breakpoints

- **Desktop (lg+, >=1024px):** Full layout with sidebar visible inline, StepIndicator with full labels, IntakeCardGrid 4 columns.
- **Tablet (md–lg, 768–1023px):** Sidebar collapses — accessible via a floating HelpCircle button that opens a slide-in drawer from the right with backdrop overlay. StepIndicator shows abbreviated labels (truncated at 80px). IntakeCardGrid switches to 3 columns.
- **Mobile (<768px):** StepIndicator hidden — ProgressBar provides "Step N of M" text. Sidebar accessible via the same drawer toggle. Chat area takes full width. IntakeCardGrid switches to 1–2 columns.
- Sidebar component accepts an optional `className` prop so IntakePage can override the default responsive classes when rendering in the drawer.
- Escape key closes both the sidebar drawer and the navigation blocker dialog.

### 9.2 — ARIA Attributes

All ARIA attributes were already implemented across prior tasks:
- IntakeCard: `role="button"`, `tabIndex={0}` / `-1`, `aria-label`, `aria-disabled`
- SearchBar: `aria-label="Search intakes"`, clear button `aria-label="Clear search"`
- ChatWindow: `role="log"`, `aria-live="polite"`
- ProgressBar: `role="progressbar"`, `aria-valuenow`, `aria-valuemin`, `aria-valuemax`, `aria-label`
- DropdownSelect / MultiSelect: `role="group"`, `aria-label`, `aria-pressed`
- StepIndicator: Changed root element from `<div>` to `<nav>` with `aria-label="Intake steps"`, added `aria-current="step"` on the active step.

### 9.3 — Keyboard Navigation

- IntakeCard already had `handleKeyDown` for Enter/Space activation with `tabIndex` for focus.
- Added `focus:outline-none focus:ring-2 focus:ring-[#CC0000]` focus indicators to all interactive elements:
  - IntakeCard (with `focus:ring-offset-2`)
  - DropdownSelect pills (with `focus:ring-offset-1`)
  - MultiSelect chips (with `focus:ring-offset-1`)
  - MultiSelect submit button (with `focus:ring-offset-2`)
  - ChatInput send button (with `focus:ring-offset-2`)
  - SubmissionSuccess "Back to Home" button
  - ChatWindow Retry button
  - IntakePage: error state Retry/Back buttons, blocker dialog Stay/Leave buttons
  - CatalogPage: error Retry button, nav error Dismiss button
- Escape key handling for sidebar drawer and navigation blocker dialog.

### 9.4 — Color Contrast (WCAG 2.1 AA)

Changed `text-gray-400` (#9CA3AF, 2.85:1 ratio) to `text-gray-500` (#6B7280, 4.63:1 ratio) in 4 places:
- ProgressBar: "N of M questions answered" text
- ChatInput: "Press Enter to send, Shift+Enter for new line" hint
- StepIndicator: upcoming step labels
- IntakeCard: question count badge

All remaining color combinations pass WCAG AA (4.5:1 for normal text, 3:1 for large text/UI components):
- White on `#CC0000` (brand red header): 4.6:1 — passes
- `text-gray-500` on white: 4.63:1 — passes
- `text-gray-600` on white: 5.74:1 — passes

### 9.5 — Accessibility Tests

Created `src/components/Accessibility.test.tsx` with 17 tests across 6 describe blocks:
- **StepIndicator ARIA** (3 tests): nav element, aria-current on active step only, no aria-current on non-active steps
- **IntakeCard keyboard navigation** (5 tests): Enter activation, Space activation, disabled card not activatable, aria-label for enabled, aria-label with "Coming Soon" for disabled
- **SearchBar accessibility** (2 tests): input aria-label, clear button aria-label
- **ChatInput accessibility** (2 tests): textarea aria-label, send button aria-label
- **DropdownSelect accessibility** (2 tests): role="group" with aria-label, aria-pressed on selection
- **Focus indicators** (3 tests): IntakeCard focus ring, ChatInput send button focus ring, DropdownSelect pill focus ring

## Key Decisions

1. **Sidebar drawer vs. collapsible sidebar:** Chose a slide-in drawer from the right (vs. a collapsible inline panel) because it provides full-width content on smaller screens while keeping the sidebar accessible.
2. **`focus:ring` over `focus-visible:ring`:** Matched the existing project pattern of using `focus:` pseudo-class for consistency. The `outline-none` paired with `ring-2` ensures a visible, branded focus indicator.
3. **`text-gray-500` over `text-gray-400`:** The 4.63:1 contrast ratio meets WCAG AA while remaining visually similar to the original muted style.
4. **Dedicated accessibility test file:** Created a single cross-component file focused on ARIA and keyboard behavior, rather than adding tests to individual component files, to make the accessibility coverage easy to audit.

## Files Created

| File | Purpose |
|------|---------|
| `src/components/Accessibility.test.tsx` | 17 accessibility tests covering ARIA, keyboard nav, focus indicators |

## Files Modified

| File | Change |
|------|--------|
| `src/components/intake/StepIndicator.tsx` | Changed root to `<nav>`, added `aria-current="step"`, changed `text-gray-400` to `text-gray-500` |
| `src/components/intake/Sidebar.tsx` | Added optional `className` prop for drawer rendering |
| `src/components/intake/ProgressBar.tsx` | Changed `text-gray-400` to `text-gray-500` |
| `src/components/intake/ChatInput.tsx` | Added focus ring to send button, changed hint `text-gray-400` to `text-gray-500` |
| `src/components/intake/ChatWindow.tsx` | Added focus ring to Retry button |
| `src/components/intake/SubmissionSuccess.tsx` | Added focus ring to "Back to Home" button |
| `src/components/intake/DropdownSelect.tsx` | Added focus ring to pill buttons |
| `src/components/intake/MultiSelect.tsx` | Added focus ring to chips and submit button |
| `src/components/catalog/IntakeCard.tsx` | Added focus ring to card, changed question badge `text-gray-400` to `text-gray-500` |
| `src/pages/IntakePage.tsx` | Added sidebar drawer, HelpCircle toggle, Escape handler, focus rings on dialog buttons |
| `src/pages/CatalogPage.tsx` | Added focus rings to Retry and Dismiss buttons |

## Test Results

All 161 tests pass across 22 test files (144 existing + 17 new accessibility tests).

## Open Issues / TODOs

- None — task is complete.
