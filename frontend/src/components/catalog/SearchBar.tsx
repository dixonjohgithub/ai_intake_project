import { Search, X } from 'lucide-react';

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
}

/**
 * Search input for filtering intake cards in the catalog grid.
 *
 * Renders a centered search field with a search icon on the left and
 * a clear button (X) that appears when text is present. Filtering
 * happens in real time as the user types (the parent component handles
 * the actual filtering logic).
 *
 * @param value - The current search query string.
 * @param onChange - Callback invoked with the new value on each keystroke or clear.
 * @returns The search bar component.
 */
export function SearchBar({ value, onChange }: SearchBarProps) {
  return (
    <div className="relative max-w-xl mx-auto">
      <Search
        className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400"
        aria-hidden="true"
      />

      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Search intakes..."
        aria-label="Search intakes"
        className="w-full pl-10 pr-10 py-3 rounded-lg border border-gray-300 bg-white text-sm text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-brand-red focus:border-transparent"
      />

      {value.length > 0 && (
        <button
          type="button"
          onClick={() => onChange('')}
          aria-label="Clear search"
          className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
        >
          <X className="h-5 w-5" />
        </button>
      )}
    </div>
  );
}
