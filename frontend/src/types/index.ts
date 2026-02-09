// ============================================================
// TypeScript interfaces for the Agentic Intake System API contract.
//
// These types define the shape of all data exchanged between the
// frontend and backend via REST and SSE. The frontend uses these
// to type API responses, SSE events, and internal UI state.
// ============================================================

// --- Step types used in configs and session status ---

/** A step definition as returned by the config and session endpoints. */
export interface StepInfo {
  id: string;
  name: string;
}

/** A step with its completion status, used in session status responses. */
export interface StepStatus {
  id: string;
  name: string;
  status: 'completed' | 'active' | 'upcoming';
}

// --- API Response Types ---

/** Summary of an intake configuration, returned by GET /api/configs. */
export interface IntakeConfigSummary {
  id: string;
  product: string;
  description: string;
  icon: string;
  enabled: boolean;
  platform_type: string;
  question_count: number;
  required_count: number;
  optional_count: number;
  steps: StepInfo[];
}

/** Session creation response from POST /api/sessions. */
export interface SessionInfo {
  session_id: string;
  product: string;
  description: string;
  total_questions: number;
  required_questions: number;
  optional_questions: number;
  steps: StepInfo[];
}

/** Current step information within a session status response. */
export interface CurrentStepInfo {
  index: number;
  id: string;
  name: string;
}

/** Session status response from GET /api/sessions/{id}/status. */
export interface SessionStatus {
  session_id: string;
  product: string;
  description: string;
  current_question_index: number;
  total_questions: number;
  questions_answered: number;
  questions_remaining: number;
  status: 'in_progress' | 'completed' | 'submitted';
  current_step: CurrentStepInfo | null;
  steps: StepStatus[];
  ticket_id: string | null;
  ticket_url: string | null;
}

// --- SSE Event Types ---

/** Agent text response — may arrive in chunks for streaming. */
export interface SSEMessageEvent {
  type: 'message';
  content: string;
}

/** A single question-answer pair included in review_actions events. */
export interface ReviewAnswerItem {
  question_id: string;
  question_text: string;
  response: string;
  skipped: boolean;
}

/** Inline UI component signal for dropdown, multi-select, or review actions. */
export interface SSEUIControlEvent {
  type: 'ui_control';
  control: 'dropdown' | 'multi-select' | 'review_actions';
  options: { label: string; value: string }[];
  required: boolean;
  /** Only present when control === 'review_actions'. */
  answers?: ReviewAnswerItem[];
  /** Only present when control === 'review_actions'. */
  product?: string;
}

/** Question progress update, sent after each question is completed. */
export interface SSEProgressEvent {
  type: 'progress';
  current_question_index: number;
  total_questions: number;
  questions_answered: number;
  questions_remaining: number;
}

/** Step transition event, emitted when the user moves to a new step. */
export interface SSEStepChangeEvent {
  type: 'step_change';
  step_index: number;
  step_id: string;
  step_name: string;
  step_description: string;
}

/** Agent tool invocation — informational transparency event. */
export interface SSEToolCallEvent {
  type: 'tool_call';
  name: string;
}

/** Ticket creation result after platform submission. */
export interface SSESubmissionResultEvent {
  type: 'submission_result';
  status: 'submitted' | 'error';
  ticket_id: string | null;
  ticket_url: string | null;
}

/** Error event from the backend. */
export interface SSEErrorEvent {
  type: 'error';
  message: string;
  retryable: boolean;
}

/** Union type of all possible SSE events the frontend must handle. */
export type SSEEvent =
  | SSEMessageEvent
  | SSEUIControlEvent
  | SSEProgressEvent
  | SSEStepChangeEvent
  | SSEToolCallEvent
  | SSESubmissionResultEvent
  | SSEErrorEvent;

// --- UI State Types ---

/** A single chat message displayed in the conversation. */
export interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  uiControl?: SSEUIControlEvent;
  submissionResult?: SSESubmissionResultEvent;
}
