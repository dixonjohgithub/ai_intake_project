import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SearchBar } from './SearchBar';

/**
 * Unit tests for the SearchBar component.
 *
 * Tests cover input rendering, placeholder text, clear button visibility,
 * onChange callback, and ARIA labeling.
 */
describe('SearchBar', () => {
  it('renders the search input with placeholder', () => {
    render(<SearchBar value="" onChange={vi.fn()} />);

    expect(
      screen.getByPlaceholderText('Search intakes...')
    ).toBeInTheDocument();
  });

  it('has the correct aria-label', () => {
    render(<SearchBar value="" onChange={vi.fn()} />);

    expect(screen.getByLabelText('Search intakes')).toBeInTheDocument();
  });

  it('calls onChange when user types', async () => {
    const onChange = vi.fn();
    const user = userEvent.setup();
    render(<SearchBar value="" onChange={onChange} />);

    await user.type(screen.getByLabelText('Search intakes'), 'gen');

    expect(onChange).toHaveBeenCalledTimes(3);
    expect(onChange).toHaveBeenLastCalledWith('n');
  });

  it('does not show clear button when value is empty', () => {
    render(<SearchBar value="" onChange={vi.fn()} />);

    expect(screen.queryByLabelText('Clear search')).not.toBeInTheDocument();
  });

  it('shows clear button when value is non-empty', () => {
    render(<SearchBar value="gen" onChange={vi.fn()} />);

    expect(screen.getByLabelText('Clear search')).toBeInTheDocument();
  });

  it('calls onChange with empty string when clear button is clicked', async () => {
    const onChange = vi.fn();
    const user = userEvent.setup();
    render(<SearchBar value="gen" onChange={onChange} />);

    await user.click(screen.getByLabelText('Clear search'));

    expect(onChange).toHaveBeenCalledWith('');
  });
});
