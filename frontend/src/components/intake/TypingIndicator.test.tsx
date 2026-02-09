import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { TypingIndicator } from './TypingIndicator';

/**
 * Unit tests for the TypingIndicator component.
 *
 * Tests cover the bouncing dots animation and screen reader
 * accessibility text. No role label is rendered (ChatGPT/Claude.ai pattern).
 */
describe('TypingIndicator', () => {
  it('renders three animated dots', () => {
    const { container } = render(<TypingIndicator />);

    const dots = container.querySelectorAll('.animate-bounce');
    expect(dots).toHaveLength(3);
  });

  it('includes screen reader text for accessibility', () => {
    render(<TypingIndicator />);

    expect(
      screen.getByText('CT Intake Assistant is thinking')
    ).toBeInTheDocument();
  });

  it('does not render a visible role label', () => {
    render(<TypingIndicator />);

    // ChatGPT/Claude.ai pattern: no visible labels
    expect(
      screen.queryByText('CT INTAKE ASSISTANT')
    ).not.toBeInTheDocument();
  });
});
