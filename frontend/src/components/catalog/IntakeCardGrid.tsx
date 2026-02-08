import type { IntakeConfigSummary } from '../../types';
import { IntakeCard } from './IntakeCard';

interface IntakeCardGridProps {
  configs: IntakeConfigSummary[];
  onSelect: (id: string) => void;
}

/**
 * Responsive grid of IntakeCards.
 *
 * Renders one card per intake config in a CSS grid that adapts to
 * screen width: 4 columns on desktop (>=1200px), 3 on tablet (>=768px),
 * 2 on small tablet (>=480px), 1 on mobile. Shows an empty state
 * message when no configs match the current search.
 *
 * @param configs - The filtered list of intake configs to display.
 * @param onSelect - Callback invoked with the config ID when a card is clicked.
 * @returns The card grid component, or an empty state if no configs are provided.
 */
export function IntakeCardGrid({ configs, onSelect }: IntakeCardGridProps) {
  if (configs.length === 0) {
    return (
      <div className="text-center py-16">
        <p className="text-gray-500 text-lg">
          No intakes match your search.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 min-[480px]:grid-cols-2 md:grid-cols-3 xl:grid-cols-4 gap-6">
      {configs.map((config) => (
        <IntakeCard
          key={config.id}
          id={config.id}
          product={config.product}
          description={config.description}
          icon={config.icon}
          enabled={config.enabled}
          questionCount={config.question_count}
          onSelect={onSelect}
        />
      ))}
    </div>
  );
}
