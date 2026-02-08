import { useState, useRef, useEffect } from 'react';
import { SendHorizontal } from 'lucide-react';

/**
 * Chat text input with send button for the intake conversation.
 *
 * Renders a textarea that sends messages on Enter (Shift+Enter for new line).
 * Includes a send button on the right side and a hint below the input.
 * Auto-focuses on mount so the user can start typing immediately.
 *
 * @param props.onSend - Callback invoked with the trimmed message text when the user sends.
 * @param props.disabled - When true, the input and send button are non-interactive.
 * @returns The chat input component.
 */
export function ChatInput({
  onSend,
  disabled,
}: {
  onSend: (text: string) => void;
  disabled: boolean;
}) {
  const [text, setText] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Auto-focus the textarea when the component mounts
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.focus();
    }
  }, []);

  /**
   * Sends the current message if it's non-empty and the input isn't disabled.
   * Trims whitespace and clears the input after sending.
   */
  function handleSend() {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;

    onSend(trimmed);
    setText('');
  }

  /**
   * Handles keyboard events on the textarea.
   * Enter sends the message. Shift+Enter inserts a new line.
   *
   * @param event - The keyboard event from the textarea.
   */
  function handleKeyDown(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      handleSend();
    }
  }

  return (
    <div className="border-t border-gray-200 bg-white p-4">
      <div className="flex items-end gap-2">
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          placeholder="Type your response here..."
          aria-label="Chat message input"
          rows={2}
          className={`flex-1 resize-none rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:border-transparent ${
            disabled ? 'bg-gray-100 text-gray-400 cursor-not-allowed' : 'bg-white'
          }`}
        />
        <button
          onClick={handleSend}
          disabled={disabled || !text.trim()}
          aria-label="Send message"
          className={`flex-shrink-0 rounded-lg p-2.5 transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2 ${
            disabled || !text.trim()
              ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
              : 'bg-[#CC0000] text-white hover:bg-[#A30000]'
          }`}
        >
          <SendHorizontal size={20} />
        </button>
      </div>
      <p className="text-xs text-gray-500 mt-1.5">
        Press Enter to send, Shift+Enter for new line
      </p>
    </div>
  );
}
