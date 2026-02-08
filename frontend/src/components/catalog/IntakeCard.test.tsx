import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { IntakeCard } from './IntakeCard';

/**
 * Unit tests for the IntakeCard component.
 *
 * Tests cover enabled/disabled rendering states, click behavior,
 * accessibility attributes, and question count display.
 */

const defaultProps = {
  id: 'genai_idea',
  product: 'Submit a Gen AI Idea',
  description: 'Propose use cases for generative AI',
  icon: 'sparkles',
  enabled: true,
  questionCount: 8,
  onSelect: vi.fn(),
};

describe('IntakeCard', () => {
  it('renders product name and description', () => {
    render(<IntakeCard {...defaultProps} />);

    expect(screen.getByText('Submit a Gen AI Idea')).toBeInTheDocument();
    expect(
      screen.getByText('Propose use cases for generative AI')
    ).toBeInTheDocument();
  });

  it('renders question count badge', () => {
    render(<IntakeCard {...defaultProps} />);

    expect(screen.getByText('8 questions')).toBeInTheDocument();
  });

  it('does not render question count badge when count is 0', () => {
    render(<IntakeCard {...defaultProps} questionCount={0} />);

    expect(screen.queryByText(/questions/)).not.toBeInTheDocument();
  });

  describe('enabled state', () => {
    it('calls onSelect with the card ID when clicked', async () => {
      const onSelect = vi.fn();
      const user = userEvent.setup();
      render(<IntakeCard {...defaultProps} onSelect={onSelect} />);

      await user.click(screen.getByRole('button'));

      expect(onSelect).toHaveBeenCalledWith('genai_idea');
    });

    it('has tabIndex 0 for keyboard navigation', () => {
      render(<IntakeCard {...defaultProps} />);

      expect(screen.getByRole('button')).toHaveAttribute('tabindex', '0');
    });

    it('sets aria-disabled to false', () => {
      render(<IntakeCard {...defaultProps} />);

      expect(screen.getByRole('button')).toHaveAttribute(
        'aria-disabled',
        'false'
      );
    });

    it('does not show Coming Soon badge', () => {
      render(<IntakeCard {...defaultProps} />);

      expect(screen.queryByText('Coming Soon')).not.toBeInTheDocument();
    });
  });

  describe('disabled state', () => {
    it('does not call onSelect when clicked', async () => {
      const onSelect = vi.fn();
      const user = userEvent.setup();
      render(
        <IntakeCard {...defaultProps} enabled={false} onSelect={onSelect} />
      );

      await user.click(screen.getByRole('button'));

      expect(onSelect).not.toHaveBeenCalled();
    });

    it('shows Coming Soon badge', () => {
      render(<IntakeCard {...defaultProps} enabled={false} />);

      expect(screen.getByText('Coming Soon')).toBeInTheDocument();
    });

    it('sets aria-disabled to true', () => {
      render(<IntakeCard {...defaultProps} enabled={false} />);

      expect(screen.getByRole('button')).toHaveAttribute(
        'aria-disabled',
        'true'
      );
    });

    it('has tabIndex -1 to exclude from tab order', () => {
      render(<IntakeCard {...defaultProps} enabled={false} />);

      expect(screen.getByRole('button')).toHaveAttribute('tabindex', '-1');
    });
  });
});
