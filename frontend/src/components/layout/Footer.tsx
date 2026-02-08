/**
 * Page footer displayed at the bottom of every page.
 *
 * Renders a light gray bar with centered copyright text.
 * Consistent across all pages (catalog and intake).
 *
 * @returns The footer component.
 */
export function Footer() {
  return (
    <footer className="bg-gray-100 border-t border-gray-200 py-4 text-center">
      <p className="text-sm text-gray-500">
        &copy; 2026 Company Name. All rights reserved.
      </p>
    </footer>
  );
}
