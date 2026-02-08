import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ChatWindow } from './ChatWindow';
import type { Message } from '../../types';

/**
 * Unit tests for error handling and submission display in ChatWindow.
 *
 * Tests cover inline error display, retryable error with Retry button,
 * non-retryable error without Retry button, submission success rendering,
 * and hiding the chat input after submission.
 */

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return { ...actual, useNavigate: () => vi.fn() };
});

const baseMessages: Message[] = [
  { role: 'user', content: 'Hello', timestamp: '10:00 AM' },
  { role: 'assistant', content: 'Welcome!', timestamp: '10:00 AM' },
];

describe('ChatWindow error handling', () => {
  it('displays an error message when error prop is set', () => {
    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={false}
          onSend={vi.fn()}
          submissionResult={null}
          error="Something went wrong"
          errorRetryable={false}
          onRetry={vi.fn()}
        />
      </MemoryRouter>
    );

    expect(screen.getByText('Something went wrong')).toBeInTheDocument();
    expect(screen.getByRole('alert')).toBeInTheDocument();
  });

  it('shows a Retry button when error is retryable', () => {
    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={false}
          onSend={vi.fn()}
          submissionResult={null}
          error="Agent failed"
          errorRetryable={true}
          onRetry={vi.fn()}
        />
      </MemoryRouter>
    );

    expect(screen.getByText('Retry')).toBeInTheDocument();
  });

  it('does not show Retry button when error is not retryable', () => {
    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={false}
          onSend={vi.fn()}
          submissionResult={null}
          error="Fatal error"
          errorRetryable={false}
          onRetry={vi.fn()}
        />
      </MemoryRouter>
    );

    expect(screen.queryByText('Retry')).not.toBeInTheDocument();
  });

  it('calls onRetry when Retry button is clicked', () => {
    const onRetry = vi.fn();

    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={false}
          onSend={vi.fn()}
          submissionResult={null}
          error="Agent failed"
          errorRetryable={true}
          onRetry={onRetry}
        />
      </MemoryRouter>
    );

    fireEvent.click(screen.getByText('Retry'));
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it('does not show error while streaming', () => {
    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={true}
          onSend={vi.fn()}
          submissionResult={null}
          error="Connection lost"
          errorRetryable={false}
          onRetry={vi.fn()}
        />
      </MemoryRouter>
    );

    expect(screen.queryByText('Connection lost')).not.toBeInTheDocument();
  });
});

describe('ChatWindow submission success', () => {
  it('renders SubmissionSuccess when submissionResult is present', () => {
    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={false}
          onSend={vi.fn()}
          submissionResult={{ ticketId: 'PROJ-789', ticketUrl: 'https://jira.example.com/PROJ-789' }}
          error={null}
          errorRetryable={false}
          onRetry={vi.fn()}
        />
      </MemoryRouter>
    );

    expect(screen.getByText('Your intake has been submitted!')).toBeInTheDocument();
    expect(screen.getByText('PROJ-789')).toBeInTheDocument();
  });

  it('hides ChatInput when submission is complete', () => {
    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={false}
          onSend={vi.fn()}
          submissionResult={{ ticketId: 'PROJ-789', ticketUrl: 'https://jira.example.com/PROJ-789' }}
          error={null}
          errorRetryable={false}
          onRetry={vi.fn()}
        />
      </MemoryRouter>
    );

    // ChatInput renders a textarea — it should be absent after submission
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
  });

  it('shows ChatInput when no submission result', () => {
    render(
      <MemoryRouter>
        <ChatWindow
          messages={baseMessages}
          isStreaming={false}
          onSend={vi.fn()}
          submissionResult={null}
          error={null}
          errorRetryable={false}
          onRetry={vi.fn()}
        />
      </MemoryRouter>
    );

    expect(screen.getByRole('textbox')).toBeInTheDocument();
  });
});
