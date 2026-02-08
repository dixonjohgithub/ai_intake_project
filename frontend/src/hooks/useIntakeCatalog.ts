import { useState, useEffect, useMemo } from 'react';
import type { IntakeConfigSummary } from '../types';
import { getConfigs } from '../services/api';

interface UseIntakeCatalogResult {
  configs: IntakeConfigSummary[];
  searchQuery: string;
  setSearchQuery: (query: string) => void;
  isLoading: boolean;
  error: string | null;
}

/**
 * Custom hook that fetches intake configs and provides client-side filtering.
 *
 * On mount, calls getConfigs() to load all available intake configurations
 * from the backend. Maintains a search query state and returns a filtered
 * list of configs that match the query (case-insensitive substring match
 * on product name and description). Disabled configs are included in
 * search results so users can see what's planned.
 *
 * @returns An object containing:
 *   - configs: The filtered list of intake configs matching the search query.
 *   - searchQuery: The current search input value.
 *   - setSearchQuery: Function to update the search query.
 *   - isLoading: Whether the initial config fetch is in progress.
 *   - error: Error message if the fetch failed, or null.
 */
export function useIntakeCatalog(): UseIntakeCatalogResult {
  const [allConfigs, setAllConfigs] = useState<IntakeConfigSummary[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    async function fetchConfigs() {
      try {
        const configs = await getConfigs();
        if (!cancelled) {
          setAllConfigs(configs);
        }
      } catch (fetchError) {
        if (!cancelled) {
          const message = fetchError instanceof Error
            ? fetchError.message
            : 'Failed to load intake configurations';
          setError(message);
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false);
        }
      }
    }

    fetchConfigs();

    return () => {
      cancelled = true;
    };
  }, []);

  const filteredConfigs = useMemo(() => {
    const trimmedQuery = searchQuery.trim().toLowerCase();
    if (!trimmedQuery) return allConfigs;

    return allConfigs.filter((config) => {
      const matchesProduct = config.product.toLowerCase().includes(trimmedQuery);
      const matchesDescription = config.description.toLowerCase().includes(trimmedQuery);
      return matchesProduct || matchesDescription;
    });
  }, [allConfigs, searchQuery]);

  return {
    configs: filteredConfigs,
    searchQuery,
    setSearchQuery,
    isLoading,
    error,
  };
}
