import { useNavigate } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { HeroSection } from '../components/catalog/HeroSection';
import { SearchBar } from '../components/catalog/SearchBar';
import { IntakeCardGrid } from '../components/catalog/IntakeCardGrid';
import { useIntakeCatalog } from '../hooks/useIntakeCatalog';
import { createSession } from '../services/api';

/** Default user ID for MVP1 — no auth system yet. */
const DEFAULT_USER_ID = 'user-default';

/**
 * Intake Catalog landing page.
 *
 * Assembles the HeroSection, SearchBar, and IntakeCardGrid into the
 * full landing page experience. Uses the useIntakeCatalog hook to fetch
 * and filter intake configs. When a user clicks an enabled card, creates
 * a new session via the API and navigates to the conversational intake page.
 *
 * Handles three states: loading (spinner), error (error message with retry),
 * and loaded (hero + search + grid).
 *
 * @returns The catalog page component.
 */
export function CatalogPage() {
  const navigate = useNavigate();
  const { configs, searchQuery, setSearchQuery, isLoading, error } =
    useIntakeCatalog();

  /**
   * Handles card selection by creating a new session and navigating
   * to the intake page. If session creation fails, the error is
   * shown via an alert (will be replaced with a toast in a later task).
   *
   * @param configId - The intake config ID selected by the user.
   */
  async function handleCardSelect(configId: string) {
    try {
      const session = await createSession(DEFAULT_USER_ID, configId);
      navigate(`/intake/${session.session_id}`);
    } catch (sessionError) {
      const message =
        sessionError instanceof Error
          ? sessionError.message
          : 'Failed to create session. Please try again.';
      // TODO(MVP1): Replace alert with a proper toast notification component
      alert(message);
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-32">
        <Loader2 className="h-8 w-8 text-brand-red animate-spin" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-32 px-6">
        <p className="text-red-600 text-lg mb-4">{error}</p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="px-4 py-2 bg-brand-red text-white rounded-lg hover:bg-red-700 transition-colors"
        >
          Retry
        </button>
      </div>
    );
  }

  return (
    <div>
      <HeroSection />

      <div className="max-w-7xl mx-auto px-6 py-8">
        <div className="mb-8">
          <SearchBar value={searchQuery} onChange={setSearchQuery} />
        </div>

        <IntakeCardGrid configs={configs} onSelect={handleCardSelect} />
      </div>
    </div>
  );
}
