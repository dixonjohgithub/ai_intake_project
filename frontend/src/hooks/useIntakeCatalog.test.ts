import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { useIntakeCatalog } from './useIntakeCatalog';
import * as api from '../services/api';
import type { IntakeConfigSummary } from '../types';

/**
 * Unit tests for the useIntakeCatalog hook.
 *
 * Tests cover config fetching, loading/error states, and client-side
 * filtering by product name and description.
 */

vi.mock('../services/api');
const mockedGetConfigs = vi.mocked(api.getConfigs);

const mockConfigs: IntakeConfigSummary[] = [
  {
    id: 'genai_idea',
    product: 'Submit a Gen AI Idea',
    description: 'Propose use cases for generative AI',
    icon: 'sparkles',
    enabled: true,
    platform_type: 'jira',
    question_count: 8,
    required_count: 6,
    optional_count: 2,
    steps: [],
  },
  {
    id: 'analytics_support',
    product: 'Request Analytics Support',
    description: 'Request data and insights for operations',
    icon: 'chart-bar',
    enabled: false,
    platform_type: 'jira',
    question_count: 0,
    required_count: 0,
    optional_count: 0,
    steps: [],
  },
];

beforeEach(() => {
  mockedGetConfigs.mockReset();
});

describe('useIntakeCatalog', () => {
  it('starts in loading state', () => {
    mockedGetConfigs.mockReturnValue(new Promise(() => {}));

    const { result } = renderHook(() => useIntakeCatalog());

    expect(result.current.isLoading).toBe(true);
    expect(result.current.configs).toEqual([]);
    expect(result.current.error).toBeNull();
  });

  it('fetches configs on mount and returns them', async () => {
    mockedGetConfigs.mockResolvedValueOnce(mockConfigs);

    const { result } = renderHook(() => useIntakeCatalog());

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    expect(result.current.configs).toEqual(mockConfigs);
    expect(result.current.error).toBeNull();
  });

  it('sets error state when fetch fails', async () => {
    mockedGetConfigs.mockRejectedValueOnce(new Error('Network error'));

    const { result } = renderHook(() => useIntakeCatalog());

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    expect(result.current.error).toBe('Network error');
    expect(result.current.configs).toEqual([]);
  });

  it('filters configs by product name (case-insensitive)', async () => {
    mockedGetConfigs.mockResolvedValueOnce(mockConfigs);

    const { result } = renderHook(() => useIntakeCatalog());

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    act(() => {
      result.current.setSearchQuery('gen ai');
    });

    expect(result.current.configs).toHaveLength(1);
    expect(result.current.configs[0].id).toBe('genai_idea');
  });

  it('filters configs by description', async () => {
    mockedGetConfigs.mockResolvedValueOnce(mockConfigs);

    const { result } = renderHook(() => useIntakeCatalog());

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    act(() => {
      result.current.setSearchQuery('insights');
    });

    expect(result.current.configs).toHaveLength(1);
    expect(result.current.configs[0].id).toBe('analytics_support');
  });

  it('returns all configs when search query is empty', async () => {
    mockedGetConfigs.mockResolvedValueOnce(mockConfigs);

    const { result } = renderHook(() => useIntakeCatalog());

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    act(() => {
      result.current.setSearchQuery('gen ai');
    });
    expect(result.current.configs).toHaveLength(1);

    act(() => {
      result.current.setSearchQuery('');
    });
    expect(result.current.configs).toHaveLength(2);
  });

  it('returns empty array when no configs match the search', async () => {
    mockedGetConfigs.mockResolvedValueOnce(mockConfigs);

    const { result } = renderHook(() => useIntakeCatalog());

    await waitFor(() => {
      expect(result.current.isLoading).toBe(false);
    });

    act(() => {
      result.current.setSearchQuery('nonexistent query');
    });

    expect(result.current.configs).toHaveLength(0);
  });
});
