import { useEffect, useRef } from 'react';
import { MessageBubble } from './MessageBubble';
import { TypingIndicator } from './TypingIndicator';
import { ChatInput } from './ChatInput';
import type { Message } from '../../types';

/**
 * Main chat window that assembles the message list, typing indicator, and input.
 *
 * Renders a scrollable message area that auto-scrolls to the bottom when new
 * messages arrive or when the assistant starts streaming. Uses `role="log"`
 * and `aria-live="polite"` so screen readers announce new messages without
 * interrupting the user's current focus.
 *
 * UI controls (dropdown, multi-select) and submission results will be wired
 * into this component in later tasks (6.0 and 8.0).
 *
 * @param props.messages - Array of chat messages to display.
 * @param props.isStreaming - Whether the assistant is currently streaming a response.
 * @param props.onSend - Callback invoked when the user sends a message.
 * @returns The chat window component.
 */
export function ChatWindow({
  messages,
  isStreaming,
  onSend,
}: {
  messages: Message[];
  isStreaming: boolean;
  onSend: (text: string) => void;
}) {
  const scrollRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to the bottom when messages change or streaming starts
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isStreaming]);

  return (
    <div className="flex flex-col h-full">
      <div
        ref={scrollRef}
        role="log"
        aria-live="polite"
        className="flex-1 overflow-y-auto p-4"
      >
        {messages.map((message, index) => (
          <MessageBubble
            key={index}
            role={message.role}
            content={message.content}
            timestamp={message.timestamp}
          />
        ))}
        {isStreaming && <TypingIndicator />}
      </div>
      <ChatInput onSend={onSend} disabled={isStreaming} />
    </div>
  );
}
