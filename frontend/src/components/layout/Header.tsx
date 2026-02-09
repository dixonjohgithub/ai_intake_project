import { Link } from 'react-router-dom';

/**
 * Brand header bar styled after the wellsfargo.com global header.
 *
 * Renders a red banner with the Wells Fargo logo on the left (clicking
 * the logo navigates back to the catalog home page) and a secondary
 * white navigation bar below with the app title as the active tab.
 *
 * @returns The header bar component.
 */
export function Header() {
  return (
    <header>
      {/* Primary red bar — matches wellsfargo.com top banner */}
      <div className="bg-[#CC0000] h-14 flex items-center px-6">
        <Link to="/" aria-label="Go to home page">
          <img
            src="/images/wf_logo_220x23.webp"
            alt="Wells Fargo"
            className="h-auto w-auto"
          />
        </Link>
      </div>

      {/* Secondary white nav bar with app title as active tab */}
      <nav className="bg-white border-b border-gray-200 px-6 h-11 flex items-center">
        <span className="text-sm font-bold text-gray-900 border-b-2 border-[#CC0000] pb-2.5 pt-2.5">
          CT Intake Platform
        </span>
      </nav>
    </header>
  );
}
