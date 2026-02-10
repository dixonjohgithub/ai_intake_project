import { useCallback, useEffect, useRef } from 'react';
import { useChatStore } from '../stores/chatStore';
import type { SSEEvent } from '../types';

const API_BASE = '/api';

/** Maximum number of retry attempts for failed SSE connections. */
const MAX_RETRIES = 3;

/**
 * Backoff delays in milliseconds for each retry attempt.
 * Uses exponential backoff: 1s, 2s, 4s.
 */
const RETRY_DELAYS = [1000, 2000, 4000];

/**
 * Pauses execution for the given number of milliseconds.
 *
 * @param ms - The delay duration in milliseconds.
 * @returns A promise that resolves after the delay.
 */
function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Custom hook for managing the chat conversation with the backend agent.
 *
 * Provides a `sendMessage` function that sends user text to the backend,
 * reads the SSE stream response, and dispatches each event type to the
 * appropriate Zustand store action. Tracks whether a new assistant message
 * has been started for the current response so subsequent chunks are
 * appended rather than creating new messages.
 *
 * Uses an AbortController to cancel in-flight SSE streams when the
 * component unmounts, preventing orphaned connections and unhandled
 * promise rejections.
 *
 * @param sessionId - The unique session identifier for the active intake.
 * @param userId - The user identifier for the chat request.
 * @returns An object with the `sendMessage` function.
 */
export function useChat(sessionId: string, userId: string) {
  // Track whether the current streaming response has started an assistant message.
  // Reset to false at the start of each sendMessage call.
  const assistantMessageStarted = useRef(false);

  // AbortController ref — used to cancel the active SSE fetch when the
  // component unmounts or when a new request supersedes the current one.
  const abortControllerRef = useRef<AbortController | null>(null);

  // Abort any in-flight stream when the component unmounts
  useEffect(() => {
    return () => {
      abortControllerRef.current?.abort();
    };
  }, []);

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
        // Clear any intermediate error — the agent recovered and produced
        // a valid response, so prior transient errors should not persist.
        setError(null);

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
      // Preserve currentStepIndex — it is updated by step_change events,
      // not by question index (questions and steps are different counts)
      case 'progress': {
        const currentProgress = useChatStore.getState().progress;
        setProgress({
          answered: event.questions_answered,
          total: event.total_questions,
          currentStepIndex: currentProgress.currentStepIndex,
          steps: currentProgress.steps,
        });
        break;
      }

      // Task 5.6: Update current step and step index
      case 'step_change': {
        setCurrentStep({
          id: event.step_id,
          name: event.step_name,
        });
        // Update the step index in progress so the step indicator stays in sync
        const progressState = useChatStore.getState().progress;
        setProgress({
          ...progressState,
          currentStepIndex: event.step_index,
        });
        break;
      }

      // Task 5.7: Store submission result if submitted
      case 'submission_result': {
        setSubmissionResult(event);
        break;
      }

      // Task 5.8: Set error state, preserving retryable flag for inline retry UI
      case 'error': {
        setError(event.message, event.retryable);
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
   * Performs the SSE fetch and reads the response stream.
   *
   * Extracted from sendMessage so the retry loop can re-invoke just the
   * network call without re-adding the user message to the store.
   *
   * @param text - The user's message text to send.
   * @param signal - AbortSignal to cancel the fetch if the component unmounts.
   * @throws Error on network failure, non-ok response, or missing body.
   */
  async function performStreamRequest(text: string, signal: AbortSignal): Promise<void> {
    const response = await fetch(`${API_BASE}/chat/${sessionId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, message: text }),
      signal,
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

    try {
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

          // Handle [DONE] signal — end of stream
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
    } finally {
      // Always release the reader lock so the connection can close cleanly
      reader.releaseLock();
    }
  }

  /**
   * Sends a user message to the backend and processes the SSE response stream.
   *
   * Adds the message to the store, then attempts the SSE request with
   * automatic retry on connection failures. Uses exponential backoff
   * (1s, 2s, 4s) for up to 3 retry attempts. Shows "Connection lost.
   * Retrying..." during retries and a persistent error after max retries.
   *
   * Aborts any previous in-flight stream before starting a new one to
   * prevent race conditions between overlapping requests.
   *
   * @param text - The user's message text to send.
   * @param options.skipAddMessage - Skip adding the user message to the store.
   *   Used when retrying after a retryable error so the message isn't duplicated.
   */
  const sendMessage = useCallback(
    async (text: string, options?: { skipAddMessage?: boolean }): Promise<void> => {
      // Abort any previous in-flight request before starting a new one
      abortControllerRef.current?.abort();
      const controller = new AbortController();
      abortControllerRef.current = controller;

      if (!options?.skipAddMessage) {
        addUserMessage(text);
      }
      setStreaming(true);
      setError(null);
      setToolCallName(null);
      assistantMessageStarted.current = false;

      let lastError: Error | null = null;

      for (let attempt = 0; attempt <= MAX_RETRIES; attempt++) {
        // Stop retrying if the request was aborted (component unmounted)
        if (controller.signal.aborted) {
          return;
        }

        try {
          // Wait before retrying (skip delay on first attempt)
          if (attempt > 0) {
            setError('Connection lost. Retrying...');
            assistantMessageStarted.current = false;
            await delay(RETRY_DELAYS[attempt - 1]);
          }

          await performStreamRequest(text, controller.signal);

          // Clear the "Connection lost. Retrying..." message on success.
          // Don't clear errors set by SSE event handlers during the stream
          // (e.g., retryable agent errors) — those should persist.
          if (attempt > 0) {
            const currentError = useChatStore.getState().error;
            if (currentError === 'Connection lost. Retrying...') {
              setError(null);
            }
          }
          lastError = null;
          break;
        } catch (err) {
          // Silently exit if the request was aborted (component unmounted)
          if (controller.signal.aborted) {
            return;
          }

          lastError = err instanceof Error ? err : new Error('An unexpected error occurred');

          // HTTP errors (4xx/5xx) are not retryable — fail immediately
          if (lastError.message.startsWith('Chat request failed:')) {
            break;
          }

          // On the last retry attempt, don't continue the loop
          if (attempt === MAX_RETRIES) {
            break;
          }
        }
      }

      // Don't update store if aborted (component may be unmounted)
      if (controller.signal.aborted) {
        return;
      }

      if (lastError) {
        setError(lastError.message);
      }

      setStreaming(false);
      setToolCallName(null);
    },
    [sessionId, userId],
  );

  return { sendMessage };
}
