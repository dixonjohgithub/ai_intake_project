import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ReviewActions } from './ReviewActions';

/**
 * Unit tests for the ReviewActions component.
 *
 * Tests cover button rendering, submit behavior (locks after click),
 * save behavior (triggers file download), disabled state, and accessibility.
 */

const mockAnswers = [
  {
    question_id: 'q1',
    question_text: 'What is the business problem?',
    response: 'We need faster onboarding',
    skipped: false,
  },
  {
    question_id: 'q2',
    question_text: 'What is the timeline?',
    response: 'Skipped',
    skipped: true,
  },
];

describe('ReviewActions', () => {
  it('renders Submit and Save buttons', () => {
    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={vi.fn()}
        disabled={false}
      />
    );

    expect(screen.getByText('Submit')).toBeInTheDocument();
    expect(screen.getByText('Save as JSON')).toBeInTheDocument();
  });

  it('calls onSend with "submit" when Submit is clicked', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={onSend}
        disabled={false}
      />
    );

    await user.click(screen.getByText('Submit'));

    expect(onSend).toHaveBeenCalledWith('submit');
  });

  it('locks Submit button after clicking and shows "Submitted"', async () => {
    const user = userEvent.setup();
    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={vi.fn()}
        disabled={false}
      />
    );

    await user.click(screen.getByText('Submit'));

    expect(screen.getByText('Submitted')).toBeInTheDocument();
    expect(screen.getByText('Submitted')).toBeDisabled();
  });

  it('does not call onSend twice when Submit is clicked twice', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={onSend}
        disabled={false}
      />
    );

    await user.click(screen.getByText('Submit'));
    await user.click(screen.getByText('Submitted'));

    expect(onSend).toHaveBeenCalledTimes(1);
  });

  it('triggers a file download when Save is clicked', async () => {
    const user = userEvent.setup();

    // Mock URL.createObjectURL and URL.revokeObjectURL
    const mockUrl = 'blob:mock-url';
    vi.spyOn(URL, 'createObjectURL').mockReturnValue(mockUrl);
    vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {});

    // Capture the original createElement to avoid infinite recursion
    const originalCreateElement = document.createElement.bind(document);
    const clickSpy = vi.fn();
    vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
      if (tag === 'a') {
        const anchor = originalCreateElement('a');
        anchor.click = clickSpy;
        return anchor;
      }
      return originalCreateElement(tag);
    });

    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={vi.fn()}
        disabled={false}
      />
    );

    await user.click(screen.getByText('Save as JSON'));

    expect(URL.createObjectURL).toHaveBeenCalled();
    expect(clickSpy).toHaveBeenCalled();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith(mockUrl);

    vi.restoreAllMocks();
  });

  it('does not call onSend when disabled', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={onSend}
        disabled={true}
      />
    );

    await user.click(screen.getByText('Submit'));

    expect(onSend).not.toHaveBeenCalled();
  });

  it('disables both buttons when disabled prop is true', () => {
    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={vi.fn()}
        disabled={true}
      />
    );

    expect(screen.getByText('Submit')).toBeDisabled();
    expect(screen.getByText('Save as JSON')).toBeDisabled();
  });

  it('has a group role with an accessible label', () => {
    render(
      <ReviewActions
        answers={mockAnswers}
        product="Test Product"
        onSend={vi.fn()}
        disabled={false}
      />
    );

    expect(screen.getByRole('group')).toHaveAttribute(
      'aria-label',
      'Review actions'
    );
  });
});
