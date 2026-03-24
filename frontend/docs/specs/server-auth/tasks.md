# Server-Side Auth — Tasks

## Phase 1: Foundation

### T1: Install dependencies
- `pnpm add jose server-only`
- Files: `package.json`, `pnpm-lock.yaml`

### T2: Create session DAL (`src/lib/session.ts`)
- `verifySession()` — read `access_token` cookie, decode JWT with `jose`, return `{ userId, isAuth }`
- `getUser()` — call `verifySession()`, fetch `GET /auth/me` from backend, return `User`
- `refreshSession()` — read `refreshToken` cookie, call `PUT /auth/tokens` on backend, set new `access_token` cookie
- Wrap both in `React.cache()`
- Add `import 'server-only'` guard

### T3: Create auth Server Actions (`src/lib/actions/auth.ts`)
- `login(prevState, formData)` — validate with zod, call `POST /auth/tokens`, set both cookies, `redirect('/')`
- `logout()` — call `DELETE /auth/tokens`, delete both cookies, `redirect('/login')`

## Phase 2: Proxy & Middleware

### T4: Enhance API proxy (`src/app/api/[...path]/route.ts`)
- Read `access_token` cookie and forward as `Authorization: Bearer` header
- On 401 from backend: call `refreshSession()`, set new cookie, retry request
- Remove old domain-stripping logic (cookies are now managed by Server Actions)

### T5: Update middleware (`src/middleware.ts`)
- Check `access_token` cookie instead of `refreshToken`
- Keep optimistic check only (no JWT decode)

## Phase 3: Auth Provider & Layout

### T6: Simplify AuthProvider (`src/providers/auth-provider.tsx`)
- Accept `initialUser` prop
- Remove `login()`, `refreshUser()`, `isLoading`
- Keep `user`, `isAuthenticated`, `logout` (calls Server Action)
- Remove `useEffect` session restore

### T7: Update root layout (`src/app/layout.tsx`)
- Remove AuthProvider (moves to dashboard layout)
- Keep QueryProvider only

### T8: Update dashboard layout (`src/app/(dashboard)/layout.tsx`)
- Call `getUser()` server-side
- Wrap children in `AuthProvider initialUser={user}`

## Phase 4: Pages & Components

### T9: Rewrite login page (`src/app/(auth)/login/page.tsx`)
- Server Action form with `useActionState`
- Loading spinner via `pending` state
- Error display from action return value
- Remove `useAuth().login()`

### T10: Update dashboard pages
- Add `await verifySession()` to each page component:
  - `src/app/(dashboard)/page.tsx`
  - `src/app/(dashboard)/transactions/page.tsx`
  - `src/app/(dashboard)/accounts/page.tsx`
  - `src/app/(dashboard)/budgets/page.tsx`
  - `src/app/(dashboard)/recurrent/page.tsx`
  - `src/app/(dashboard)/categories/page.tsx`
  - `src/app/(dashboard)/settings/page.tsx`

### T11: Update top-nav logout (`src/components/layout/top-nav.tsx`)
- Replace `useAuth().logout()` with Server Action form

### T12: Update email verification banner
- Keep using `useAuth().user` from context (no change needed — already receives from provider)

## Phase 5: Cleanup

### T13: Simplify api-client (`src/lib/api-client.ts`)
- Remove auth interceptors (request + response)
- Remove token management imports
- Keep bare axios with `baseURL: '/api'`

### T14: Delete `src/lib/auth.ts`
- No longer needed — no client-side token storage

### T15: Run tests and verify
- `pnpm test` — fix any broken tests
- Playwright E2E: login → dashboard → refresh → logout → protected route redirect
- Verify no flash of unauthenticated content
