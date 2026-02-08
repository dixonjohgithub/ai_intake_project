import { Check } from 'lucide-react';
import type { StepStatus } from '../../types';

/**
 * Horizontal stepper showing intake step progress.
 *
 * Renders numbered circles connected by horizontal lines. Active step
 * uses brand red, completed steps show a green checkmark, and upcoming
 * steps are gray. Labels are abbreviated on tablet and the entire
 * component is hidden on mobile (ProgressBar provides step info there).
 *
 * @param props.steps - Array of steps with id, name, and status.
 * @param props.currentStepIndex - The zero-based index of the active step.
 * @returns The step indicator component.
 */
export function StepIndicator({
  steps,
  currentStepIndex,
}: {
  steps: StepStatus[];
  currentStepIndex: number;
}) {
  if (steps.length === 0) return null;

  return (
    <nav className="hidden md:flex items-center justify-center py-4 px-6" aria-label="Intake steps">
      {steps.map((step, index) => {
        const isActive = index === currentStepIndex;
        const isCompleted = step.status === 'completed';
        const isLast = index === steps.length - 1;

        return (
          <div key={step.id} className="flex items-center" aria-current={isActive ? 'step' : undefined}>
            <div className="flex flex-col items-center">
              <StepCircle
                stepNumber={index + 1}
                isActive={isActive}
                isCompleted={isCompleted}
              />
              {/* Full label on large screens, abbreviated on medium */}
              <span
                className={`mt-1 text-xs max-w-[80px] text-center truncate ${
                  isActive
                    ? 'font-bold text-[#CC0000]'
                    : 'text-gray-500'
                }`}
              >
                {step.name}
              </span>
            </div>
            {/* Connecting line between steps */}
            {!isLast && (
              <div
                className={`w-8 lg:w-16 h-0.5 mx-1 ${
                  isCompleted ? 'bg-green-500' : 'bg-gray-300'
                }`}
              />
            )}
          </div>
        );
      })}
    </nav>
  );
}

/**
 * Individual step circle with number or checkmark.
 *
 * @param props.stepNumber - The 1-based step number to display.
 * @param props.isActive - Whether this is the currently active step.
 * @param props.isCompleted - Whether this step has been completed.
 * @returns The step circle element.
 */
function StepCircle({
  stepNumber,
  isActive,
  isCompleted,
}: {
  stepNumber: number;
  isActive: boolean;
  isCompleted: boolean;
}) {
  if (isCompleted) {
    return (
      <div className="w-8 h-8 rounded-full bg-green-500 flex items-center justify-center">
        <Check size={16} className="text-white" />
      </div>
    );
  }

  if (isActive) {
    return (
      <div className="w-8 h-8 rounded-full bg-[#CC0000] flex items-center justify-center">
        <span className="text-white text-sm font-bold">{stepNumber}</span>
      </div>
    );
  }

  return (
    <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center">
      <span className="text-gray-500 text-sm">{stepNumber}</span>
    </div>
  );
}
