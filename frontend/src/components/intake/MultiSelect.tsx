import { useState } from 'react';

/** A single option with a display label and submission value. */
interface MultiSelectOption {
  label: string;
  value: string;
}

/**
 * Inline multi-select rendered as toggleable chip elements with a submit button.
 *
 * Each chip can be toggled on/off by clicking. Clicking a chip fills it
 * (selected) or outlines it (deselected). A "Submit Selection" button
 * calls `onSubmit` with the selected values and transitions the entire
 * control to read-only. In read-only mode, selected chips remain visible
 * and unselected chips are muted. Disabled externally via the `disabled` prop.
 *
 * @param props.options - Array of label/value pairs to render as chips.
 * @param props.onSubmit - Callback invoked with the array of selected value strings.
 * @param props.disabled - When true, all chips and the submit button are non-interactive.
 * @returns The multi-select component.
 */
export function MultiSelect({
  options,
  onSubmit,
  disabled,
}: {
  options: MultiSelectOption[];
  onSubmit: (values: string[]) => void;
  disabled: boolean;
}) {
  const [selectedValues, setSelectedValues] = useState<Set<string>>(new Set());
  const [isSubmitted, setIsSubmitted] = useState(false);

  // Once submitted, the control becomes read-only
  const isLocked = isSubmitted;

  /**
   * Toggles a chip's selected state.
   *
   * @param value - The value of the clicked chip.
   */
  function handleToggle(value: string) {
    if (disabled || isLocked) return;

    setSelectedValues((prev) => {
      const next = new Set(prev);
      if (next.has(value)) {
        next.delete(value);
      } else {
        next.add(value);
      }
      return next;
    });
  }

  /**
   * Submits the current selection and locks the control.
   * Sends labels (display text) as the chat message, not the values.
   */
  function handleSubmit() {
    if (disabled || isLocked || selectedValues.size === 0) return;

    setIsSubmitted(true);
    // Map selected values back to their labels for the chat message
    const selectedLabels = options
      .filter((opt) => selectedValues.has(opt.value))
      .map((opt) => opt.label);
    onSubmit(selectedLabels);
  }

  return (
    <div className="my-2">
      <div className="flex flex-wrap gap-2" role="group" aria-label="Select one or more options">
        {options.map((option) => {
          const isSelected = selectedValues.has(option.value);
          const isInteractive = !disabled && !isLocked;

          // Selected chip: brand red filled. Unselected after submit: muted.
          // Interactive unselected: outlined with hover.
          let chipStyles: string;
          if (isSelected && isLocked) {
            chipStyles = 'bg-[#CC0000] text-white border-[#CC0000]';
          } else if (isSelected) {
            chipStyles =
              'bg-[#CC0000] text-white border-[#CC0000] hover:bg-[#A30000]';
          } else if (isLocked) {
            chipStyles = 'bg-gray-100 text-gray-400 border-gray-200';
          } else {
            chipStyles =
              'bg-white text-gray-700 border-gray-300 hover:border-[#CC0000] hover:text-[#CC0000]';
          }

          return (
            <button
              key={option.value}
              onClick={() => handleToggle(option.value)}
              disabled={disabled || isLocked}
              aria-pressed={isSelected}
              className={`px-4 py-1.5 rounded-full border text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-1 ${chipStyles} ${
                isInteractive ? 'cursor-pointer' : 'cursor-default'
              }`}
            >
              {option.label}
            </button>
          );
        })}
      </div>
      {!isLocked && (
        <button
          onClick={handleSubmit}
          disabled={disabled || selectedValues.size === 0}
          className={`mt-2 px-4 py-1.5 rounded-lg text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-2 ${
            disabled || selectedValues.size === 0
              ? 'bg-gray-200 text-gray-400 cursor-not-allowed'
              : 'bg-[#CC0000] text-white hover:bg-[#A30000] cursor-pointer'
          }`}
        >
          Submit Selection
        </button>
      )}
    </div>
  );
}
