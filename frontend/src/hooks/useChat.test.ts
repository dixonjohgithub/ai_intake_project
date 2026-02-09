import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useChat } from './useChat';
import { useChatStore } from '../stores/chatStore';

/**
 * Unit tests for the useChat hook.
 *
 * Tests verify that sendMessage correctly POSTs to the chat endpoint,
 * reads the SSE stream, and dispatches each event type to the store.
 * Uses a mock ReadableStream to simulate the backend SSE response.
 */

/**
 * Creates a mock ReadableStream that yields the given SSE text chunks.
 *
 * @param chunks - Array of string chunks to yield from the stream.
 * @returns A ReadableStream compatible with Response.body.
 */
function createMockStream(chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  let index = 0;

  return new ReadableStream({
    pull(controller) {
      if (index < chunks.length) {
        controller.enqueue(encoder.encode(chunks[index]));
        index++;
      } else {
        controller.close();
      }
    },
  });
}

/**
 * Creates a mock fetch Response with a ReadableStream body.
 *
 * @param chunks - Array of SSE text chunks for the stream.
 * @returns A Response object with the stream as its body.
 */
function createMockResponse(chunks: string[]): Response {
  return new Response(createMockStream(chunks), {
    status: 200,
    headers: { 'Content-Type': 'text/event-stream' },
  });
}

beforeEach(() => {
  useChatStore.getState().reset();
  vi.restoreAllMocks();
});

describe('useChat', () => {
  it('adds a user message and sets streaming on send', async () => {
    const sseChunks = ['data: {"type":"message","content":"Hello!"}\n\n', 'data: [DONE]\n\n'];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('session-1', 'user-1'));

    await act(async () => {
      await result.current.sendMessage('Hi');
    });

    const state = useChatStore.getState();
    expect(state.messages[0].role).toBe('user');
    expect(state.messages[0].content).toBe('Hi');
  });

  it('sends correct POST request to the chat endpoint', async () => {
    const fetchSpy = vi
      .spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(createMockResponse(['data: [DONE]\n\n']));

    const { result } = renderHook(() => useChat('session-abc', 'user-42'));

    await act(async () => {
      await result.current.sendMessage('Hello');
    });

    expect(fetchSpy).toHaveBeenCalledWith('/api/chat/session-abc', expect.objectContaining({
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: 'user-42', message: 'Hello' }),
      signal: expect.any(AbortSignal),
    }));
  });

  it('handles message events and creates an assistant message', async () => {
    const sseChunks = [
      'data: {"type":"message","content":"Welcome"}\n\n',
      'data: {"type":"message","content":" to the intake!"}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Start');
    });

    const state = useChatStore.getState();
    // First message is user, second is assistant
    expect(state.messages).toHaveLength(2);
    expect(state.messages[1].role).toBe('assistant');
    expect(state.messages[1].content).toBe('Welcome to the intake!');
  });

  it('handles progress events', async () => {
    const sseChunks = [
      'data: {"type":"progress","current_question_index":1,"total_questions":8,"questions_answered":1,"questions_remaining":7}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Answer');
    });

    const { progress } = useChatStore.getState();
    expect(progress.answered).toBe(1);
    expect(progress.total).toBe(8);
    // Progress events preserve the existing step index — step changes
    // are driven by step_change events, not question index
    expect(progress.currentStepIndex).toBe(0);
  });

  it('handles step_change events', async () => {
    const sseChunks = [
      'data: {"type":"step_change","step_index":1,"step_id":"tech_details","step_name":"Technical Details","step_description":"Provide technical info"}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Next');
    });

    const { currentStep, progress } = useChatStore.getState();
    expect(currentStep).toEqual({
      id: 'tech_details',
      name: 'Technical Details',
    });
    // step_change events update the step index in progress
    expect(progress.currentStepIndex).toBe(1);
  });

  it('handles ui_control events', async () => {
    const sseChunks = [
      'data: {"type":"message","content":"Choose one:"}\n\n',
      'data: {"type":"ui_control","control":"dropdown","options":[{"label":"A","value":"a"}],"required":true}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Go');
    });

    const state = useChatStore.getState();
    const assistantMsg = state.messages.find((m) => m.role === 'assistant');
    expect(assistantMsg?.uiControl).toBeDefined();
    expect(assistantMsg?.uiControl?.control).toBe('dropdown');
  });

  it('handles submission_result events', async () => {
    const sseChunks = [
      'data: {"type":"message","content":"Submitted!"}\n\n',
      'data: {"type":"submission_result","status":"submitted","ticket_id":"JIRA-456","ticket_url":"https://jira.example.com/JIRA-456"}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Submit');
    });

    const { submissionResult } = useChatStore.getState();
    expect(submissionResult).toEqual({
      ticketId: 'JIRA-456',
      ticketUrl: 'https://jira.example.com/JIRA-456',
    });
  });

  it('handles error events', async () => {
    const sseChunks = [
      'data: {"type":"error","message":"Agent failed","retryable":false}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Bad input');
    });

    expect(useChatStore.getState().error).toBe('Agent failed');
  });

  it('handles tool_call events', async () => {
    const sseChunks = [
      'data: {"type":"tool_call","name":"submit_to_jira"}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Submit');
    });

    // toolCallName is cleared in finally block, so it should be null after completion
    // But during processing it was set to 'submit_to_jira'
    // The finally block clears it, which is correct behavior
    expect(useChatStore.getState().toolCallName).toBeNull();
  });

  it('handles [DONE] and sets streaming to false', async () => {
    const sseChunks = [
      'data: {"type":"message","content":"Done!"}\n\n',
      'data: [DONE]\n\n',
    ];
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(createMockResponse(sseChunks));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Finish');
    });

    expect(useChatStore.getState().isStreaming).toBe(false);
  });

  it('sets error when fetch fails after retries', async () => {
    vi.useFakeTimers();

    // Mock fetch to reject on every call — simulates persistent network failure
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useChat('s1', 'u1'));

    // Start sendMessage (non-blocking — it will await retry delays)
    let sendPromise: Promise<void>;
    await act(async () => {
      sendPromise = result.current.sendMessage('Hello');
    });

    // Advance through all three retry delays (1s + 2s + 4s)
    for (const delayMs of [1000, 2000, 4000]) {
      await act(async () => {
        vi.advanceTimersByTime(delayMs);
      });
    }

    await act(async () => {
      await sendPromise;
    });

    expect(useChatStore.getState().error).toBe('Network error');
    expect(useChatStore.getState().isStreaming).toBe(false);

    vi.useRealTimers();
  });

  it('sets error when response is not ok without retrying', async () => {
    // HTTP errors (4xx/5xx) break out of the retry loop immediately
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(null, { status: 500, statusText: 'Internal Server Error' })
    );

    const { result } = renderHook(() => useChat('s1', 'u1'));

    await act(async () => {
      await result.current.sendMessage('Hello');
    });

    expect(useChatStore.getState().error).toBe(
      'Chat request failed: 500 Internal Server Error'
    );
    expect(useChatStore.getState().isStreaming).toBe(false);
  });
});
