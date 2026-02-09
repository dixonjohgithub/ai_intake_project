import { useCallback, useEffect, useRef, useState } from 'react';
import { AlertCircle, ArrowDown } from 'lucide-react';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { ChatInput } from './ChatInput';
import { DropdownSelect } from './DropdownSelect';
import { MultiSelect } from './MultiSelect';
import { ReviewActions } from './ReviewActions';
import { SubmissionSuccess } from './SubmissionSuccess';
import type { Message, ReviewAnswerItem } from '../../types';

/** Distance from the bottom (in px) within which auto-scroll stays active. */
const SCROLL_THRESHOLD = 100;

/**
 * Main chat window using the ChatGPT/Claude.ai conversation pattern.
 *
 * Renders messages in a centered max-width column. User messages appear
 * as red bubbles (right-aligned); assistant messages flow as full-width
 * prose text (no bubble). The input is pinned at the bottom with a subtle
 * shadow separator.
 *
 * Uses smart auto-scroll: automatically scrolls to the bottom when new
 * messages arrive IF the user is already near the bottom. If the user has
 * scrolled up to read earlier messages, auto-scroll pauses and a floating
 * "scroll to bottom" button appears.
 *
 * After each assistant message, renders inline UI controls (dropdown or
 * multi-select) if the message has a `uiControl` attached. Controls are
 * disabled during streaming or if the message is not the latest assistant
 * message (prevents answering stale questions).
 *
 * When a submission result is present, renders the SubmissionSuccess card
 * below the messages and hides the ChatInput.
 *
 * @param props.messages - Array of chat messages to display.
 * @param props.isStreaming - Whether the assistant is currently streaming a response.
 * @param props.onSend - Callback invoked when the user sends a message.
 * @param props.submissionResult - The submission result with ticket info, or null.
 * @param props.error - The current error message, or null if no error.
 * @param props.errorRetryable - Whether the error can be retried.
 * @param props.onRetry - Callback invoked when the user clicks the Retry button.
 * @returns The chat window component.
 */
