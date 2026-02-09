import { Check } from 'lucide-react';
import type { StepStatus } from '../../types';

/**
 * Horizontal stepper showing intake step progress.
 *
 * Renders numbered circles connected by horizontal lines inside a white
 * rounded card with a light shadow. Active step uses brand red with a
 * pulse animation, completed steps show a red checkmark, and upcoming
 * steps are light gray. Labels are abbreviated on tablet and the entire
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
    <div className="hidden md:block px-6 py-4">
      {/* White card container with rounded corners and shadow — matches legacy design */}
      <nav
        className="flex items-center justify-center py-3 px-4 bg-white rounded-xl shadow-[0_2px_8px_rgba(0,0,0,0.08)]"
        aria-label="Intake steps"
      >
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
                {/* Step label below the circle */}
                <span
                  className={`mt-1 text-xs text-center whitespace-nowrap ${
                    isActive
                      ? 'font-bold text-[#CC0000]'
                      : isCompleted
                        ? 'font-medium text-gray-700'
                        : 'text-gray-400'
                  }`}
                >
                  {step.name}
                </span>
              </div>
              {/* Connecting line between steps */}
              {!isLast && (
                <div
                  className={`w-8 lg:w-16 h-0.5 mx-1 ${
                    isCompleted ? 'bg-[#CC0000]' : 'bg-[#e0e0e0]'
                  }`}
                />
              )}
            </div>
          );
        })}
      </nav>
    </div>
  );
}

/**
 * Individual step circle with number or checkmark.
 *
 * Completed steps show a filled red circle with a white checkmark.
 * The active step has a white background with a red border and a
 * subtle pulse glow animation. Pending steps are light gray.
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
      <div className="w-8 h-8 rounded-full bg-[#CC0000] border-2 border-[#CC0000] flex items-center justify-center">
        <Check size={16} className="text-white" />
      </div>
    );
  }

  if (isActive) {
    return (
      <div className="w-8 h-8 rounded-full bg-white border-2 border-[#CC0000] flex items-center justify-center shadow-[0_0_0_4px_rgba(204,0,0,0.15)] scale-110">
        <span className="text-[#CC0000] text-sm font-bold">{stepNumber}</span>
      </div>
    );
  }

  // Pending step — light gray background with gray border
  return (
    <div className="w-8 h-8 rounded-full bg-[#f5f5f5] border-2 border-[#e0e0e0] flex items-center justify-center">
      <span className="text-gray-400 text-sm font-semibold">{stepNumber}</span>
    </div>
  );
}
