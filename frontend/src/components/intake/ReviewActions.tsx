import { useState } from 'react';
import { Download, Send } from 'lucide-react';
import type { ReviewAnswerItem } from '../../types';

/**
 * Inline review action buttons rendered after the intake review summary.
 *
 * Displays two pill-style action buttons matching the DropdownSelect pattern:
 * - Submit: Sends "submit" as a chat message to trigger the backend submission
 *   flow (aggregate_fields_tool → submit_intake_tool → adapter). Becomes locked
 *   after clicking to prevent double-submission.
 * - Save as JSON: Downloads all Q&A data as a JSON file to the user's machine.
 *   Stays active after clicking so the user can re-download.
 *
 * @param props.answers - Array of question-answer pairs from the review_actions event.
 * @param props.product - The product name for the download filename.
 * @param props.onSend - Callback to send "submit" as a chat message.
 * @param props.disabled - When true, both buttons are non-interactive.
 * @returns The review actions component.
 */
export function ReviewActions({
  answers,
  product,
  onSend,
  disabled,
}: {
  answers: ReviewAnswerItem[];
  product: string;
  onSend: (text: string) => void;
  disabled: boolean;
}) {
  const [isSubmitted, setIsSubmitted] = useState(false);

  // Once submitted, the Submit button becomes read-only
  const isLocked = isSubmitted;

  /**
   * Handles the Submit button click — sends "submit" as a chat message
   * and locks the button to prevent double-submission.
   */
  function handleSubmit() {
    if (disabled || isLocked) return;
    setIsSubmitted(true);
    onSend('submit');
  }

  /**
   * Handles the Save button click — builds a JSON blob from the answers
   * data and triggers a browser file download.
   */
  function handleSave() {
    if (disabled) return;

    const exportData = {
      product,
      exportedAt: new Date().toISOString(),
      answers: answers.map((a) => ({
        questionId: a.question_id,
        question: a.question_text,
        response: a.response,
        skipped: a.skipped,
      })),
    };

    const blob = new Blob([JSON.stringify(exportData, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;

    // Sanitize the product name for the filename
    const safeName = product.toLowerCase().replace(/[^a-z0-9]+/g, '-');
    link.download = `${safeName}-intake-responses.json`;

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  // Submit button styles — follows DropdownSelect pill pattern
  const submitStyles = isLocked
    ? 'bg-gray-100 text-gray-400 border-gray-200 cursor-default'
    : disabled
      ? 'bg-gray-100 text-gray-400 border-gray-200 cursor-not-allowed'
      : 'bg-[#CC0000] text-white border-[#CC0000] hover:bg-[#A30000] cursor-pointer';

  // Save button stays active unless disabled externally
  const saveStyles = disabled
    ? 'bg-gray-100 text-gray-400 border-gray-200 cursor-not-allowed'
    : 'bg-white text-gray-700 border-gray-300 hover:border-[#CC0000] hover:text-[#CC0000] cursor-pointer';

  return (
    <div
      className="flex flex-wrap gap-3 my-3"
      role="group"
      aria-label="Review actions"
    >
      <button
        onClick={handleSubmit}
        disabled={disabled || isLocked}
        className={`inline-flex items-center gap-2 px-5 py-2 rounded-full border text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-1 ${submitStyles}`}
      >
        <Send size={14} />
        {isLocked ? 'Submitted' : 'Submit'}
      </button>

      <button
        onClick={handleSave}
        disabled={disabled}
        className={`inline-flex items-center gap-2 px-5 py-2 rounded-full border text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-[#CC0000] focus:ring-offset-1 ${saveStyles}`}
      >
        <Download size={14} />
        Save as JSON
      </button>
    </div>
  );
}
