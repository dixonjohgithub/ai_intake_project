import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Header } from './Header';

/**
 * Unit tests for the Header component.
 *
 * Verifies that the header renders the application title text and
 * uses the correct semantic element.
 */
describe('Header', () => {
  it('renders the application title', () => {
    render(<Header />);
    expect(
      screen.getByText('Welcome to the AI Intake Assistant')
    ).toBeInTheDocument();
  });

  it('renders as a header element', () => {
    render(<Header />);
    const headerElement = screen.getByRole('banner');
    expect(headerElement).toBeInTheDocument();
  });
});
