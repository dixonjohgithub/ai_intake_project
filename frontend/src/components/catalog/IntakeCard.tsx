import { useState } from 'react';
import { ChevronRight, Loader2 } from 'lucide-react';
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
 * Styled after the wellsfargo.com product cards: white background, subtle
 * border, icon at the top, bold title, description, and a "Get started >"
 * link at the bottom. Enabled cards are clickable with a hover shadow.
 * Disabled cards show a "Coming Soon" badge and muted styling.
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
    ? 'cursor-pointer hover:shadow-md transition-shadow duration-200'
    : 'opacity-50 cursor-not-allowed';

  return (
    <div
      role="button"
      tabIndex={enabled ? 0 : -1}
      aria-disabled={!enabled}
      aria-label={enabled ? product : `${product} — Coming Soon`}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      className={`relative flex flex-col bg-white rounded-lg border border-gray-200 overflow-hidden focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2 ${enabledStyles}`}
    >
      {/* Coming Soon badge for disabled cards */}
      {!enabled && (
        <div className="absolute top-3 right-3 bg-gray-400 text-white text-xs font-semibold px-2 py-1 rounded">
          Coming Soon
        </div>
      )}

      {/* Card content */}
      <div className="flex-1 p-6">
        <div className="mb-5">
          {isLoading ? (
            <Loader2 className="h-8 w-8 text-brand-red animate-spin" />
          ) : (
            <IconComponent className="h-8 w-8 text-brand-red" />
          )}
        </div>

        <h3 className="text-base font-bold text-gray-900 mb-2">
          {product}
        </h3>

        <p className="text-sm text-gray-600 leading-relaxed">
          {description}
        </p>
      </div>

      {/* Bottom action link — styled after wellsfargo.com "Learn more >" links */}
      <div className="px-6 pb-5">
        {enabled ? (
          <span className="inline-flex items-center text-sm font-semibold text-gray-900 hover:text-[#CC0000] transition-colors">
            Get started
            <ChevronRight size={16} className="ml-0.5" />
          </span>
        ) : (
          <span className="text-sm text-gray-400">
            Coming soon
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
