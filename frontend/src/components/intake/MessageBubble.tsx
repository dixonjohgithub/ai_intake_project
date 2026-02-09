import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

/**
 * Individual chat message for the intake conversation.
 *
 * Uses the ChatGPT/Claude.ai pattern where only user messages appear
 * in bubbles (brand red, right-aligned) and assistant messages flow
 * as full-width rich prose text (no bubble, no background).
 *
 * The visual distinction between bubble (user) and plain text (assistant)
 * eliminates the need for role labels. Assistant messages render markdown
 * via react-markdown for structured content (bold, lists, headers).
 * User messages preserve exact input formatting via whitespace-pre-wrap.
 *
 * @param props.role - Whether the message is from the "user" or "assistant".
 * @param props.content - The text content of the message.
 * @param props.timestamp - Optional timestamp string displayed below the message.
 * @returns The message component.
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
  // User messages: red bubble, right-aligned, max 80% width
  if (role === 'user') {
    return (
      <div className="flex justify-end mb-6">
        <div className="max-w-[80%]">
          <div className="bg-[#CC0000] text-white rounded-2xl rounded-br-md px-5 py-3">
            <p className="text-[15px] leading-relaxed whitespace-pre-wrap">
              {content}
            </p>
          </div>
          {timestamp && (
            <p className="text-xs text-gray-400 mt-1 text-right">{timestamp}</p>
          )}
        </div>
      </div>
    );
  }

  // Assistant messages: no bubble, full-width prose text with markdown.
  // Custom components add visible borders to markdown tables.
  return (
    <div className="mb-6">
      <div className="prose prose-gray max-w-none text-base leading-relaxed">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            h2: ({ children }) => (
              <h2 className="text-xl font-bold text-gray-800 text-center mb-4">
                {children}
              </h2>
            ),
            h3: ({ children }) => (
              <h3 className="text-lg font-semibold text-gray-700 mt-6 mb-3">
                {children}
              </h3>
            ),
            table: ({ children }) => (
              <table className="w-full border-collapse border border-gray-300 text-sm mt-4 mb-6">
                {children}
              </table>
            ),
            thead: ({ children }) => (
              <thead className="bg-gray-50">{children}</thead>
            ),
            th: ({ children }) => (
              <th className="border border-gray-300 px-4 py-2 text-left font-semibold text-gray-700">
                {children}
              </th>
            ),
            td: ({ children }) => (
              <td className="border border-gray-300 px-4 py-2 text-gray-600 align-top">
                {children}
              </td>
            ),
          }}
        >
          {content}
        </ReactMarkdown>
      </div>
      {timestamp && (
        <p className="text-xs text-gray-400 mt-2">{timestamp}</p>
      )}
    </div>
  );
}
