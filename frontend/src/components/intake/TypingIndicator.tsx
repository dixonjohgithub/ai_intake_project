/**
 * Animated typing indicator shown while the AI assistant is streaming.
 *
 * Renders an "AI ASSISTANT" label followed by three bouncing dots.
 * Each dot has a staggered animation delay to create a wave effect.
 * Uses a CSS keyframe animation defined via Tailwind's arbitrary values.
 *
 * @returns The typing indicator component.
 */
export function TypingIndicator() {
  return (
    <div className="mb-4">
      <span className="text-xs font-semibold tracking-wide text-gray-500">
        AI ASSISTANT
      </span>
      <div className="bg-[#F7F7F7] rounded-lg px-4 py-3 mt-1 inline-flex items-center gap-1">
        {/* Three dots with staggered bounce animation */}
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
        <span className="sr-only">AI assistant is typing</span>
      </div>
    </div>
  );
}
