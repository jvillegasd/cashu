# Server-Side Auth — Design

## Cookie Strategy

Two httpOnly cookies, both set by the API proxy (same origin):

| Cookie | Content | Max-Age | Set By |
|---|---|---|---|
| `access_token` | JWT from backend | 1 day (86400s) | Proxy on login + refresh |
| `refreshToken` | Opaque token | 21 days (1814400s) | Proxy on login + refresh |

Both: `httpOnly`, `SameSite=Lax`, `Secure` in prod, `Path=/`.

The access token moves from `sessionStorage` to a cookie. This makes it readable by middleware, Server Components, Server Actions, and the API proxy — all without client-side JavaScript.

## New Files

### `src/lib/session.ts` — Data Access Layer

```
import 'server-only'

verifySession()        — reads access_token cookie, decodes JWT, returns { userId, isAuth }
                         if expired → calls refreshSession()
                         if refresh fails → redirect('/login')
                         wrapped in React.cache() for per-request memoization

getUser()              — calls verifySession(), then fetches GET /auth/me from backend
                         also wrapped in React.cache()

refreshSession()       — reads refreshToken cookie, calls PUT /auth/tokens on backend
                         sets new access_token cookie, returns new session
                         if fails → throws (caller handles redirect)
```

Uses `jose` library for JWT decode (edge-compatible, no Node.js crypto).

### `src/lib/actions/auth.ts` — Server Actions

```
'use server'

login(prevState, formData)   — validates input with zod
                               calls POST /auth/tokens on backend
                               sets access_token + refreshToken cookies
                               redirect('/')

logout()                     — calls DELETE /auth/tokens on backend
                               deletes both cookies
                               redirect('/login')
```

## Modified Files

### `src/middleware.ts`

Simplify to optimistic cookie check only:

```
- If protected path and no access_token cookie → redirect /login
- If public path and has access_token cookie → redirect /
- No JWT decode, no refresh, no database calls
```

Check `access_token` cookie (not `refreshToken`) since that's the one we control and can verify quickly.

### `src/app/api/[...path]/route.ts` — API Proxy

Add server-side auth:

```
1. Read access_token cookie
2. Forward as Authorization: Bearer header to backend
3. If backend returns 401:
   a. Read refreshToken cookie
   b. Call PUT /auth/tokens on backend
   c. Set new access_token cookie on the response
   d. Retry original request with new token
4. Forward Set-Cookie headers (strip Domain)
```

The proxy becomes the single auth gateway for client-side requests. No more client-side interceptors.

### `src/lib/api-client.ts`

Strip down to bare axios instance:

```
- Base URL: /api
- No auth interceptors (proxy handles it)
- No token management
- Keep withCredentials for cookie forwarding
```

### `src/lib/auth.ts`

Delete this file. No more client-side token storage.

### `src/providers/auth-provider.tsx`

Simplify to a thin context:

```typescript
interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  logout: () => void;        // calls the Server Action
}
```

- Receives `initialUser` prop from dashboard layout (server-fetched)
- No `isLoading` (server renders correct state)
- No `login()` (Server Action handles it)
- No `refreshUser()` (server handles refresh)
- `logout()` calls the Server Action

### `src/app/(auth)/login/page.tsx`

Convert to use Server Action + `useActionState`:

```tsx
// Server Component wrapper
export default function LoginPage() {
  return <LoginForm />;
}

// Client Component for form interactivity
'use client'
function LoginForm() {
  const [state, action, pending] = useActionState(login, undefined);
  return (
    <form action={action}>
      <input name="email" ... />
      <input name="password" ... />
      {state?.error && <ErrorMessage />}
      <button disabled={pending}>
        {pending ? <Loader /> : "Sign In"}
      </button>
    </form>
  );
}
```

No `useAuth().login()` — the form submits directly to the Server Action.

### `src/app/(dashboard)/layout.tsx`

Fetch user server-side and pass to AuthProvider:

