# Server-Side Auth — Requirements

## Problem

The current auth is fully client-side: an `AuthProvider` with `useEffect` fetches `/auth/me` on mount, stores the access token in `sessionStorage`, and uses axios interceptors for 401 refresh. This causes:

1. **Flash of content** — app shows a loading state until the client-side auth check completes
2. **Cookie timing issues** — `router.push()` races with cookie updates after login/logout
3. **Cross-origin cookie problems** — refresh token cookie set by `:8000` not visible on `:3000` (required API proxy workaround)
4. **Dual auth paths** — middleware checks cookies server-side, AuthProvider checks tokens client-side
5. **No SSR auth** — Server Components can't access `sessionStorage`, so all data fetching is client-side

## Goal

Move to manual cookie + JWT management using Next.js server primitives (`cookies()`, Server Actions, Route Handlers). Auth state lives on the server. No third-party auth libraries.

## Architecture Overview

```
Login form (Client Component)
  → Server Action: POST /auth/tokens to backend
  → Server Action: sets access_token + refresh_token as httpOnly cookies
  → redirect("/")

Protected page load:
  → Middleware: cookie exists? (fast check, no decode)
  → Page (Server Component): verifySession() reads cookie, decodes JWT
  → If valid: render page with user data
  → If expired: refresh via backend, set new cookie
  → If refresh fails: redirect("/login")

API call (Client Component via TanStack Query):
  → /api/[...path] proxy
  → Proxy reads access_token cookie, forwards as Authorization header
  → If 401: proxy refreshes, sets new cookie, retries
  → Returns response to client
```

## User Stories

### US-1: Access Token in httpOnly Cookie
**When** a user logs in
**Then** the access token is stored in an httpOnly, SameSite=Lax cookie on the frontend origin
**And** the refresh token is stored in a separate httpOnly cookie
**And** no tokens are stored in sessionStorage or localStorage

### US-2: Login via Server Action
**When** a user submits the login form
**Then** a Server Action calls the backend `POST /auth/tokens`
**And** sets both cookies server-side using `cookies().set()`
**And** redirects to `/` using `redirect()`
**And** the form shows loading state and validation errors via `useActionState`

### US-3: Logout via Server Action
**When** a user clicks logout
**Then** a Server Action calls the backend `DELETE /auth/tokens`
**And** deletes both cookies using `cookies().delete()`
**And** redirects to `/login` using `redirect()`

### US-4: Session Verification (DAL)
**When** a protected page or Server Action runs
**Then** `verifySession()` reads the access token cookie and decodes the JWT
**And** returns user data if valid
**And** attempts token refresh if expired
**And** redirects to `/login` if refresh also fails
**And** the result is memoized per request via `React.cache()`

### US-5: Middleware Optimistic Check
**When** any request hits the server
**Then** middleware checks if the access token cookie exists (no decode)
**And** redirects unauthenticated requests to `/login`
**And** redirects authenticated users away from `/login`
**And** does NOT perform JWT decode or database lookups

### US-6: API Proxy Auth Forwarding
**When** a client-side request hits `/api/*`
**Then** the proxy reads the access token cookie
**And** forwards it as `Authorization: Bearer` header to the backend
**And** if the backend returns 401, the proxy refreshes using the refresh token cookie
**And** sets the new access token cookie
**And** retries the original request

### US-7: Server Component Data Fetching
**When** a protected page renders as a Server Component
**Then** `verifySession()` provides the access token
**And** the page can fetch data directly from the backend using `fetch()` with the token
**And** no client-side auth check is needed

### US-8: Client-Side User Context (Simplified)
**When** a client component needs user data (avatar, name, role)
**Then** the dashboard layout passes `user` as a prop from `verifySession()`
**And** a lightweight `AuthContext` provides `user`, `isAuthenticated`, and `logout`
**And** no `isLoading` state exists (server renders the correct state)
**And** no client-side fetch on mount

### US-9: TanStack Query Compatibility
**When** client components use TanStack Query hooks
**Then** queries call `/api/*` which handles auth via cookies
**And** 401 responses are handled by the proxy (not client interceptors)
**And** optionally, pages can prefetch queries server-side with `HydrationBoundary`

## Out of Scope

- NextAuth.js / Auth.js / any third-party auth library
- Backend endpoint changes (all changes are frontend-only)
- Registration flow refactor
- Database sessions (staying with stateless JWT)

## Dependencies

- `server-only` — import guard to prevent server code in client bundles

Note: JWT decoding is the backend's responsibility. The frontend validates tokens by calling `GET /auth/me`.
