import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StepContextBanner } from './StepContextBanner';

/**
 * Unit tests for the StepContextBanner component.
 *
 * Tests cover step info rendering, description display,
 * and absence of description when not provided.
 */
describe('StepContextBanner', () => {
  it('renders the step number, total, and name', () => {
    render(
      <StepContextBanner
        stepNumber={2}
        totalSteps={4}
        stepName="Project Details"
      />
    );

    expect(
      screen.getByText('Step 2 of 4: Project Details')
    ).toBeInTheDocument();
  });

  it('renders the description when provided', () => {
    render(
      <StepContextBanner
        stepNumber={1}
        totalSteps={3}
        stepName="Overview"
        stepDescription="Provide basic project information"
      />
    );

    expect(
      screen.getByText('Provide basic project information')
    ).toBeInTheDocument();
  });

  it('does not render description text when not provided', () => {
    const { container } = render(
      <StepContextBanner
        stepNumber={1}
        totalSteps={3}
        stepName="Overview"
      />
    );

    // Only the step title paragraph should exist, not a description paragraph
    const paragraphs = container.querySelectorAll('p');
    expect(paragraphs).toHaveLength(1);
  });

  it('has a red left border accent', () => {
    const { container } = render(
      <StepContextBanner
        stepNumber={1}
        totalSteps={3}
        stepName="Overview"
      />
    );

    const banner = container.firstElementChild;
    expect(banner?.className).toContain('border-l-4');
    expect(banner?.className).toContain('border-l-[#CC0000]');
  });
});
