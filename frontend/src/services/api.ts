import type { IntakeConfigSummary, SessionInfo, SessionStatus } from '../types';

const API_BASE = '/api';

/**
 * Fetches all available intake configurations from the backend.
 *
 * Calls GET /api/configs and returns the list of intake config summaries,
 * including both enabled and disabled intakes for the catalog grid.
 *
 * @returns A promise that resolves to an array of intake config summaries.
 * @throws Error if the network request fails or returns a non-OK status.
 */
export async function getConfigs(): Promise<IntakeConfigSummary[]> {
  const response = await fetch(`${API_BASE}/configs`);

  if (!response.ok) {
    throw new Error(`Failed to fetch configs: ${response.status} ${response.statusText}`);
  }

  const data = await response.json();
  return data.configs;
}

/**
 * Creates a new intake session for a specific product.
 *
 * Calls POST /api/sessions with the user ID and product identifier.
 * The backend creates an ADK session, loads the product config, and
 * returns session metadata including the session ID for the chat page.
 *
 * @param userId - The identifier for the current user.
 * @param product - The product/config identifier (e.g., "genai_idea_intake").
 * @returns A promise that resolves to the created session info.
 * @throws Error if the network request fails or returns a non-OK status.
 */
export async function createSession(
  userId: string,
  product: string,
): Promise<SessionInfo> {
  const response = await fetch(`${API_BASE}/sessions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ user_id: userId, product }),
  });

  if (!response.ok) {
    throw new Error(`Failed to create session: ${response.status} ${response.statusText}`);
  }

  return response.json();
}

/**
 * Fetches the current status and progress of an intake session.
 *
 * Calls GET /api/sessions/{sessionId}/status and returns the session's
 * progress data including questions answered, current step, and
 * submission status. Used for initial page load and reconnection.
 *
 * @param sessionId - The unique session identifier from session creation.
 * @returns A promise that resolves to the current session status.
 * @throws Error if the network request fails or returns a non-OK status.
 */
export async function getSessionStatus(
  sessionId: string,
): Promise<SessionStatus> {
  const response = await fetch(`${API_BASE}/sessions/${sessionId}/status`);

  if (!response.ok) {
    throw new Error(`Failed to fetch session status: ${response.status} ${response.statusText}`);
  }

  return response.json();
}
