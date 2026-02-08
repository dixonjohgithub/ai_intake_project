import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { TypingIndicator } from './TypingIndicator';

/**
 * Unit tests for the TypingIndicator component.
 *
 * Tests cover the AI ASSISTANT label, bouncing dots rendering,
 * and screen reader accessibility text.
 */
describe('TypingIndicator', () => {
  it('renders the AI ASSISTANT label', () => {
    render(<TypingIndicator />);

    expect(screen.getByText('AI ASSISTANT')).toBeInTheDocument();
  });

  it('renders three animated dots', () => {
    const { container } = render(<TypingIndicator />);

    const dots = container.querySelectorAll('.animate-bounce');
    expect(dots).toHaveLength(3);
  });

  it('includes screen reader text for accessibility', () => {
    render(<TypingIndicator />);

    expect(screen.getByText('AI assistant is typing')).toBeInTheDocument();
  });
});
