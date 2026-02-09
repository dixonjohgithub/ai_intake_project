import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MultiSelect } from './MultiSelect';

/**
 * Unit tests for the MultiSelect component.
 *
 * Tests cover option rendering, toggle selection, submit behavior,
 * read-only state after submission, disabled state, and accessibility.
 */

const mockOptions = [
  { label: 'Red', value: 'red' },
  { label: 'Blue', value: 'blue' },
  { label: 'Green', value: 'green' },
];

describe('MultiSelect', () => {
  it('renders all options as buttons', () => {
    render(
      <MultiSelect options={mockOptions} onSubmit={vi.fn()} disabled={false} />
    );

    expect(screen.getByText('Red')).toBeInTheDocument();
    expect(screen.getByText('Blue')).toBeInTheDocument();
    expect(screen.getByText('Green')).toBeInTheDocument();
  });

  it('renders the Submit Selection button', () => {
    render(
      <MultiSelect options={mockOptions} onSubmit={vi.fn()} disabled={false} />
    );

    expect(screen.getByText('Submit Selection')).toBeInTheDocument();
  });

  it('toggles chip selection on click', async () => {
    const user = userEvent.setup();
    render(
      <MultiSelect options={mockOptions} onSubmit={vi.fn()} disabled={false} />
    );

    await user.click(screen.getByText('Red'));
    expect(screen.getByText('Red')).toHaveAttribute('aria-pressed', 'true');

    await user.click(screen.getByText('Red'));
    expect(screen.getByText('Red')).toHaveAttribute('aria-pressed', 'false');
  });

  it('allows selecting multiple chips', async () => {
    const user = userEvent.setup();
    render(
      <MultiSelect options={mockOptions} onSubmit={vi.fn()} disabled={false} />
    );

    await user.click(screen.getByText('Red'));
    await user.click(screen.getByText('Green'));

    expect(screen.getByText('Red')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('Blue')).toHaveAttribute('aria-pressed', 'false');
    expect(screen.getByText('Green')).toHaveAttribute('aria-pressed', 'true');
  });

  it('calls onSubmit with selected labels when submit is clicked', async () => {
    const onSubmit = vi.fn();
    const user = userEvent.setup();
    render(
      <MultiSelect options={mockOptions} onSubmit={onSubmit} disabled={false} />
    );

    await user.click(screen.getByText('Red'));
    await user.click(screen.getByText('Blue'));
    await user.click(screen.getByText('Submit Selection'));

    expect(onSubmit).toHaveBeenCalledWith(
      expect.arrayContaining(['Red', 'Blue'])
    );
    expect(onSubmit.mock.calls[0][0]).toHaveLength(2);
  });

  it('becomes read-only after submission', async () => {
    const user = userEvent.setup();
    render(
      <MultiSelect options={mockOptions} onSubmit={vi.fn()} disabled={false} />
    );

    await user.click(screen.getByText('Red'));
    await user.click(screen.getByText('Submit Selection'));

    // All chips should be disabled
    expect(screen.getByText('Red')).toBeDisabled();
    expect(screen.getByText('Blue')).toBeDisabled();
    expect(screen.getByText('Green')).toBeDisabled();

    // Submit button should be hidden after submission
    expect(screen.queryByText('Submit Selection')).not.toBeInTheDocument();
  });

  it('disables the submit button when no chips are selected', () => {
    render(
      <MultiSelect options={mockOptions} onSubmit={vi.fn()} disabled={false} />
    );

    expect(screen.getByText('Submit Selection')).toBeDisabled();
  });

  it('does not call onSubmit when disabled', async () => {
    const onSubmit = vi.fn();
    const user = userEvent.setup();
    render(
      <MultiSelect options={mockOptions} onSubmit={onSubmit} disabled={true} />
    );

    await user.click(screen.getByText('Red'));
    await user.click(screen.getByText('Submit Selection'));

    expect(onSubmit).not.toHaveBeenCalled();
  });

  it('has a group role with an accessible label', () => {
    render(
      <MultiSelect options={mockOptions} onSubmit={vi.fn()} disabled={false} />
    );

    expect(screen.getByRole('group')).toHaveAttribute(
      'aria-label',
      'Select one or more options'
    );
  });
});
