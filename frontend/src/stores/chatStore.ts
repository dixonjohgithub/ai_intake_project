import { create } from 'zustand';
import type {
  Message,
  StepInfo,
  SSEUIControlEvent,
  SSESubmissionResultEvent,
  StepStatus,
} from '../types';

// --- Store state and action types ---

/** Progress tracking state for the intake session. */
interface ProgressState {
  answered: number;
  total: number;
  currentStepIndex: number;
  steps: StepStatus[];
}

/** Shape of the chat store state. */
interface ChatState {
  messages: Message[];
  isStreaming: boolean;
  progress: ProgressState;
  submissionResult: { ticketId: string; ticketUrl: string } | null;
  currentStep: StepInfo | null;
  toolCallName: string | null;
  error: string | null;
  /** Whether the current error can be retried by re-sending the last message. */
  errorRetryable: boolean;
  /** The last user message text, used for retrying after a retryable error. */
  lastUserMessage: string | null;
}

/** Shape of the chat store actions. */
interface ChatActions {
  addUserMessage: (content: string) => void;
  startAssistantMessage: (content: string) => void;
  appendToAssistantMessage: (content: string) => void;
  attachUIControl: (uiControl: SSEUIControlEvent) => void;
  setProgress: (progress: ProgressState) => void;
  setCurrentStep: (step: StepInfo) => void;
  setSubmissionResult: (result: SSESubmissionResultEvent) => void;
  setToolCallName: (name: string | null) => void;
  setError: (error: string | null, retryable?: boolean) => void;
  setStreaming: (isStreaming: boolean) => void;
  reset: () => void;
}

// --- Initial state ---

const initialState: ChatState = {
  messages: [],
  isStreaming: false,
  progress: { answered: 0, total: 0, currentStepIndex: 0, steps: [] },
  submissionResult: null,
  currentStep: null,
  toolCallName: null,
  error: null,
  errorRetryable: false,
  lastUserMessage: null,
};

/**
 * Generates a human-readable timestamp string for the current time.
 *
 * Uses the browser's locale to format as "h:mm AM/PM".
 *
 * @returns A formatted timestamp string (e.g., "2:30 PM").
 */
function createTimestamp(): string {
  return new Date().toLocaleTimeString([], {
    hour: 'numeric',
    minute: '2-digit',
  });
}

/**
 * Zustand store for the chat session state.
 *
 * Manages the full state of a conversational intake session: messages,
 * streaming status, progress tracking, submission results, and errors.
 * All SSE event handlers in the useChat hook dispatch to these actions.
 *
 * State is reset when starting a new session via the `reset` action.
 */
export const useChatStore = create<ChatState & ChatActions>()((set) => ({
  ...initialState,

  /**
   * Adds a user message to the conversation and tracks it for potential retry.
   *
   * @param content - The user's message text.
   */
  addUserMessage: (content: string) =>
    set((state) => ({
      messages: [
        ...state.messages,
        { role: 'user' as const, content, timestamp: createTimestamp() },
      ],
      lastUserMessage: content,
    })),

  /**
   * Starts a new assistant message with the initial content chunk.
   *
   * Called when the first `message` SSE event arrives for a new
   * assistant response. Subsequent chunks use `appendToAssistantMessage`.
   *
   * @param content - The first chunk of the assistant's response.
   */
  startAssistantMessage: (content: string) =>
    set((state) => ({
      messages: [
        ...state.messages,
        { role: 'assistant' as const, content, timestamp: createTimestamp() },
      ],
    })),

  /**
   * Appends content to the last assistant message in the conversation.
   *
   * Called for subsequent `message` SSE event chunks after the first.
   * If no assistant message exists yet, this is a no-op.
   *
   * @param content - The content chunk to append.
   */
  appendToAssistantMessage: (content: string) =>
    set((state) => {
      const messages = [...state.messages];
      // Find the last assistant message to append to
      for (let i = messages.length - 1; i >= 0; i--) {
        if (messages[i].role === 'assistant') {
          messages[i] = { ...messages[i], content: messages[i].content + content };
          break;
        }
      }
      return { messages };
    }),

  /**
   * Attaches a UI control (dropdown or multi-select) to the last assistant message.
   *
   * Called when a `ui_control` SSE event arrives. The control data is stored
   * on the message so ChatWindow can render the appropriate inline component.
   *
   * @param uiControl - The UI control event data with options and type.
   */
  attachUIControl: (uiControl: SSEUIControlEvent) =>
    set((state) => {
      const messages = [...state.messages];
      for (let i = messages.length - 1; i >= 0; i--) {
        if (messages[i].role === 'assistant') {
          messages[i] = { ...messages[i], uiControl };
          break;
        }
      }
      return { messages };
    }),

  /**
   * Updates the intake progress tracking state.
   *
   * @param progress - The new progress state with answered count, total, step index, and steps.
   */
  setProgress: (progress: ProgressState) => set({ progress }),

  /**
   * Updates the current step being worked on in the intake.
   *
   * @param step - The step info with id and name.
   */
  setCurrentStep: (step: StepInfo) => set({ currentStep: step }),

  /**
   * Stores the submission result after ticket creation.
   *
   * Only stores the result if the submission status is "submitted".
   * Also attaches the result to the last assistant message for display.
   *
   * @param result - The submission result SSE event.
   */
  setSubmissionResult: (result: SSESubmissionResultEvent) =>
    set((state) => {
      const submissionResult =
        result.status === 'submitted' && result.ticket_id && result.ticket_url
          ? { ticketId: result.ticket_id, ticketUrl: result.ticket_url }
          : null;

      // Attach the result to the last assistant message for inline display
      const messages = [...state.messages];
      for (let i = messages.length - 1; i >= 0; i--) {
        if (messages[i].role === 'assistant') {
          messages[i] = { ...messages[i], submissionResult: result };
          break;
        }
      }

      return { submissionResult, messages };
    }),

  /**
   * Stores the name of the currently executing tool call for display.
   *
   * Set to null when no tool call is in progress.
   *
   * @param name - The tool call name (e.g., "submit_to_jira") or null to clear.
   */
  setToolCallName: (name: string | null) => set({ toolCallName: name }),

  /**
   * Sets or clears the error state.
   *
   * @param error - The error message string, or null to clear.
   * @param retryable - Whether the error can be resolved by retrying. Defaults to false.
   */
  setError: (error: string | null, retryable = false) =>
    set({ error, errorRetryable: error ? retryable : false }),

  /**
   * Sets the streaming state flag.
   *
   * When true, the chat input is disabled and the typing indicator is shown.
   *
   * @param isStreaming - Whether the assistant is currently streaming.
   */
  setStreaming: (isStreaming: boolean) => set({ isStreaming }),

  /**
   * Resets all store state to initial values.
   *
   * Called when navigating away from the intake page or starting a new session.
   */
  reset: () => set(initialState),
}));
