import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MessageBubble } from './MessageBubble';

/**
 * Unit tests for the MessageBubble component.
 *
 * Tests cover rendering for both user and assistant roles,
 * message content display, and optional timestamp rendering.
 */
describe('MessageBubble', () => {
  it('renders a user message with the USER label', () => {
    render(<MessageBubble role="user" content="Hello, I need help." />);

    expect(screen.getByText('USER')).toBeInTheDocument();
    expect(screen.getByText('Hello, I need help.')).toBeInTheDocument();
  });

  it('renders an assistant message with the AI ASSISTANT label', () => {
    render(
      <MessageBubble role="assistant" content="Welcome! How can I help?" />
    );

    expect(screen.getByText('AI ASSISTANT')).toBeInTheDocument();
    expect(
      screen.getByText('Welcome! How can I help?')
    ).toBeInTheDocument();
  });

  it('renders the timestamp when provided', () => {
    render(
      <MessageBubble
        role="assistant"
        content="Test message"
        timestamp="2:30 PM"
      />
    );

    expect(screen.getByText('2:30 PM')).toBeInTheDocument();
  });

  it('does not render a timestamp when not provided', () => {
    const { container } = render(
      <MessageBubble role="user" content="No timestamp" />
    );

    // The timestamp span should not be in the DOM
    const spans = container.querySelectorAll('span');
    const timestampSpans = Array.from(spans).filter(
      (span) => span.classList.contains('text-gray-400')
    );
    expect(timestampSpans).toHaveLength(0);
  });

  it('applies gray background for assistant messages', () => {
    const { container } = render(
      <MessageBubble role="assistant" content="Assistant message" />
    );

    const bubble = container.querySelector('.bg-\\[\\#F7F7F7\\]');
    expect(bubble).toBeInTheDocument();
  });

  it('applies left border accent for user messages', () => {
    const { container } = render(
      <MessageBubble role="user" content="User message" />
    );

    const bubble = container.querySelector('.border-l-4');
    expect(bubble).toBeInTheDocument();
  });
});
