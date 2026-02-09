import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Header } from './Header';

/**
 * Unit tests for the Header component.
 *
 * Verifies that the header renders the application title, Wells Fargo logo
 * link to home, and uses the correct semantic element.
 */
describe('Header', () => {
  it('renders the application title in the nav bar', () => {
    render(
      <MemoryRouter>
        <Header />
      </MemoryRouter>
    );
    expect(screen.getByText('CT Intake Platform')).toBeInTheDocument();
  });

  it('renders as a header element', () => {
    render(
      <MemoryRouter>
        <Header />
      </MemoryRouter>
    );
    const headerElement = screen.getByRole('banner');
    expect(headerElement).toBeInTheDocument();
  });

  it('logo links to the home page', () => {
    render(
      <MemoryRouter>
        <Header />
      </MemoryRouter>
    );
    const link = screen.getByLabelText('Go to home page');
    expect(link).toHaveAttribute('href', '/');
  });
});
