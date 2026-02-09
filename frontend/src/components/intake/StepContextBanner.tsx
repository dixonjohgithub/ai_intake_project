/**
 * Banner displaying the current step context at the top of the chat area.
 *
 * Shows a red-accented left border with the step number, name, and
 * optional description. Helps the user understand which section of the
 * intake they are currently completing.
 *
 * @param props.stepNumber - The 1-based step number.
 * @param props.totalSteps - The total number of steps.
 * @param props.stepName - The name of the current step.
 * @param props.stepDescription - Optional description of the step's purpose.
 * @returns The step context banner component.
 */
export function StepContextBanner({
  stepNumber,
  totalSteps,
  stepName,
  stepDescription,
}: {
  stepNumber: number;
  totalSteps: number;
  stepName: string;
  stepDescription?: string;
}) {
  return (
    <div className="border-l-4 border-l-[#CC0000] bg-[#f5f5f5] px-4 py-3 mb-4">
      <p className="text-sm font-bold text-gray-800">
        Step {stepNumber} of {totalSteps}: {stepName}
      </p>
      {stepDescription && (
        <p className="text-xs text-gray-500 mt-0.5">{stepDescription}</p>
      )}
    </div>
  );
}
