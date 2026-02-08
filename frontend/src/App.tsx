import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { PageLayout } from './components/layout/PageLayout';
import { CatalogPage } from './pages/CatalogPage';
import { IntakePage } from './pages/IntakePage';

/**
 * Root application component that sets up client-side routing.
 *
 * Wraps all routes in PageLayout to provide a consistent header and
 * footer across every page. Defines two routes:
 * - "/" renders the intake catalog landing page
 * - "/intake/:sessionId" renders the conversational intake page
 *
 * @returns The root app component with routing and layout configured.
 */
function App() {
  return (
    <BrowserRouter>
      <PageLayout>
        <Routes>
          <Route path="/" element={<CatalogPage />} />
          <Route path="/intake/:sessionId" element={<IntakePage />} />
        </Routes>
      </PageLayout>
    </BrowserRouter>
  );
}

export default App;
