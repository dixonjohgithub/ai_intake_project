/**
 * Linear progress bar showing intake completion status.
 *
 * Renders a labeled progress bar with step info on the left,
 * step name on the right, and a brand red fill proportional
 * to the number of questions answered. Uses `role="progressbar"`
 * with ARIA attributes for accessibility.
 *
 * @param props.currentStep - The 1-based current step number.
 * @param props.totalSteps - The total number of steps.
 * @param props.stepName - The name of the current step.
 * @param props.questionsAnswered - Number of questions completed so far.
 * @param props.totalQuestions - Total number of questions in the intake.
 * @returns The progress bar component.
 */
export function ProgressBar({
  currentStep,
  totalSteps,
  stepName,
  questionsAnswered,
  totalQuestions,
}: {
  currentStep: number;
  totalSteps: number;
  stepName: string;
  questionsAnswered: number;
  totalQuestions: number;
}) {
  // Prevent division by zero when totalQuestions is 0 (e.g., before session loads)
  const fillPercentage =
    totalQuestions > 0 ? Math.round((questionsAnswered / totalQuestions) * 100) : 0;

  return (
    <div className="px-4 py-3 bg-[#f5f5f5] border-b border-gray-200">
      <div className="flex justify-between items-center mb-1.5">
        <span className="text-xs font-medium text-gray-600">
          Step {currentStep} of {totalSteps}
        </span>
        <span className="text-xs font-medium text-gray-600">{stepName}</span>
      </div>
      <div
        role="progressbar"
        aria-valuenow={questionsAnswered}
        aria-valuemin={0}
        aria-valuemax={totalQuestions}
        aria-label={`${questionsAnswered} of ${totalQuestions} questions answered`}
        className="w-full h-2 bg-gray-200 rounded-full overflow-hidden"
      >
        <div
          className="h-full bg-[#CC0000] rounded-full transition-all duration-300"
          style={{ width: `${fillPercentage}%` }}
        />
      </div>
      <p className="text-xs text-gray-500 mt-1">
        {questionsAnswered} of {totalQuestions} questions answered
      </p>
    </div>
  );
}
