import { useCallback, useRef } from 'react';
import { useChatStore } from '../stores/chatStore';
import type { SSEEvent } from '../types';

const API_BASE = '/api';

/**
 * Custom hook for managing the chat conversation with the backend agent.
 *
 * Provides a `sendMessage` function that sends user text to the backend,
 * reads the SSE stream response, and dispatches each event type to the
 * appropriate Zustand store action. Tracks whether a new assistant message
 * has been started for the current response so subsequent chunks are
 * appended rather than creating new messages.
 *
 * @param sessionId - The unique session identifier for the active intake.
 * @param userId - The user identifier for the chat request.
 * @returns An object with the `sendMessage` function.
 */
export function useChat(sessionId: string, userId: string) {
  // Track whether the current streaming response has started an assistant message.
  // Reset to false at the start of each sendMessage call.
  const assistantMessageStarted = useRef(false);

  const {
    addUserMessage,
    startAssistantMessage,
    appendToAssistantMessage,
    attachUIControl,
    setProgress,
    setCurrentStep,
    setSubmissionResult,
    setToolCallName,
    setError,
    setStreaming,
  } = useChatStore.getState();

  /**
   * Dispatches a parsed SSE event to the correct store action.
   *
   * Each event type maps to a specific store mutation. The `message` type
   * uses a ref flag to decide whether to start a new assistant message or
   * append to the existing one.
   *
   * @param event - The parsed SSE event object.
   */
  function handleSSEEvent(event: SSEEvent): void {
    switch (event.type) {
      // Task 5.3: Accumulate message chunks into the assistant message
      case 'message': {
        if (!assistantMessageStarted.current) {
          startAssistantMessage(event.content);
          assistantMessageStarted.current = true;
        } else {
          appendToAssistantMessage(event.content);
        }
        break;
      }

      // Task 5.4: Attach UI control to the last assistant message
      case 'ui_control': {
        attachUIControl(event);
        break;
      }

      // Task 5.5: Update progress tracking
      case 'progress': {
        setProgress({
          answered: event.questions_answered,
          total: event.total_questions,
          currentStepIndex: event.current_question_index,
          steps: [],
        });
        break;
      }

      // Task 5.6: Update current step
      case 'step_change': {
        setCurrentStep({
          id: event.step_id,
          name: event.step_name,
        });
        break;
      }

      // Task 5.7: Store submission result if submitted
      case 'submission_result': {
        setSubmissionResult(event);
        break;
      }

      // Task 5.8: Set error state
      case 'error': {
        setError(event.message);
        break;
      }

      // Task 5.10: Store tool call name for display
      case 'tool_call': {
        setToolCallName(event.name);
        break;
      }
    }
  }

  /**
   * Sends a user message to the backend and processes the SSE response stream.
   *
   * Adds the message to the store, POSTs to the chat endpoint, reads the
   * response as a text stream, parses SSE `data:` lines, and dispatches
   * each event. Sets streaming to false when the stream ends or on error.
   *
   * @param text - The user's message text to send.
   */
  const sendMessage = useCallback(
    async (text: string): Promise<void> => {
      addUserMessage(text);
      setStreaming(true);
      setError(null);
      setToolCallName(null);
      assistantMessageStarted.current = false;

      try {
        const response = await fetch(`${API_BASE}/chat/${sessionId}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ user_id: userId, message: text }),
        });

        if (!response.ok) {
          throw new Error(
            `Chat request failed: ${response.status} ${response.statusText}`
          );
        }

        if (!response.body) {
          throw new Error('Response body is empty — no stream available');
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        // Read the stream chunk by chunk until done
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });

          // SSE lines are separated by double newlines, but individual
          // data: lines are separated by single newlines. We split on
          // newlines and process each line that starts with "data: ".
          const lines = buffer.split('\n');
          // Keep the last potentially incomplete line in the buffer
          buffer = lines.pop() ?? '';

          for (const line of lines) {
            const trimmedLine = line.trim();

            // Task 5.9: Handle [DONE] signal — end of stream
            if (trimmedLine === 'data: [DONE]') {
              setStreaming(false);
              setToolCallName(null);
              continue;
            }

            // Parse SSE data lines
            if (trimmedLine.startsWith('data: ')) {
              const jsonString = trimmedLine.slice(6);
              try {
                const event = JSON.parse(jsonString) as SSEEvent;
                handleSSEEvent(event);
              } catch {
                // Skip malformed JSON lines — the stream may include
                // comments or keep-alive lines that aren't valid JSON
              }
            }
          }
        }

        // Process any remaining data in the buffer after stream ends
        if (buffer.trim()) {
          const trimmedBuffer = buffer.trim();
          if (trimmedBuffer === 'data: [DONE]') {
            setStreaming(false);
            setToolCallName(null);
          } else if (trimmedBuffer.startsWith('data: ')) {
            const jsonString = trimmedBuffer.slice(6);
            try {
              const event = JSON.parse(jsonString) as SSEEvent;
              handleSSEEvent(event);
            } catch {
              // Skip malformed JSON in final buffer
            }
          }
        }
      } catch (err) {
        const errorMessage =
          err instanceof Error ? err.message : 'An unexpected error occurred';
        setError(errorMessage);
      } finally {
        setStreaming(false);
        setToolCallName(null);
      }
    },
    [sessionId, userId],
  );

  return { sendMessage };
}
