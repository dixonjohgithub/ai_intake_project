import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { PageLayout } from './PageLayout';

/**
 * Unit tests for the PageLayout component.
 *
 * Verifies that the layout renders children between the header and
 * footer, and that both the header and footer are present.
 */
describe('PageLayout', () => {
  it('renders children between header and footer', () => {
    render(
      <MemoryRouter>
        <PageLayout>
          <div data-testid="child-content">Page content here</div>
        </PageLayout>
      </MemoryRouter>
    );

    expect(screen.getByTestId('child-content')).toBeInTheDocument();
    expect(screen.getByText('Page content here')).toBeInTheDocument();
  });

  it('renders the header', () => {
    render(
      <MemoryRouter>
        <PageLayout>
          <div>Content</div>
        </PageLayout>
      </MemoryRouter>
    );

    expect(
      screen.getByText('CT Intake Platform')
    ).toBeInTheDocument();
  });

  it('renders the footer', () => {
    render(
      <MemoryRouter>
        <PageLayout>
          <div>Content</div>
        </PageLayout>
      </MemoryRouter>
    );

    expect(
      screen.getByText('© 2026 Company Name. All rights reserved.')
    ).toBeInTheDocument();
  });

  it('renders children inside a main element', () => {
    render(
      <MemoryRouter>
        <PageLayout>
          <div>Content</div>
        </PageLayout>
      </MemoryRouter>
    );

    const mainElement = screen.getByRole('main');
    expect(mainElement).toBeInTheDocument();
    expect(mainElement).toHaveTextContent('Content');
  });
});
