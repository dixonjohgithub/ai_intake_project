import { createBrowserRouter, RouterProvider, Outlet } from 'react-router-dom';
import { PageLayout } from './components/layout/PageLayout';
import { CatalogPage } from './pages/CatalogPage';
import { IntakePage } from './pages/IntakePage';

/**
 * Layout wrapper that provides consistent header and footer across all pages.
 * Used as the root route element so child routes render inside PageLayout.
 *
 * @returns The layout with an Outlet for child route content.
 */
function RootLayout() {
  return (
    <PageLayout>
      <Outlet />
    </PageLayout>
  );
}

/**
 * Application router using the data router API (createBrowserRouter).
 *
 * The data router is required for useBlocker (navigation guards) in
 * IntakePage. Defines two routes:
 * - "/" renders the intake catalog landing page
 * - "/intake/:sessionId" renders the conversational intake page
 */
const router = createBrowserRouter([
  {
    element: <RootLayout />,
    children: [
      { path: '/', element: <CatalogPage /> },
      { path: '/intake/:sessionId', element: <IntakePage /> },
    ],
  },
]);

/**
 * Root application component.
 *
 * @returns The app with data router and layout configured.
 */
function App() {
  return <RouterProvider router={router} />;
}

export default App;
