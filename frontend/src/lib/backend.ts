import "server-only";

export const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

/**
 * Server-side fetch to the backend API.
 * Centralizes the backend URL and default headers.
 */
export async function backendFetch(
  path: string,
  init?: RequestInit
): Promise<Response> {
  return fetch(`${BACKEND_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });
}
