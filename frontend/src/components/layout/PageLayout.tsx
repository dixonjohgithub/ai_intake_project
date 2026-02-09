import type { ReactNode } from 'react';
import { Header } from './Header';
import { Footer } from './Footer';

interface PageLayoutProps {
  children: ReactNode;
}

/**
 * Full-page layout wrapper that renders the Header at the top, children
 * in the main content area, and Footer at the bottom.
 *
 * Uses a flex column layout with min-h-screen so the footer is always
 * pushed to the bottom of the viewport even when content is short.
 *
 * @param children - The page content to render between header and footer.
 * @returns The page layout component wrapping the provided children.
 */
export function PageLayout({ children }: PageLayoutProps) {
  return (
    <div className="flex flex-col h-screen overflow-hidden">
      <Header />
      <main className="flex-1 min-h-0">{children}</main>
      <Footer />
    </div>
  );
}
