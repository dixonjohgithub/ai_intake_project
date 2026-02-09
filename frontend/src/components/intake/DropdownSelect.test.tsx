import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DropdownSelect } from './DropdownSelect';

/**
 * Unit tests for the DropdownSelect component.
 *
 * Tests cover option rendering, selection behavior, read-only state
 * after selection, disabled state, and accessibility attributes.
 */

const mockOptions = [
  { label: 'Option A', value: 'a' },
  { label: 'Option B', value: 'b' },
  { label: 'Option C', value: 'c' },
];

describe('DropdownSelect', () => {
  it('renders all options as buttons', () => {
    render(
      <DropdownSelect options={mockOptions} onSelect={vi.fn()} disabled={false} />
    );

    expect(screen.getByText('Option A')).toBeInTheDocument();
    expect(screen.getByText('Option B')).toBeInTheDocument();
    expect(screen.getByText('Option C')).toBeInTheDocument();
  });

  it('calls onSelect with the clicked option label', async () => {
    const onSelect = vi.fn();
    const user = userEvent.setup();
    render(
      <DropdownSelect options={mockOptions} onSelect={onSelect} disabled={false} />
    );

    await user.click(screen.getByText('Option B'));

    expect(onSelect).toHaveBeenCalledWith('Option B');
  });

  it('highlights the selected pill with aria-pressed', async () => {
    const user = userEvent.setup();
    render(
      <DropdownSelect options={mockOptions} onSelect={vi.fn()} disabled={false} />
    );

    await user.click(screen.getByText('Option A'));

    expect(screen.getByText('Option A')).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByText('Option B')).toHaveAttribute('aria-pressed', 'false');
  });

  it('disables all pills after a selection is made', async () => {
    const user = userEvent.setup();
    render(
      <DropdownSelect options={mockOptions} onSelect={vi.fn()} disabled={false} />
    );

    await user.click(screen.getByText('Option A'));

    expect(screen.getByText('Option A')).toBeDisabled();
    expect(screen.getByText('Option B')).toBeDisabled();
    expect(screen.getByText('Option C')).toBeDisabled();
  });

  it('does not call onSelect again after already selected', async () => {
    const onSelect = vi.fn();
    const user = userEvent.setup();
    render(
      <DropdownSelect options={mockOptions} onSelect={onSelect} disabled={false} />
    );

    await user.click(screen.getByText('Option A'));
    await user.click(screen.getByText('Option B'));

    expect(onSelect).toHaveBeenCalledTimes(1);
    expect(onSelect).toHaveBeenCalledWith('Option A');
  });

  it('does not call onSelect when disabled', async () => {
    const onSelect = vi.fn();
    const user = userEvent.setup();
    render(
      <DropdownSelect options={mockOptions} onSelect={onSelect} disabled={true} />
    );

    await user.click(screen.getByText('Option A'));

    expect(onSelect).not.toHaveBeenCalled();
  });

  it('has a group role with an accessible label', () => {
    render(
      <DropdownSelect options={mockOptions} onSelect={vi.fn()} disabled={false} />
    );

    expect(screen.getByRole('group')).toHaveAttribute(
      'aria-label',
      'Select an option'
    );
  });
});
