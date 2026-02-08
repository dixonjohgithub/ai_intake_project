import { Bot } from 'lucide-react';

/**
 * Brand header bar displayed at the top of every page.
 *
 * Renders a fixed-height bar with brand red background containing a
 * logo placeholder on the left and the application title center-left.
 * Consistent across all pages (catalog and intake).
 *
 * @returns The header bar component.
 */
export function Header() {
  return (
    <header className="bg-brand-red h-14 flex items-center px-6 shadow-sm">
      <div className="flex items-center gap-3">
        <Bot className="h-7 w-7 text-white" aria-hidden="true" />
        <h1 className="text-white text-lg font-semibold tracking-tight">
          Welcome to the AI Intake Assistant
        </h1>
      </div>
    </header>
  );
}
