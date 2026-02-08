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
      />
    );

    expect(
      screen.getByText('Welcome! What is your project name?')
    ).toBeInTheDocument();
    expect(
      screen.getByText('My project is called Atlas.')
    ).toBeInTheDocument();
  });

  it('renders role labels for messages', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={false}
        onSend={vi.fn()}
      />
    );

    expect(screen.getByText('AI ASSISTANT')).toBeInTheDocument();
    expect(screen.getByText('USER')).toBeInTheDocument();
  });

  it('shows typing indicator when streaming', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={true}
        onSend={vi.fn()}
      />
    );

    expect(
      screen.getByText('AI assistant is typing')
    ).toBeInTheDocument();
  });

  it('does not show typing indicator when not streaming', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={false}
        onSend={vi.fn()}
      />
    );

    expect(
      screen.queryByText('AI assistant is typing')
    ).not.toBeInTheDocument();
  });

  it('has the correct accessibility attributes on the message container', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={false}
        onSend={vi.fn()}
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
      />
    );

    expect(
      screen.getByPlaceholderText('Type your response here...')
    ).toBeInTheDocument();
  });

  it('disables input when streaming', () => {
    render(
      <ChatWindow
        messages={mockMessages}
        isStreaming={true}
        onSend={vi.fn()}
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
      />
    );

    const log = screen.getByRole('log');
    expect(log).toBeInTheDocument();
    // No message bubbles rendered
    expect(screen.queryByText('AI ASSISTANT')).not.toBeInTheDocument();
    expect(screen.queryByText('USER')).not.toBeInTheDocument();
  });
});
