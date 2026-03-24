# App Architecture

## Module Layout

The frontend follows a **domain-per-directory** structure. Each domain has co-located pages, components, hooks, and types:

```
frontend/src/
├── app/(dashboard)/<domain>/page.tsx     # Page (thin — delegates to components)
├── components/<domain>/                  # Domain-specific components
│   ├── <domain>-sheet.tsx                # Create/edit form (shadcn Sheet)
│   └── delete-<domain>-dialog.tsx        # Delete confirmation (shadcn Dialog)
├── hooks/use-<domain>.ts                 # TanStack Query hooks (queries + mutations)
└── types/
    ├── index.ts                          # UI types (camelCase)
    └── api.ts                            # API response types (snake_case)
```

Domains: `accounts`, `transactions`, `categories`, `budgets`, `recurrent`, `dashboard`, `settings`.

## Request Lifecycle

```
User Interaction
  → Component calls hook (useCreateAccount, useTransactionsForDisplay, etc.)
  → TanStack Query manages cache + request
  → apiClient (Axios) sends HTTP request
  → Request interceptor adds JWT Bearer token
  → Backend API responds
  → Response interceptor handles 401 (auto-refresh token)
  → Hook transforms snake_case → camelCase
  → Component re-renders with new data
```

## Data Fetching Pattern

All data fetching uses **TanStack Query v5** hooks in `src/hooks/`:

### Query Hooks (read data)

| Hook Type | Purpose | Example |
|---|---|---|
| `useAll{Domain}s()` | Fetch all items (page=-1), transformed to UI types | `useAllAccounts()` |
| `use{Domain}s(filters)` | Paginated list, raw API response | `useTransactions({ page: 1 })` |
| `use{Domain}sForDisplay(filters)` | Composite hook — resolves FK IDs to names | `useTransactionsForDisplay()` |
| `useAccountGroups()` | Derived hook — groups flat data client-side | Groups accounts by type |

### Mutation Hooks (write data)

| Hook | HTTP Method | Invalidates |
|---|---|---|
| `useCreate{Domain}()` | POST | `["{domain}"]` |
| `useUpdate{Domain}()` | PUT | `["{domain}"]` |
| `useDelete{Domain}()` | DELETE | `["{domain}"]` |

All mutations accept a `Record<string, unknown>` payload in **snake_case** (matching backend schemas).

## API Client

`src/lib/api-client.ts` — Axios instance with:

- **Base URL**: `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`)
- **Request interceptor**: Attaches `Authorization: Bearer {token}` header
- **Response interceptor**: On 401, attempts token refresh via `PUT /auth/tokens`, queues failed requests, retries on success. On refresh failure, clears token and redirects to `/login`.

Token storage is **in-memory only** (`src/lib/auth.ts`) — not localStorage. The refresh token is stored as an HttpOnly cookie by the backend.

## Type System

Two-layer type system to decouple API contracts from UI concerns:

| Layer | File | Convention | Example |
|---|---|---|---|
| API types | `src/types/api.ts` | snake_case, mirrors backend `*Out` schemas exactly | `ApiTransaction.is_income` |
| UI types | `src/types/index.ts` | camelCase, used by all components | `Transaction.isIncome` |

Transform functions (`toAccount()`, `toCategory()`) live in hook files and convert API → UI types.

`PaginatedResponse<T>` wraps all list endpoint responses:

```typescript
{
  items: T[];
  total: number;
  page: number;       // 1-based, or -1 for "all"
  page_size: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}
```

## ID Resolution

Backend API returns FK IDs (`category_id`, `account_id`) but the UI displays names. Resolution is handled by composite hooks using lookup utilities from `src/lib/lookup.ts`:

- `buildCategoryLookup(groups)` → `{ categoryName, categoryGroupName, categoryToGroup }`
- `buildAccountLookup(accounts)` → `Record<number, string>`

These are built with `useMemo` inside composite hooks like `useTransactionsForDisplay()`.

## Authentication

`src/providers/auth-provider.tsx` — React context providing:

- `user` — current user object (or null)
- `isLoading` — true during initial session restore
- `isAuthenticated` — derived from `!!user`
- `login(email, password)` — POST `/auth/tokens`, stores access token in memory
- `logout()` — DELETE `/auth/tokens`, clears token, redirects to `/login`
- `refreshUser()` — GET `/auth/me`

Session restore on mount: attempts `PUT /auth/tokens` (refresh), then `GET /auth/me`.

## Middleware

`src/proxy.ts` — Next.js middleware (renamed from `middleware.ts` for Next.js 16) for route protection:

- Checks for `access_token` httpOnly cookie
- Unauthenticated users → redirected to `/login`
- Authenticated users on `/login` → redirected to `/`
- `/register` blocked when `NEXT_PUBLIC_ENABLE_REGISTRATION` is not `true`
- If session verification fails server-side (stale cookies), `verifySession()` redirects to `/api/auth/signout` which clears cookies and redirects to `/login`

## Providers

Root layout (`src/app/layout.tsx`) wraps the app with:

1. `QueryProvider` — TanStack Query client (staleTime: 60s, no refetch on focus)
2. `AuthProvider` — Receives `initialUser` from server-side `getUser()`
3. `Toaster` — Sonner toast notifications

## Component Patterns

### Pages

Pages are thin orchestrators. They:
- Call hooks for data
- Manage modal open/close state (`addOpen`, `editItem`, `deleteItem`)
- Handle loading/error states with `TableSkeleton` and `QueryError`
- Render the table, sidebar, and modals

### Form Sheets (Create/Edit)

All form components follow the same pattern:
- Accept `open`, `onOpenChange`, and optional entity prop (null = create, object = edit)
- Use `useEffect` to populate form state from entity prop
- Call `useCreate*()` or `useUpdate*()` mutation in `handleSave()`
- Show `isSaving` state on save button (`disabled + "Saving..."`)
- Toast on success/error via `showSuccessToast()` / `showErrorToast()`

### Delete Dialogs

- Accept `open`, `onOpenChange`, and entity (null = don't render)
- Show warning icon, confirmation text, cancel/delete buttons
- Call `useDelete*()` mutation with `onSuccess` callback
- Show entity context in footer

## Shared Components

| Component | Location | Purpose |
|---|---|---|
| `PageHeader` | `components/layout/page-header.tsx` | Title + subtitle + actions slot |
| `TopNav` | `components/layout/top-nav.tsx` | Navigation, notifications, user menu |
| `MonthNavigator` | `components/shared/month-navigator.tsx` | Month picker with prev/next arrows |
| `TableSkeleton` | `components/shared/page-skeleton.tsx` | Loading skeleton for tables |
| `QueryError` | `components/shared/page-skeleton.tsx` | Error state with retry button |
| `MonthPicker` | `components/shared/month-picker.tsx` | Standalone month/year selector |
