import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Footer } from './Footer';

/**
 * Unit tests for the Footer component.
 *
 * Verifies that the footer renders the copyright text and
 * uses the correct semantic element.
 */
describe('Footer', () => {
  it('renders the copyright text', () => {
    render(<Footer />);
    expect(
      screen.getByText('© 2026 Company Name. All rights reserved.')
    ).toBeInTheDocument();
  });

  it('renders as a footer element', () => {
    render(<Footer />);
    const footerElement = screen.getByRole('contentinfo');
    expect(footerElement).toBeInTheDocument();
  });
});
