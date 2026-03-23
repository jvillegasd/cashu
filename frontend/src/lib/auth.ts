/**
 * Token management — access token stored in memory (not localStorage).
 * Refresh token is handled via HttpOnly cookie by the backend.
 */

let accessToken: string | null = null;

export function getToken(): string | null {
  return accessToken;
}

export function setToken(token: string): void {
  accessToken = token;
}

export function clearToken(): void {
  accessToken = null;
}
