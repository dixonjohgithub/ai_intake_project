import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ProgressBar } from './ProgressBar';

/**
 * Unit tests for the ProgressBar component.
 *
 * Tests cover label rendering, fill percentage, ARIA attributes,
 * and edge cases like zero total questions.
 */
describe('ProgressBar', () => {
  it('renders step labels', () => {
    render(
      <ProgressBar
        currentStep={2}
        totalSteps={4}
        stepName="Project Details"
        questionsAnswered={3}
        totalQuestions={8}
      />
    );

    expect(screen.getByText('Step 2 of 4')).toBeInTheDocument();
    expect(screen.getByText('Project Details')).toBeInTheDocument();
  });

  it('renders the question count text', () => {
    render(
      <ProgressBar
        currentStep={1}
        totalSteps={3}
        stepName="Overview"
        questionsAnswered={2}
        totalQuestions={10}
      />
    );

    expect(screen.getByText('2 of 10 questions answered')).toBeInTheDocument();
  });

  it('sets correct ARIA attributes on the progress bar', () => {
    render(
      <ProgressBar
        currentStep={1}
        totalSteps={3}
        stepName="Overview"
        questionsAnswered={5}
        totalQuestions={10}
      />
    );

    const progressbar = screen.getByRole('progressbar');
    expect(progressbar).toHaveAttribute('aria-valuenow', '5');
    expect(progressbar).toHaveAttribute('aria-valuemin', '0');
    expect(progressbar).toHaveAttribute('aria-valuemax', '10');
  });

  it('renders correct fill percentage', () => {
    const { container } = render(
      <ProgressBar
        currentStep={1}
        totalSteps={3}
        stepName="Overview"
        questionsAnswered={3}
        totalQuestions={10}
      />
    );

    // The fill div inside the progressbar should have width: 30%
    const progressbar = screen.getByRole('progressbar');
    const fillDiv = progressbar.firstElementChild as HTMLElement;
    expect(fillDiv.style.width).toBe('30%');
  });

  it('handles zero total questions without crashing', () => {
    const { container } = render(
      <ProgressBar
        currentStep={1}
        totalSteps={1}
        stepName="Loading"
        questionsAnswered={0}
        totalQuestions={0}
      />
    );

    const progressbar = screen.getByRole('progressbar');
    const fillDiv = progressbar.firstElementChild as HTMLElement;
    expect(fillDiv.style.width).toBe('0%');
  });
});
