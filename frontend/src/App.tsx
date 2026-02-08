import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { CatalogPage } from './pages/CatalogPage';
import { IntakePage } from './pages/IntakePage';

/**
 * Root application component that sets up client-side routing.
 *
 * Defines two routes:
 * - "/" renders the intake catalog landing page
 * - "/intake/:sessionId" renders the conversational intake page
 *
 * @returns The root app component with routing configured.
 */
function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<CatalogPage />} />
        <Route path="/intake/:sessionId" element={<IntakePage />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
