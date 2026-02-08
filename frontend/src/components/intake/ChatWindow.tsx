import { useEffect, useRef } from 'react';
import { AlertCircle } from 'lucide-react';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { ChatInput } from './ChatInput';
import { DropdownSelect } from './DropdownSelect';
import { MultiSelect } from './MultiSelect';
import { SubmissionSuccess } from './SubmissionSuccess';
import type { Message } from '../../types';

/**
 * Main chat window that assembles the message list, typing indicator, and input.
 *
 * Renders a scrollable message area that auto-scrolls to the bottom when new
 * messages arrive or when the assistant starts streaming. Uses `role="log"`
 * and `aria-live="polite"` so screen readers announce new messages without
 * interrupting the user's current focus.
 *
 * After each assistant message, renders inline UI controls (dropdown or
 * multi-select) if the message has a `uiControl` attached. Controls are
 * disabled during streaming or if the message is not the latest assistant
 * message (prevents answering stale questions).
 *
 * When a submission result is present, renders the SubmissionSuccess card
 * below the messages and hides the ChatInput to prevent further interaction.
 *
 * When a retryable error occurs, displays the error message inline with
 * a Retry button that re-sends the last user message.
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

  // Auto-scroll to the bottom when messages change or streaming starts
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isStreaming]);

  // Find the index of the last assistant message so we can determine
  // which UI control is "active" (only the latest one is interactive)
  const lastAssistantIndex = findLastAssistantIndex(messages);

  return (
    <div className="flex flex-col h-full">
      <div
        ref={scrollRef}
        role="log"
        aria-live="polite"
        className="flex-1 overflow-y-auto p-4"
      >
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
              />
            )}
          </div>
        ))}
        {isStreaming && <TypingIndicator />}
        {error && !isStreaming && (
          <div
            role="alert"
            className="flex items-start gap-3 mx-4 mb-4 p-3 bg-red-50 border border-red-200 rounded-lg"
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
      {/* Hide the input once the intake has been submitted */}
      {!submissionResult && (
        <ChatInput onSend={onSend} disabled={isStreaming} />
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
}: {
  control: 'dropdown' | 'multi-select';
  options: { label: string; value: string }[];
  onSend: (text: string) => void;
  disabled: boolean;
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

  return (
    <MultiSelect
      options={options}
      onSubmit={(values) => onSend(values.join(', '))}
      disabled={disabled}
    />
  );
}
