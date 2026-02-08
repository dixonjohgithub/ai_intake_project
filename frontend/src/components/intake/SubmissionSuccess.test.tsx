import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { SubmissionSuccess } from './SubmissionSuccess';

/**
 * Unit tests for the SubmissionSuccess component.
 *
 * Tests cover the success heading, ticket link behavior,
 * body text, and the Back to Home navigation button.
 */

const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return { ...actual, useNavigate: () => mockNavigate };
});

describe('SubmissionSuccess', () => {
  it('renders the success heading', () => {
    render(
      <MemoryRouter>
        <SubmissionSuccess ticketId="PROJ-123" ticketUrl="https://jira.example.com/PROJ-123" />
      </MemoryRouter>
    );

    expect(
      screen.getByText('Your intake has been submitted!')
    ).toBeInTheDocument();
  });

  it('renders the ticket ID as a link', () => {
    render(
      <MemoryRouter>
        <SubmissionSuccess ticketId="PROJ-123" ticketUrl="https://jira.example.com/PROJ-123" />
      </MemoryRouter>
    );

    const link = screen.getByText('PROJ-123');
    expect(link.tagName).toBe('A');
    expect(link).toHaveAttribute('href', 'https://jira.example.com/PROJ-123');
    expect(link).toHaveAttribute('target', '_blank');
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
  });

  it('renders the thank-you body text', () => {
    render(
      <MemoryRouter>
        <SubmissionSuccess ticketId="PROJ-123" ticketUrl="https://jira.example.com/PROJ-123" />
      </MemoryRouter>
    );

    expect(
      screen.getByText('Thank you for your submission. You can close this page.')
    ).toBeInTheDocument();
  });

  it('renders the green checkmark icon', () => {
    const { container } = render(
      <MemoryRouter>
        <SubmissionSuccess ticketId="PROJ-123" ticketUrl="https://jira.example.com/PROJ-123" />
      </MemoryRouter>
    );

    // Lucide icons render as SVG elements with the text-green-500 class
    const svg = container.querySelector('svg.text-green-500');
    expect(svg).toBeInTheDocument();
  });

  it('navigates to home when Back to Home is clicked', () => {
    render(
      <MemoryRouter>
        <SubmissionSuccess ticketId="PROJ-123" ticketUrl="https://jira.example.com/PROJ-123" />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByText('Back to Home'));
    expect(mockNavigate).toHaveBeenCalledWith('/', { replace: true });
  });
});