export function ChatWindow({
  messages,
  isStreaming,
  onSend,
  submissionResult,
  error,
  errorRetryable,
  onRetry,
}: {
  messages: Message[];
  isStreaming: boolean;
  onSend: (text: string) => void;
  submissionResult: { ticketId: string; ticketUrl: string } | null;
  error: string | null;
  errorRetryable: boolean;
  onRetry: () => void;
}) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const [showScrollButton, setShowScrollButton] = useState(false);

  /**
   * Checks whether the scroll container is within SCROLL_THRESHOLD pixels
   * of the bottom. Used to decide whether to auto-scroll on new content.
   *
   * @returns True if the user is near the bottom or the container hasn't rendered.
   */
  const isNearBottom = useCallback((): boolean => {
    const el = scrollRef.current;
    if (!el) return true;
    return el.scrollHeight - el.scrollTop - el.clientHeight < SCROLL_THRESHOLD;
  }, []);

  // Smart auto-scroll: only scroll to bottom if user is already near it.
  // This lets users scroll up to read earlier messages without being
  // yanked back to the bottom on every new message or streaming update.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;

    if (isNearBottom()) {
      // scrollTo may not exist in test environments (JSDOM) — fall back to scrollTop
      if (typeof el.scrollTo === 'function') {
        el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
      } else {
        el.scrollTop = el.scrollHeight;
      }
      setShowScrollButton(false);
    }
  }, [messages, isStreaming, isNearBottom]);

  /**
   * Handles scroll events on the message container to show or hide
   * the "scroll to bottom" floating button.
   */
  function handleScroll() {
    setShowScrollButton(!isNearBottom());
  }

  /**
   * Scrolls the message container to the very bottom with smooth animation.
   * Called when the user clicks the "scroll to bottom" button.
   */
  function scrollToBottom() {
    const el = scrollRef.current;
    if (!el) return;

    if (typeof el.scrollTo === 'function') {
      el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
    } else {
      el.scrollTop = el.scrollHeight;
    }
  }

  // Find the index of the last assistant message so we can determine
  // which UI control is "active" (only the latest one is interactive)
  const lastAssistantIndex = findLastAssistantIndex(messages);

  return (
    <div className="flex flex-col h-full overflow-hidden relative">
      {/* Scrollable message area — white background, no card wrapper */}
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        role="log"
        aria-live="polite"
        className="flex-1 overflow-y-auto bg-white"
      >
        <div className="max-w-3xl mx-auto px-4 py-6">
          {messages.map((message, index) => (
            <div key={index}>
              <MessageBubble
                role={message.role}
                content={message.content}
                timestamp={message.timestamp}
              />
              {message.role === 'assistant' && message.uiControl && (
                <InlineUIControl
                  control={message.uiControl.control}
                  options={message.uiControl.options}
                  onSend={onSend}
                  disabled={isStreaming || index !== lastAssistantIndex}
                  answers={message.uiControl.answers}
                  product={message.uiControl.product}
                />
              )}
            </div>
          ))}
          {isStreaming && <TypingIndicator />}
          {error && !isStreaming && (
            <div
              role="alert"
              className="flex items-start gap-3 mb-4 p-3 bg-red-50 border border-red-200 rounded-lg"
            >
              <AlertCircle className="text-red-500 flex-shrink-0 mt-0.5" size={20} />
              <div className="flex-1">
                <p className="text-red-700 text-sm">{error}</p>
                {errorRetryable && (
                  <button
                    onClick={onRetry}
                    className="mt-2 px-3 py-1 text-sm bg-[#CC0000] text-white rounded hover:bg-[#A30000] transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2"
                  >
                    Retry
                  </button>
                )}
              </div>
            </div>
          )}
          {submissionResult && (
            <SubmissionSuccess
              ticketId={submissionResult.ticketId}
              ticketUrl={submissionResult.ticketUrl}
            />
          )}
        </div>
      </div>

      {/* Floating scroll-to-bottom button — appears when user scrolls up */}
      {showScrollButton && (
        <button
          onClick={scrollToBottom}
          className="absolute bottom-20 left-1/2 -translate-x-1/2 w-8 h-8 rounded-full bg-gray-200 hover:bg-gray-300 flex items-center justify-center shadow-md transition-colors z-10"
          aria-label="Scroll to latest message"
        >
          <ArrowDown size={16} className="text-gray-600" />
        </button>
      )}

      {/* Input pinned at bottom with subtle shadow separator */}
      {!submissionResult && (
        <div className="bg-white shadow-[0_-2px_10px_rgba(0,0,0,0.04)]">
          <div className="max-w-3xl mx-auto">
            <ChatInput onSend={onSend} disabled={isStreaming} />
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * Finds the index of the last assistant message in the messages array.
 *
 * Used to determine which UI control should be interactive — only the
 * control on the latest assistant message accepts user input.
 *
 * @param messages - The array of chat messages.
 * @returns The index of the last assistant message, or -1 if none found.
 */
function findLastAssistantIndex(messages: Message[]): number {
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i].role === 'assistant') {
      return i;
    }
  }
  return -1;
}

/**
 * Renders the appropriate inline UI control based on the control type.
 *
 * Delegates to DropdownSelect for "dropdown" controls and MultiSelect
 * for "multi-select" controls. Passes the selected value(s) to `onSend`
 * so the user's selection is sent as a chat message.
 *
 * @param props.control - The control type ("dropdown" or "multi-select").
 * @param props.options - The selectable options with label and value.
 * @param props.onSend - Callback to send the selected value as a message.
 * @param props.disabled - Whether the control is non-interactive.
 * @returns The inline UI control component.
 */
function InlineUIControl({
  control,
  options,
  onSend,
  disabled,
  answers,
  product,
}: {
  control: 'dropdown' | 'multi-select' | 'review_actions';
  options: { label: string; value: string }[];
  onSend: (text: string) => void;
  disabled: boolean;
  answers?: ReviewAnswerItem[];
  product?: string;
}) {
  if (control === 'dropdown') {
    return (
      <DropdownSelect
        options={options}
        onSelect={(value) => onSend(value)}
        disabled={disabled}
      />
    );
  }

  if (control === 'review_actions') {
    return (
      <ReviewActions
        answers={answers ?? []}
        product={product ?? 'Intake'}
        onSend={onSend}
        disabled={disabled}
      />
    );
  }

  return (
    <MultiSelect
      options={options}
      onSubmit={(values) => onSend(values.join(', '))}
      disabled={disabled}
    />
  );
}
