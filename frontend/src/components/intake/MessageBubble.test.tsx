import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MessageBubble } from './MessageBubble';

/**
 * Unit tests for the MessageBubble component.
 *
 * Tests cover the ChatGPT/Claude.ai asymmetric design:
 * - User messages: red bubble, right-aligned
 * - Assistant messages: no bubble, full-width prose text
 * - No role labels for either role
 * - Optional timestamps for both roles
 */
describe('MessageBubble', () => {
  it('renders a user message in a red bubble', () => {
    const { container } = render(
      <MessageBubble role="user" content="Hello, I need help." />
    );

    expect(screen.getByText('Hello, I need help.')).toBeInTheDocument();
    // User messages use the brand red background
    const bubble = container.querySelector('.bg-\\[\\#CC0000\\]');
    expect(bubble).toBeInTheDocument();
  });

  it('renders an assistant message without a bubble', () => {
    const { container } = render(
      <MessageBubble role="assistant" content="Welcome! How can I help?" />
    );

    expect(
      screen.getByText('Welcome! How can I help?')
    ).toBeInTheDocument();
    // Assistant messages have no bubble background — they use prose styling
    const prose = container.querySelector('.prose');
    expect(prose).toBeInTheDocument();
    // Should NOT have a red or white bubble wrapper
    const redBubble = container.querySelector('.bg-\\[\\#CC0000\\]');
    expect(redBubble).not.toBeInTheDocument();
  });

  it('renders the timestamp for user messages when provided', () => {
    render(
      <MessageBubble role="user" content="Test message" timestamp="2:30 PM" />
    );

    expect(screen.getByText('2:30 PM')).toBeInTheDocument();
  });

  it('renders the timestamp for assistant messages when provided', () => {
    render(
      <MessageBubble
        role="assistant"
        content="Test response"
        timestamp="2:31 PM"
      />
    );

    expect(screen.getByText('2:31 PM')).toBeInTheDocument();
  });

  it('does not render a timestamp when not provided', () => {
    const { container } = render(
      <MessageBubble role="user" content="No timestamp" />
    );

    // No timestamp paragraph should exist
    const timestampEls = container.querySelectorAll('.text-gray-400');
    expect(timestampEls).toHaveLength(0);
  });

  it('does not render role labels', () => {
    render(
      <MessageBubble role="assistant" content="No label here" />
    );

    // ChatGPT/Claude.ai pattern: no role labels
    expect(screen.queryByText('CT INTAKE ASSISTANT')).not.toBeInTheDocument();
    expect(screen.queryByText('YOU')).not.toBeInTheDocument();
  });

  it('user message is right-aligned', () => {
    const { container } = render(
      <MessageBubble role="user" content="Right aligned" />
    );

    const wrapper = container.querySelector('.justify-end');
    expect(wrapper).toBeInTheDocument();
  });
});
