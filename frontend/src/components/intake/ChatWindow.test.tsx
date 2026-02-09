import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ChatWindow } from './ChatWindow';
import type { Message } from '../../types';

/**
 * Unit tests for the ChatWindow component.
 *
 * Tests cover message rendering, typing indicator visibility,
 * accessibility attributes, and input integration.
 */

const mockMessages: Message[] = [
  {
    role: 'assistant',
    content: 'Welcome! What is your project name?',
    timestamp: '10:00 AM',
  },
  {
    role: 'user',
    content: 'My project is called Atlas.',
    timestamp: '10:01 AM',
  },
];

describe('ChatWindow', () => {
  it('renders all messages', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={false}
        onSend={vi.fn()}
        submissionResult={null}
        error={null}
        errorRetryable={false}
        onRetry={vi.fn()}
      />
    );

    expect(
      screen.getByText('Welcome! What is your project name?')
    ).toBeInTheDocument();
    expect(
      screen.getByText('My project is called Atlas.')
    ).toBeInTheDocument();
  });

  it('shows typing indicator when streaming', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={true}
        onSend={vi.fn()}
        submissionResult={null}
        error={null}
        errorRetryable={false}
        onRetry={vi.fn()}
      />
    );

    expect(
      screen.getByText('CT Intake Assistant is thinking')
    ).toBeInTheDocument();
  });

  it('does not show typing indicator when not streaming', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={false}
        onSend={vi.fn()}
        submissionResult={null}
        error={null}
        errorRetryable={false}
        onRetry={vi.fn()}
      />
    );

    expect(
      screen.queryByText('CT Intake Assistant is thinking')
    ).not.toBeInTheDocument();
  });

  it('has the correct accessibility attributes on the message container', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={false}
        onSend={vi.fn()}
        submissionResult={null}
        error={null}
        errorRetryable={false}
        onRetry={vi.fn()}
      />
    );

    const log = screen.getByRole('log');
    expect(log).toHaveAttribute('aria-live', 'polite');
  });

  it('renders the chat input', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={false}
        onSend={vi.fn()}
        submissionResult={null}
        error={null}
        errorRetryable={false}
        onRetry={vi.fn()}
      />
    );

    expect(
      screen.getByPlaceholderText('Type your response...')
    ).toBeInTheDocument();
  });

  it('disables input when streaming', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={true}
        onSend={vi.fn()}
        submissionResult={null}
        error={null}
        errorRetryable={false}
        onRetry={vi.fn()}
      />
    );

    const textarea = screen.getByLabelText('Chat message input');
    expect(textarea).toBeDisabled();
  });

  it('renders empty state with no messages', () => {
    render(
      <ChatWindow
        messages={[]}
        isStreaming={false}
        onSend={vi.fn()}
        submissionResult={null}
        error={null}
        errorRetryable={false}
        onRetry={vi.fn()}
      />
    );

    const log = screen.getByRole('log');
    expect(log).toBeInTheDocument();
  });
});
