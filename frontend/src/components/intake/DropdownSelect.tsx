import { useState } from 'react';

/** A single option with a display label and submission value. */
interface DropdownOption {
  label: string;
  value: string;
}

/**
 * Inline dropdown rendered as clickable pill buttons in a flex-wrap layout.
 *
 * When the user clicks a pill, it becomes highlighted with the brand color,
 * `onSelect` is called with the selected value, and all pills transition
 * to a read-only state. The selected pill stays filled while unselected
 * pills become muted. Disabled externally (e.g., during streaming) via
 * the `disabled` prop.
 *
 * @param props.options - Array of label/value pairs to render as pills.
 * @param props.onSelect - Callback invoked with the selected value string.
 * @param props.disabled - When true, all pills are non-interactive.
 * @returns The dropdown select component.
 */
export function DropdownSelect({
  options,
  onSelect,
  disabled,
}: {
  options: DropdownOption[];
  onSelect: (value: string) => void;
  disabled: boolean;
}) {
  const [selectedValue, setSelectedValue] = useState<string | null>(null);

  // Once a selection is made, the control becomes read-only
  const isLocked = selectedValue !== null;

  /**
   * Handles a pill click — sets the selection and notifies the parent.
   * Sends the label (display text) as the chat message, not the value.
   *
   * @param option - The clicked option with label and value.
   */
  function handleSelect(option: DropdownOption) {
    if (disabled || isLocked) return;

    setSelectedValue(option.value);
    onSelect(option.label);
  }

  return (
    <div className="flex flex-wrap gap-2 my-2" role="group" aria-label="Select an option">
      {options.map((option) => {
        const isSelected = selectedValue === option.value;
        const isInteractive = !disabled && !isLocked;

        // Selected pill: brand red filled. Unselected after lock: muted gray.
        // Interactive unselected: outlined with hover effect.
        let pillStyles: string;
        if (isSelected) {
          pillStyles = 'bg-[#CC0000] text-white border-[#CC0000]';
        } else if (isLocked) {
          pillStyles = 'bg-gray-100 text-gray-400 border-gray-200';
        } else {
          pillStyles =
            'bg-white text-gray-700 border-gray-300 hover:border-[#CC0000] hover:text-[#CC0000]';
        }

        return (
          <button
            key={option.value}
            onClick={() => handleSelect(option)}
            disabled={disabled || isLocked}
            aria-pressed={isSelected}
            className={`px-4 py-1.5 rounded-full border text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-1 ${pillStyles} ${
              isInteractive ? 'cursor-pointer' : 'cursor-default'
            }`}
          >
            {option.label}
          </button>
        );
      })}
    </div>
  );
}
