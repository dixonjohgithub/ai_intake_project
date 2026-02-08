/**
 * Individual chat message bubble for the intake conversation.
 *
 * Renders a message with a role label ("AI ASSISTANT" or "USER"),
 * optional timestamp, and the message content. Assistant messages
 * have a light gray background; user messages have a white background
 * with a left border accent to visually distinguish them.
 *
 * @param props.role - Whether the message is from the "user" or "assistant".
 * @param props.content - The text content of the message.
 * @param props.timestamp - Optional timestamp string displayed beside the role label.
 * @returns The message bubble component.
 */
export function MessageBubble({
  role,
  content,
  timestamp,
}: {
  role: 'user' | 'assistant';
  content: string;
  timestamp?: string;
}) {
  const isAssistant = role === 'assistant';

  const roleLabel = isAssistant ? 'AI ASSISTANT' : 'USER';

  // Assistant messages use a gray background to visually group them.
  // User messages use white with a left border accent for distinction.
  const bubbleStyles = isAssistant
    ? 'bg-[#F7F7F7] rounded-lg'
    : 'bg-white rounded-lg border-l-4 border-l-[#CC0000]';

  return (
    <div className="mb-4">
      <div className="flex items-center gap-2 mb-1">
        <span
          className={`text-xs font-semibold tracking-wide ${
            isAssistant ? 'text-gray-500' : 'text-[#CC0000]'
          }`}
        >
          {roleLabel}
        </span>
        {timestamp && (
          <span className="text-xs text-gray-400">{timestamp}</span>
        )}
      </div>
      <div className={`${bubbleStyles} px-4 py-3`}>
        <p className="text-sm text-gray-800 whitespace-pre-wrap">{content}</p>
      </div>
    </div>
  );
}
