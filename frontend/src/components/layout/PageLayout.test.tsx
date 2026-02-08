import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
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
      <PageLayout>
        <div data-testid="child-content">Page content here</div>
      </PageLayout>
    );

    expect(screen.getByTestId('child-content')).toBeInTheDocument();
    expect(screen.getByText('Page content here')).toBeInTheDocument();
  });

  it('renders the header', () => {
    render(
      <PageLayout>
        <div>Content</div>
      </PageLayout>
    );

    expect(
      screen.getByText('Welcome to the AI Intake Assistant')
    ).toBeInTheDocument();
  });

  it('renders the footer', () => {
    render(
      <PageLayout>
        <div>Content</div>
      </PageLayout>
    );

    expect(
      screen.getByText('© 2026 Company Name. All rights reserved.')
    ).toBeInTheDocument();
  });

  it('renders children inside a main element', () => {
    render(
      <PageLayout>
        <div>Content</div>
      </PageLayout>
    );

    const mainElement = screen.getByRole('main');
    expect(mainElement).toBeInTheDocument();
    expect(mainElement).toHaveTextContent('Content');
  });
});
