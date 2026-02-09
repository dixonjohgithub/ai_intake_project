/**
 * Animated typing indicator shown while the AI assistant is streaming.
 *
 * Renders three bouncing dots without a bubble wrapper, matching the
 * ChatGPT/Claude.ai pattern where assistant content flows as plain text
 * (no bubble). Each dot has a staggered animation delay for a wave effect.
 *
 * @returns The typing indicator component.
 */
export function TypingIndicator() {
  return (
    <div className="mb-6 flex items-center gap-1.5">
      <span
        className="inline-block w-2 h-2 rounded-full bg-gray-400 animate-bounce"
        style={{ animationDelay: '0ms' }}
        aria-hidden="true"
      />
      <span
        className="inline-block w-2 h-2 rounded-full bg-gray-400 animate-bounce"
        style={{ animationDelay: '150ms' }}
        aria-hidden="true"
      />
      <span
        className="inline-block w-2 h-2 rounded-full bg-gray-400 animate-bounce"
        style={{ animationDelay: '300ms' }}
        aria-hidden="true"
      />
      <span className="sr-only">CT Intake Assistant is thinking</span>
    </div>
  );
}
