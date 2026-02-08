import { describe, it, expect, vi, beforeEach } from 'vitest';
import { getConfigs, createSession, getSessionStatus } from './api';

/**
 * Unit tests for the REST API client functions.
 *
 * Each test mocks the global fetch function to verify that the correct
 * URL, method, headers, and body are sent, and that the response is
 * properly parsed and returned.
 */

const mockFetch = vi.fn();
global.fetch = mockFetch;

beforeEach(() => {
  mockFetch.mockReset();
});

describe('getConfigs', () => {
  it('calls GET /api/configs and returns the configs array', async () => {
    const mockConfigs = [
      {
        id: 'genai_idea_intake',
        product: 'Submit a Gen AI Idea',
        description: 'Propose use cases for generative AI',
        icon: 'sparkles',
        enabled: true,
        platform_type: 'jira',
        question_count: 8,
        required_count: 6,
        optional_count: 2,
        steps: [{ id: 'intro', name: 'Introduction' }],
      },
    ];

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ configs: mockConfigs }),
    });

    const result = await getConfigs();

    expect(mockFetch).toHaveBeenCalledWith('/api/configs');
    expect(result).toEqual(mockConfigs);
  });

  it('throws an error when the response is not ok', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 500,
      statusText: 'Internal Server Error',
    });

    await expect(getConfigs()).rejects.toThrow(
      'Failed to fetch configs: 500 Internal Server Error'
    );
  });
});

describe('createSession', () => {
  it('calls POST /api/sessions with user_id and product', async () => {
    const mockSession = {
      session_id: 'sess-abc-123',
      product: 'Submit a Gen AI Idea',
      description: 'Propose use cases for generative AI',
      total_questions: 8,
      required_questions: 6,
      optional_questions: 2,
      steps: [],
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockSession),
    });

    const result = await createSession('user-123', 'genai_idea_intake');

    expect(mockFetch).toHaveBeenCalledWith('/api/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: 'user-123',
        product: 'genai_idea_intake',
      }),
    });
    expect(result).toEqual(mockSession);
  });

  it('throws an error when session creation fails', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 400,
      statusText: 'Bad Request',
    });

    await expect(createSession('user-123', 'invalid')).rejects.toThrow(
      'Failed to create session: 400 Bad Request'
    );
  });
});

describe('getSessionStatus', () => {
  it('calls GET /api/sessions/{sessionId}/status and returns status', async () => {
    const mockStatus = {
      session_id: 'sess-abc-123',
      product: 'Submit a Gen AI Idea',
      description: 'Propose use cases for generative AI',
      current_question_index: 3,
      total_questions: 8,
      questions_answered: 3,
      questions_remaining: 5,
      status: 'in_progress',
      current_step: { index: 1, id: 'business', name: 'Business Case' },
      steps: [
        { id: 'intro', name: 'Introduction', status: 'completed' },
        { id: 'business', name: 'Business Case', status: 'active' },
      ],
      ticket_id: null,
      ticket_url: null,
    };

    mockFetch.mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve(mockStatus),
    });

    const result = await getSessionStatus('sess-abc-123');

    expect(mockFetch).toHaveBeenCalledWith('/api/sessions/sess-abc-123/status');
    expect(result).toEqual(mockStatus);
  });

  it('throws an error when session is not found', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 404,
      statusText: 'Not Found',
    });

    await expect(getSessionStatus('invalid-session')).rejects.toThrow(
      'Failed to fetch session status: 404 Not Found'
    );
  });
});
