import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Sidebar } from './Sidebar';

/**
 * Unit tests for the Sidebar component.
 *
 * Tests cover the progress ring percentage, help section heading,
 * help tips rendering, and zero/full progress edge cases.
 */
describe('Sidebar', () => {
  it('renders the progress percentage', () => {
    render(<Sidebar questionsAnswered={3} totalQuestions={10} />);

    expect(screen.getByText('30%')).toBeInTheDocument();
    expect(screen.getByText('Complete')).toBeInTheDocument();
  });

  it('renders the Need Help heading', () => {
    render(<Sidebar questionsAnswered={0} totalQuestions={8} />);

    expect(screen.getByText('Need Help?')).toBeInTheDocument();
  });

  it('renders the help description', () => {
    render(<Sidebar questionsAnswered={0} totalQuestions={8} />);

    expect(
      screen.getByText(
        'Our CT Intake Assistant is here to guide you through each step.'
      )
    ).toBeInTheDocument();
  });

  it('renders all four help tips', () => {
    render(<Sidebar questionsAnswered={0} totalQuestions={8} />);

    expect(
      screen.getByText('Answer questions at your own pace')
    ).toBeInTheDocument();
    expect(
      screen.getByText("Say 'I don't know' and the assistant will help")
    ).toBeInTheDocument();
    expect(
      screen.getByText('Skip optional questions when prompted')
    ).toBeInTheDocument();
    expect(
      screen.getByText('Your progress is automatically saved')
    ).toBeInTheDocument();
  });

  it('shows 0% when no questions are answered', () => {
    render(<Sidebar questionsAnswered={0} totalQuestions={10} />);

    expect(screen.getByText('0%')).toBeInTheDocument();
  });

  it('shows 100% when all questions are answered', () => {
    render(<Sidebar questionsAnswered={10} totalQuestions={10} />);

    expect(screen.getByText('100%')).toBeInTheDocument();
  });

  it('handles zero total questions without crashing', () => {
    render(<Sidebar questionsAnswered={0} totalQuestions={0} />);

    expect(screen.getByText('0%')).toBeInTheDocument();
  });
});
