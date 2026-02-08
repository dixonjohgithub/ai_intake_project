import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { StepIndicator } from './intake/StepIndicator';
import { IntakeCard } from './catalog/IntakeCard';
import { SearchBar } from './catalog/SearchBar';
import { ChatInput } from './intake/ChatInput';
import { DropdownSelect } from './intake/DropdownSelect';
import type { StepStatus } from '../types';

/**
 * Accessibility tests for the intake system frontend.
 *
 * Verifies ARIA attributes, keyboard navigation, focus indicators,
 * and disabled element behavior across key components.
 */

const mockSteps: StepStatus[] = [
  { id: 'overview', name: 'Overview', status: 'completed' },
  { id: 'details', name: 'Project Details', status: 'active' },
  { id: 'review', name: 'Review', status: 'upcoming' },
];

describe('Accessibility', () => {
  describe('StepIndicator ARIA', () => {
    it('renders as a nav element with aria-label', () => {
      render(<StepIndicator steps={mockSteps} currentStepIndex={1} />);

      const nav = screen.getByRole('navigation', { name: 'Intake steps' });
      expect(nav).toBeInTheDocument();
    });

    it('sets aria-current="step" only on the active step', () => {
      const { container } = render(
        <StepIndicator steps={mockSteps} currentStepIndex={1} />
      );

      const stepsWithAriaCurrent = container.querySelectorAll('[aria-current="step"]');
      expect(stepsWithAriaCurrent).toHaveLength(1);

      // The active step (index 1) should contain "Project Details"
      expect(stepsWithAriaCurrent[0]).toHaveTextContent('Project Details');
    });

    it('does not set aria-current on non-active steps', () => {
      const { container } = render(
        <StepIndicator steps={mockSteps} currentStepIndex={1} />
      );

      // "Overview" step should not have aria-current
      const overviewLabel = screen.getByText('Overview');
      const overviewStep = overviewLabel.closest('[class*="flex items-center"]');
      expect(overviewStep).not.toHaveAttribute('aria-current');
    });
  });

  describe('IntakeCard keyboard navigation', () => {
    const cardProps = {
      id: 'test-card',
      product: 'Test Intake',
      description: 'A test intake description',
      icon: 'sparkles',
      enabled: true,
      questionCount: 5,
      onSelect: vi.fn(),
    };

    it('activates on Enter key press', async () => {
      const onSelect = vi.fn();
      const user = userEvent.setup();
      render(<IntakeCard {...cardProps} onSelect={onSelect} />);

      const card = screen.getByRole('button');
      card.focus();
      await user.keyboard('{Enter}');

      expect(onSelect).toHaveBeenCalledWith('test-card');
    });

    it('activates on Space key press', async () => {
      const onSelect = vi.fn();
      const user = userEvent.setup();
      render(<IntakeCard {...cardProps} onSelect={onSelect} />);

      const card = screen.getByRole('button');
      card.focus();
      await user.keyboard(' ');

      expect(onSelect).toHaveBeenCalledWith('test-card');
    });

    it('does not activate disabled card on Enter key', async () => {
      const onSelect = vi.fn();
      const user = userEvent.setup();
      render(<IntakeCard {...cardProps} enabled={false} onSelect={onSelect} />);

      const card = screen.getByRole('button');
      card.focus();
      await user.keyboard('{Enter}');

      expect(onSelect).not.toHaveBeenCalled();
    });

    it('has aria-label with product name for enabled cards', () => {
      render(<IntakeCard {...cardProps} />);

      expect(screen.getByRole('button')).toHaveAttribute(
        'aria-label',
        'Test Intake'
      );
    });

    it('has aria-label with "Coming Soon" suffix for disabled cards', () => {
      render(<IntakeCard {...cardProps} enabled={false} />);

      expect(screen.getByRole('button')).toHaveAttribute(
        'aria-label',
        'Test Intake — Coming Soon'
      );
    });
  });

  describe('SearchBar accessibility', () => {
    it('has aria-label on the search input', () => {
      render(<SearchBar value="" onChange={vi.fn()} />);

      expect(screen.getByRole('textbox')).toHaveAttribute(
        'aria-label',
        'Search intakes'
      );
    });

    it('has aria-label on the clear button', async () => {
      render(<SearchBar value="test" onChange={vi.fn()} />);

      expect(screen.getByRole('button')).toHaveAttribute(
        'aria-label',
        'Clear search'
      );
    });
  });

  describe('ChatInput accessibility', () => {
    it('has aria-label on the textarea', () => {
      render(<ChatInput onSend={vi.fn()} disabled={false} />);

      expect(screen.getByRole('textbox')).toHaveAttribute(
        'aria-label',
        'Chat message input'
      );
    });

    it('has aria-label on the send button', () => {
      render(<ChatInput onSend={vi.fn()} disabled={false} />);

      expect(screen.getByRole('button')).toHaveAttribute(
        'aria-label',
        'Send message'
      );
    });
  });

  describe('DropdownSelect accessibility', () => {
    const options = [
      { label: 'Option A', value: 'a' },
      { label: 'Option B', value: 'b' },
    ];

    it('has role="group" with aria-label', () => {
      render(
        <DropdownSelect options={options} onSelect={vi.fn()} disabled={false} />
      );

      expect(screen.getByRole('group')).toHaveAttribute(
        'aria-label',
        'Select an option'
      );
    });

    it('sets aria-pressed on selected option', async () => {
      const user = userEvent.setup();
      render(
        <DropdownSelect options={options} onSelect={vi.fn()} disabled={false} />
      );

      await user.click(screen.getByText('Option A'));

      expect(screen.getByText('Option A')).toHaveAttribute('aria-pressed', 'true');
      expect(screen.getByText('Option B')).toHaveAttribute('aria-pressed', 'false');
    });
  });

  describe('focus indicators', () => {
    it('IntakeCard has focus ring classes', () => {
      render(
        <IntakeCard
          id="test"
          product="Test"
          description="desc"
          icon="sparkles"
          enabled={true}
          questionCount={1}
          onSelect={vi.fn()}
        />
      );

      const card = screen.getByRole('button');
      expect(card.className).toContain('focus:ring-2');
    });

    it('ChatInput send button has focus ring classes', () => {
      render(<ChatInput onSend={vi.fn()} disabled={false} />);

      const button = screen.getByRole('button');
      expect(button.className).toContain('focus:ring-2');
    });

    it('DropdownSelect pills have focus ring classes', () => {
      render(
        <DropdownSelect
          options={[{ label: 'Opt', value: 'opt' }]}
          onSelect={vi.fn()}
          disabled={false}
        />
      );

      const pill = screen.getByText('Opt');
      expect(pill.className).toContain('focus:ring-2');
    });
  });
});
