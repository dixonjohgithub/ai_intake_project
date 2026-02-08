import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ChatInput } from './ChatInput';

/**
 * Unit tests for the ChatInput component.
 *
 * Tests cover sending messages via Enter key and button click,
 * Shift+Enter for new lines, disabled state behavior, and
 * the hint text display.
 */
describe('ChatInput', () => {
  it('renders the textarea with placeholder', () => {
    render(<ChatInput onSend={vi.fn()} disabled={false} />);

    expect(
      screen.getByPlaceholderText('Type your response here...')
    ).toBeInTheDocument();
  });

  it('renders the hint text', () => {
    render(<ChatInput onSend={vi.fn()} disabled={false} />);

    expect(
      screen.getByText('Press Enter to send, Shift+Enter for new line')
    ).toBeInTheDocument();
  });

  it('calls onSend with trimmed text when Enter is pressed', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatInput onSend={onSend} disabled={false} />);

    const textarea = screen.getByLabelText('Chat message input');
    await user.type(textarea, 'Hello world{Enter}');

    expect(onSend).toHaveBeenCalledWith('Hello world');
  });

  it('clears the input after sending', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatInput onSend={onSend} disabled={false} />);

    const textarea = screen.getByLabelText('Chat message input');
    await user.type(textarea, 'Hello{Enter}');

    expect(textarea).toHaveValue('');
  });

  it('does not send on Shift+Enter (inserts new line)', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatInput onSend={onSend} disabled={false} />);

    const textarea = screen.getByLabelText('Chat message input');
    await user.type(textarea, 'Line one{Shift>}{Enter}{/Shift}Line two');

    expect(onSend).not.toHaveBeenCalled();
    expect(textarea).toHaveValue('Line one\nLine two');
  });

  it('does not send when text is only whitespace', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatInput onSend={onSend} disabled={false} />);

    const textarea = screen.getByLabelText('Chat message input');
    await user.type(textarea, '   {Enter}');

    expect(onSend).not.toHaveBeenCalled();
  });

  it('disables the textarea and send button when disabled is true', () => {
    render(<ChatInput onSend={vi.fn()} disabled={true} />);

    const textarea = screen.getByLabelText('Chat message input');
    const sendButton = screen.getByLabelText('Send message');

    expect(textarea).toBeDisabled();
    expect(sendButton).toBeDisabled();
  });

  it('does not call onSend when disabled even if text is present', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatInput onSend={onSend} disabled={true} />);

    const sendButton = screen.getByLabelText('Send message');
    await user.click(sendButton);

    expect(onSend).not.toHaveBeenCalled();
  });

  it('calls onSend when the send button is clicked', async () => {
    const onSend = vi.fn();
    const user = userEvent.setup();
    render(<ChatInput onSend={onSend} disabled={false} />);

    const textarea = screen.getByLabelText('Chat message input');
    await user.type(textarea, 'Click send');

    const sendButton = screen.getByLabelText('Send message');
    await user.click(sendButton);

    expect(onSend).toHaveBeenCalledWith('Click send');
  });
});
