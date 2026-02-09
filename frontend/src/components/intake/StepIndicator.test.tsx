import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StepIndicator } from './StepIndicator';
import type { StepStatus } from '../../types';

/**
 * Unit tests for the StepIndicator component.
 *
 * Tests cover rendering steps with completed, active, and upcoming states,
 * empty state handling, and step label display.
 */

const mockSteps: StepStatus[] = [
  { id: 'overview', name: 'Overview', status: 'completed' },
  { id: 'details', name: 'Project Details', status: 'active' },
  { id: 'review', name: 'Review', status: 'upcoming' },
];

describe('StepIndicator', () => {
  it('renders all step labels', () => {
    render(<StepIndicator steps={mockSteps} currentStepIndex={1} />);

    expect(screen.getByText('Overview')).toBeInTheDocument();
    expect(screen.getByText('Project Details')).toBeInTheDocument();
    expect(screen.getByText('Review')).toBeInTheDocument();
  });

  it('renders a checkmark for completed steps', () => {
    const { container } = render(
      <StepIndicator steps={mockSteps} currentStepIndex={1} />
    );

    // Completed step has a filled red circle with checkmark
    const redFilledCircles = container.querySelectorAll('.bg-\\[\\#CC0000\\].rounded-full');
    expect(redFilledCircles).toHaveLength(1);
  });

  it('renders brand red border for the active step', () => {
    const { container } = render(
      <StepIndicator steps={mockSteps} currentStepIndex={1} />
    );

    // Active step uses white bg with red border and scale
    const activeCircles = container.querySelectorAll('.bg-white.border-2.border-\\[\\#CC0000\\]');
    expect(activeCircles).toHaveLength(1);

    // Active step displays the step number, not a checkmark
    const activeStepText = screen.getByText('2');
    expect(activeStepText).toBeInTheDocument();
  });

  it('renders light gray circle for upcoming steps', () => {
    const { container } = render(
      <StepIndicator steps={mockSteps} currentStepIndex={1} />
    );

    // Pending steps use light gray background
    const grayCircles = container.querySelectorAll('.bg-\\[\\#f5f5f5\\]');
    expect(grayCircles).toHaveLength(1);
  });

  it('applies bold styling to the active step label', () => {
    render(<StepIndicator steps={mockSteps} currentStepIndex={1} />);

    const activeLabel = screen.getByText('Project Details');
    expect(activeLabel.className).toContain('font-bold');
  });

  it('renders nothing when steps array is empty', () => {
    const { container } = render(
      <StepIndicator steps={[]} currentStepIndex={0} />
    );

    expect(container.firstChild).toBeNull();
  });
});
