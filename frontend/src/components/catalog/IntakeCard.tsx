import { useState } from 'react';
import { Loader2 } from 'lucide-react';
import { getIconComponent } from './iconMap';

interface IntakeCardProps {
  id: string;
  product: string;
  description: string;
  icon: string;
  enabled: boolean;
  questionCount: number;
  onSelect: (id: string) => void;
}

/**
 * A single intake card displayed in the catalog grid.
 *
 * Renders the intake's icon, name, description, question count badge,
 * and a colored bottom accent bar. Enabled cards are clickable with a
 * hover effect. Disabled cards show reduced opacity, a "Coming Soon"
 * badge, and a not-allowed cursor.
 *
 * @param id - The unique config identifier for this intake.
 * @param product - The display name of the intake (e.g., "Submit a Gen AI Idea").
 * @param description - A 1-2 sentence description of the intake's purpose.
 * @param icon - The icon identifier from the backend config (e.g., "sparkles").
 * @param enabled - Whether the intake is active and clickable.
 * @param questionCount - The number of questions in this intake.
 * @param onSelect - Callback invoked with the intake ID when an enabled card is clicked.
 * @returns The intake card component.
 */
export function IntakeCard({
  id,
  product,
  description,
  icon,
  enabled,
  questionCount,
  onSelect,
}: IntakeCardProps) {
  const [isLoading, setIsLoading] = useState(false);
  const IconComponent = getIconComponent(icon);

  /**
   * Handles click on an enabled card. Sets loading state and
   * calls the onSelect callback with the intake ID.
   */
  function handleClick() {
    if (!enabled || isLoading) return;
    setIsLoading(true);
    onSelect(id);
  }

  /**
   * Handles keyboard activation (Enter or Space) for accessibility.
   * Mirrors the click behavior for keyboard users.
   */
  function handleKeyDown(event: React.KeyboardEvent) {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      handleClick();
    }
  }

  const enabledStyles = enabled
    ? 'cursor-pointer hover:shadow-lg hover:scale-[1.02] transition-all duration-200'
    : 'opacity-50 cursor-not-allowed';

  return (
    <div
      role="button"
      tabIndex={enabled ? 0 : -1}
      aria-disabled={!enabled}
      aria-label={enabled ? product : `${product} — Coming Soon`}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      className={`relative flex flex-col bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2 ${enabledStyles}`}
    >
      {/* Coming Soon badge for disabled cards */}
      {!enabled && (
        <div className="absolute top-3 right-3 bg-gray-400 text-white text-xs font-semibold px-2 py-1 rounded">
          Coming Soon
        </div>
      )}

      {/* Card content */}
      <div className="flex-1 p-5">
        <div className="flex items-center justify-center w-12 h-12 bg-gray-50 rounded-lg mb-4">
          {isLoading ? (
            <Loader2 className="h-6 w-6 text-brand-red animate-spin" />
          ) : (
            <IconComponent className="h-6 w-6 text-brand-red" />
          )}
        </div>

        <h3 className="text-base font-semibold text-gray-900 mb-2">
          {product}
        </h3>

        <p className="text-sm text-gray-500 line-clamp-3 mb-3">
          {description}
        </p>

        {questionCount > 0 && (
          <span className="inline-block text-xs text-gray-500 bg-gray-50 px-2 py-1 rounded">
            {questionCount} questions
          </span>
        )}
      </div>

      {/* Bottom accent bar — gold for enabled, gray for disabled */}
      <div
        className={`h-1.5 ${enabled ? 'bg-brand-gold' : 'bg-gray-300'}`}
      />
    </div>
  );
}