```tsx
export default async function DashboardLayout({ children }) {
  const user = await getUser();  // from session.ts DAL
  return (
    <AuthProvider initialUser={user}>
      <TopNav />
      <main>{children}</main>
    </AuthProvider>
  );
}
```

### `src/app/(dashboard)/*/page.tsx`

Each page calls `verifySession()` at the top:

```tsx
export default async function AccountsPage() {
  await verifySession();  // redirects if not authenticated
  return <AccountsClient />;  // client component with TanStack Query
}
```

This is defense-in-depth — even if middleware is bypassed, the page rejects unauthorized access.

### `src/components/layout/top-nav.tsx`

Change logout from `useAuth().logout()` to calling the Server Action:

```tsx
import { logout } from '@/lib/actions/auth';

<form action={logout}>
  <button type="submit">Log Out</button>
</form>
```

### `src/app/layout.tsx`

Remove AuthProvider from root layout (moves to dashboard layout). Root layout only has QueryProvider:

```tsx
export default function RootLayout({ children }) {
  return (
    <html><body>
      <QueryProvider>
        {children}
      </QueryProvider>
      <Toaster />
    </body></html>
  );
}
```

## Request Flows

### Login
```
Browser → form action → Server Action (login)
  → fetch POST backend/auth/tokens
  ← { access_token, refresh_token }
  → cookies().set('access_token', ...)
  → cookies().set('refreshToken', ...)
  → redirect('/')
```

### Protected Page Load
```
Browser → GET /dashboard
  → Middleware: access_token cookie exists? yes → continue
  → DashboardLayout: getUser() reads cookie, decodes JWT, fetches /auth/me
  → Page: verifySession() (memoized, no extra cost)
  → Render with user data — no loading spinner
```

### Client-Side API Call (TanStack Query)
```
useQuery → GET /api/accounts
  → Proxy: reads access_token cookie → adds Authorization header
  → Backend: returns data
  ← Proxy forwards response
```

### Token Expired During API Call
```
useQuery → GET /api/accounts
  → Proxy: reads access_token cookie → adds Authorization header
  → Backend: returns 401
  → Proxy: reads refreshToken cookie
  → Proxy: PUT backend/auth/tokens
  ← { new access_token, new refresh_token }
  → Proxy: sets new cookies on response
  → Proxy: retries GET /api/accounts with new token
  ← Returns data + Set-Cookie headers
```

### Logout
```
Browser → form action → Server Action (logout)
  → fetch DELETE backend/auth/tokens
  → cookies().delete('access_token')
  → cookies().delete('refreshToken')
  → redirect('/login')
```

## Files Summary

| File | Action |
|---|---|
| `src/lib/session.ts` | **New** — DAL: verifySession(), getUser(), refreshSession() |
| `src/lib/actions/auth.ts` | **New** — Server Actions: login(), logout() |
| `src/lib/auth.ts` | **Delete** — no more client-side token storage |
| `src/lib/api-client.ts` | **Rewrite** — class-based `ApiClient` with `serverApi` and `clientApi` instances |
| `src/middleware.ts` | **Simplify** — check access_token cookie only |
| `src/app/api/[...path]/route.ts` | **Enhance** — add cookie→header forwarding + refresh |
| `src/providers/auth-provider.tsx` | **Simplify** — thin context, receives initialUser prop |
| `src/app/layout.tsx` | **Simplify** — remove AuthProvider |
| `src/app/(dashboard)/layout.tsx` | **Enhance** — fetch user, wrap in AuthProvider |
| `src/app/(auth)/login/page.tsx` | **Rewrite** — Server Action form |
| `src/components/layout/top-nav.tsx` | **Update** — Server Action logout |
| `src/components/shared/email-verification-banner.tsx` | **Update** — use context user |
| `src/app/(dashboard)/*/page.tsx` | **Update** — add verifySession() call |

## Dependencies to Install

- `server-only` — import guard

Note: JWT decoding is handled by the backend. The frontend validates tokens by calling `GET /auth/me` — no client-side JWT library needed.
