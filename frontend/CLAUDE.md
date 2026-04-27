# Frontend — Cashu

Next.js 15 frontend for the Cashu budget and expense tracker.

**Scope**: This agent works exclusively in `frontend/`. Do not modify backend files.

**Next.js version note**: This project uses Next.js 16. APIs, conventions, and file structure may differ from training data. Read `node_modules/next/dist/docs/` before writing unfamiliar patterns. Heed deprecation notices.

## Tech Stack

- **Next.js 15** (App Router) with **TypeScript** (strict)
- **Tailwind CSS v4** with custom design tokens
- **shadcn/ui** (Radix primitives, copy-paste source in `src/components/ui/`)
- **TanStack Query v5** for data fetching and cache
- **React Hook Form + Zod** for forms and validation
- **Axios** for HTTP client (interceptors for JWT flow)
- **Recharts** for charts
- **date-fns** for date utilities
- **Material Symbols Outlined** for icons
- **pnpm** as package manager

## Project Structure

```
frontend/src/
├── app/                    # Next.js App Router
│   ├── (auth)/             # Unauthenticated pages (login, register)
│   │   └── layout.tsx      # Centered layout, no nav
│   ├── (dashboard)/        # Authenticated pages (shared nav shell)
│   │   ├── layout.tsx      # TopNav + main content wrapper
│   │   ├── page.tsx        # Dashboard (/)
│   │   ├── transactions/
│   │   ├── accounts/
│   │   ├── budgets/
│   │   ├── recurrent/
│   │   ├── categories/
│   │   └── settings/
│   └── layout.tsx          # Root: html, body, providers, fonts
├── components/
│   ├── ui/                 # shadcn/ui primitives (DO NOT manually edit)
│   ├── layout/             # top-nav, page-header
│   ├── dashboard/          # period-summary, spending-chart, accounts-overview, upcoming
│   ├── transactions/       # table, calendar, form, sheet, sidebar
│   ├── accounts/           # table, form, sheet, net-worth-card
│   ├── budgets/            # inflow-table, outflow-table, sidebar
│   ├── recurrent/          # list, form, sheet, filter
│   ├── categories/         # list, forms
│   └── shared/             # confirm-dialog, currency-display, empty-state
├── hooks/                  # Custom hooks (TanStack Query wrappers per domain)
├── lib/                    # Utilities
│   ├── api-client.ts       # Axios instance with interceptors
│   ├── currency.ts         # formatCurrency() using Intl.NumberFormat
│   ├── mock-data.ts        # Mock data for development (swap for API later)
│   └── utils.ts            # cn() helper (clsx + tailwind-merge)
├── types/                  # TypeScript interfaces (Transaction, Account, etc.)
└── providers/              # React context providers (QueryProvider)
```

## Commands

```bash
pnpm dev          # Start dev server on port 3000
pnpm build        # Production build (verifies TypeScript + all routes)
pnpm lint         # ESLint
```

## Design System — "The Architectural Ledger"

Tokens are defined in `src/app/globals.css`. The philosophy rejects cluttered fintech aesthetics in favor of structural integrity, intentional negative space, and tonal depth.

### Creative North Star

Use **Asymmetric Information Density** — balance heavy data visualizations against expansive white space. A wide 8-column chart next to a narrow 4-column sidebar creates a rhythmic "breathing" effect that guides the eye without cognitive overload.

### No-Line Rule

**Explicit rule: Do not use 1px borders to section the UI.** Separation must be achieved through background shifts:
- `surface` (#f8f9ff) — page foundation
- `surface-container-low` (#eff4ff) — sidebars, secondary zones, input backgrounds
- `surface-container` (#e5eeff) — main content sections
- `surface-container-lowest` (#ffffff) — cards and interactive modules
- `surface-container-high` (#dce9ff) — hover states, accent backgrounds
- `surface-dim` (#cbdbf5) — disabled/inactive states

If contrast testing requires a boundary, use a **Ghost Border**: `border-outline-variant/15` (a suggestion of a line, not a hard stop).

### Card Surfaces

Always: `bg-surface-container-lowest rounded-xl shadow-ambient` — no exceptions. No `rounded` without `-xl` on cards.

### Ambient Shadows

Shadows must be invisible until noticed: `0px 12px 32px rgba(11, 28, 48, 0.06)`. Tinted with `on-surface` (Deep Blue) so it looks like natural light occlusion, not a gray smudge. Use the `shadow-ambient` utility class.

### Glass & Signature Textures

- **Glassmorphism (nav)**: `glass-nav` class — `surface` at 80% opacity + `backdrop-blur-[20px]`
- **Signature gradient (hero cards)**: `primary-container` (#131b2e) to `on-surface` (#0b1c30) at 135°. Provides a "matte silk" finish.

### Typography

Inter used as an editorial typeface with dramatic scale shifts:
- **Display Large** (`text-4xl`/`text-5xl font-extrabold tracking-tighter`): Reserved for singular high-impact numbers (Total Balance, Net Worth)
- **Headlines** (`text-xl`/`text-2xl font-bold`): Section titles with generous spacing above
- **Labels** (`text-xs font-bold uppercase tracking-widest`): Table headers, form labels, section markers
- **Body**: `text-sm` for table data. Use `on-tertiary-fixed-variant` (dark green) for positive metrics
- **No pure black**: Always `text-on-surface` (#0b1c30), never `text-black`

### Buttons

- **Primary**: `bg-primary-container text-on-primary rounded-lg shadow-ambient hover:opacity-95 active:scale-[0.98]`
- **Secondary**: `bg-secondary-container text-on-secondary-container rounded-lg hover:opacity-80`
- **Shape**: Use `rounded-lg` (0.5rem). No "pill" shapes — maintain the architectural feel.

### Financial Cards & Lists

- **Forbid dividers** between rows. Use `border-separate border-spacing-y-0`
- **Hover**: `hover:bg-surface-container-high transition-all cursor-pointer`
- **Row separation**: Achieved through vertical spacing, not lines

### Input Fields

- **Background**: `bg-surface-container-low border-none rounded-lg`
- **Focus**: `focus:ring-2 focus:ring-primary-container/10` — ring, not just border color change

### Data Chips

- **Positive (income)**: `bg-tertiary-fixed/10 text-on-tertiary-fixed-variant` on light backgrounds
- **Negative (expenses)**: `bg-error-container text-on-error-container` for critical; `bg-surface-container-high text-on-surface-variant` for neutral

### Do's and Don'ts

**Do:**
- Use asymmetrical grid layouts (8+4, 9+3, 3+6+3)
- Use `display-lg` typography for the most important financial figure on each page
- Use `surface-dim` for disabled states to maintain blue-gray harmony

**Don't:**
- Use pure black (#000000) — always `on-surface` (#0b1c30)
- Use "Alert Red" for everything negative — reserve `error` for critical warnings/overdrafts, use `secondary` for neutral expenses
- Use `rounded` (0.25rem) for large cards — always `rounded-xl`

### Color Tokens (use as Tailwind classes)

| Token | Hex | Usage |
|-------|-----|-------|
| `primary` | #0F172A | Primary buttons, active states |
| `on-primary` | #FFFFFF | Text on primary surfaces |
| `primary-container` | #131b2e | Hero cards, CTAs |
| `surface` | #f8f9ff | Page background |
| `surface-container-lowest` | #ffffff | Cards, elevated content |
| `surface-container-low` | #eff4ff | Input backgrounds, sidebars |
| `surface-container-high` | #dce9ff | Hover states, accent backgrounds |
| `on-surface` | #0b1c30 | Primary text |
| `on-surface-variant` | #45464d | Secondary text, labels |
| `secondary` | #515f74 | Muted text |
| `outline-variant` | #c6c6cd | Ghost borders (use at /15 opacity) |
| `error` | #ba1a1a | Errors, negative amounts, monthly burn |
| `tertiary-fixed` | #6ffbbe | Progress bars, badges on dark backgrounds |
| `on-tertiary-fixed-variant` | #005236 | Income text on light backgrounds (tables, dashboard, cards) |

### Icons

Material Symbols Outlined loaded via Google Fonts in root layout. Usage:
```tsx
<span className="material-symbols-outlined">icon_name</span>
```

### Component Patterns

- **Side drawers** (right modals): Use shadcn `Sheet` component (`side="right"`, `showCloseButton={false}`, custom close button in header)
- **Confirmation modals**: Use shadcn `Dialog` component
- **Toasts**: Custom via `sonner` — green left border + check icon for success, red left border + error icon for errors, positioned `bottom-left`
- **Tables**: Use `<table>` with `border-separate border-spacing-y-0 table-fixed`. Header: `text-on-surface-variant text-xs font-semibold uppercase tracking-widest bg-surface-container-low/30`
- **Hover states**: `hover:bg-surface-container-high transition-all cursor-pointer`
- **Buttons (primary)**: `bg-primary-container text-on-primary rounded-lg shadow-ambient hover:opacity-95 active:scale-[0.98]`
- **Buttons (secondary)**: `bg-secondary-container text-on-secondary-container rounded-lg hover:opacity-80`
- **Toggle switches**: `w-12 h-6 rounded-full` with `translate-x` animation (`duration-200 ease-in-out`)
- **Month navigator**: Reusable `MonthNavigator` from `components/shared/month-navigator.tsx` — chevrons + month/year picker
- **Trending badge**: `bg-[#059669]/20 text-[#34d399]` with `trending_up` icon (used on dark `bg-primary` cards)
- **Income amounts**: Always use `text-on-tertiary-fixed-variant` on light backgrounds
- **Expense amounts**: `text-on-surface font-medium` for regular, `text-error` for negative totals/burn rates

## Authentication

Server-side auth using Next.js `cookies()` API and Server Actions. No client-side token storage.

### Key Files

| File | Purpose |
|------|---------|
| `src/lib/api-client.ts` | `ApiClient` class: `serverApi` (backend) and `clientApi` (`/api` proxy) |
| `src/lib/session.ts` | DAL: `verifySession()`, `getUser()`, `refreshSession()` (server-only) |
| `src/lib/actions/auth.ts` | Server Actions: `login()`, `logout()` |
| `src/app/api/[...path]/route.ts` | API proxy: cookie→header forwarding, 401 refresh |
| `src/proxy.ts` | Optimistic cookie check for route protection (Next.js 16 middleware) |
| `src/app/api/auth/signout/route.ts` | Clears stale auth cookies and redirects to `/login` |
| `src/providers/auth-provider.tsx` | Thin context: receives `initialUser` from server |

### Auth Flow

- **Login**: Server Action → `POST /auth/tokens` → sets httpOnly cookies → `redirect('/')`
- **Page load**: Middleware checks cookie → dashboard layout calls `getUser()` server-side → passes to AuthProvider
- **API calls**: Client components call `/api/*` → proxy reads cookie, adds `Authorization` header → backend validates JWT
- **401 handling**: Proxy refreshes token server-side, retries request
- **Logout**: Server Action → `DELETE /auth/tokens` → deletes cookies → `redirect('/login')`

### Rules

- Never store tokens in `sessionStorage` or `localStorage`
- Never decode JWTs on the frontend — backend handles all JWT validation
- Use `import 'server-only'` in any file that reads cookies or handles sessions
- Use `verifySession()` in Server Components for defense-in-depth
- Use `useAuth()` in Client Components only for user data and logout

## API Client

Class-based `ApiClient` in `src/lib/api-client.ts`. Two instances: `serverApi` (backend direct) and `clientApi` (`/api` proxy). Server-side code uses `serverApi`, client-side uses `clientApi`. Never use raw `fetch()`. See `docs/api_client.md` for full reference.

## Data Fetching Pattern

1. Create a TanStack Query hook in `hooks/use-<domain>.ts`
2. Use `clientApi` from `lib/api-client.ts` for requests
3. Return `{ data, isLoading, error }` from the hook
4. Invalidate queries on mutations
5. The proxy handles auth — no token management in hooks

```tsx
import { clientApi } from "@/lib/api-client";

export function useTransactions(filters) {
  return useQuery({
    queryKey: ['transactions', filters],
    queryFn: () => clientApi.get('/transactions', { params: filters }),
  });
}
```

## i18n (Internationalization)

- **Library**: `react-i18next` with inline JSON resources (no HTTP loading)
- **Languages**: English (`en`) and Spanish (`es`)
- **Translation files**: `src/i18n/locales/en.json` and `es.json`
- **Provider chain**: Root layout → `I18nProvider` → Dashboard layout → `UserSettingsProvider` (syncs language to i18next)
- **Usage**: `const { t } = useTranslation()` in client components, then `t("nav.dashboard")`
- **Language switching**: User changes language in Settings → `PATCH /auth/settings` → `UserSettingsProvider` calls `i18n.changeLanguage()` → all `useTranslation()` consumers re-render instantly

## User Settings

- **Hook**: `useUserSettings()` / `useUpdateUserSettings()` in `hooks/use-user-settings.ts`
- **Provider**: `UserSettingsProvider` in `providers/user-settings-provider.tsx` — exposes `useSettings()` context
- **Fields**: `language`, `budgetName`, `primaryCurrency`, `supportedCurrencies`, `currencyLocale`, `baseIncome`
- **API**: `GET/PATCH /auth/settings` — maps camelCase ↔ snake_case via `toUserSettings()`/`toApiPayload()`

## Budget Business Logic

The frontend talks to a budget domain that owns its own data model on the backend (one `Budget` per tenant; period and base-income config live there, not on `user_setting`). The full reference is `backend/docs/budgets.md`. Frontend-relevant facts:

### Data Flow
The budget page uses a single API call: `GET /budgets/summary?month=YYYY-MM-DD`.

- **Hook**: `useBudgetsForDisplay(month, baseIncome)` in `hooks/use-budgets.ts`.
- Splits categories into `budgetInflow` / `budgetOutflow` groups.
- For outflow rows the `available` returned by the server is authoritative (it is a Postgres `GENERATED` column, `budgeted + activity + carryover_in`).
- For inflow rows the displayed "Budgetable" is recomputed locally from `baseIncome` (see below).

### Server-side vs frontend
- **Stored on `budget_category_allocation`**: `budgeted`, `activity`, `recurring_activity`, `other_activity`, `carryover_in`. Activity is written by transaction-side hooks on the backend in the same DB transaction as the transaction write.
- **Generated on the server**: `available = budgeted + activity + carryover_in`. The frontend should not recompute outflow `available`.
- **Recomputed on the frontend**: only the inflow "Budgetable" column under each Base Income mode and the sidebar "Remaining to Assign".

### Inline Budget Editing
- Categories without an allocation render with `id: null` and `$0.00`.
- On blur: `id` exists → `PUT /budgets/{id}` (update); `id` is null → `POST /budgets` (upsert).
- `pendingCreates` ref prevents duplicate POSTs for the same category during rapid editing.
- Form state is derived from props on each render (no stale `useState`).

### Base Income Setting (`baseIncome`)
Stored on `Budget.base_income_mode` server-side; surfaced through `useUserSettings` for backwards compatibility. Controls how inflow "Budgetable" is computed:

- `"expected"`: `available = budgeted` (the expected amount typed by user)
- `"current"`: `available = activity` (actual income received)
- `"larger"`: `available = Math.max(budgeted, activity)`

Also affects sidebar "Remaining to Assign" = `totalInflowAvailable + totalOutflow`.

### Carryover (rollover)
Configured per `BudgetCategory` on the backend. The frontend just reads `carryover` from each row and `general_pool_carryover` at the top level of `BudgetSummaryOut` and renders them — propagation happens server-side whenever `budgeted`, `activity`, or `carryover_in` upstream changes.

## Design Mockups

HTML reference designs are in `../stitch_budget_expense_tracker/` (27 mockups). These are reference only — not part of the build. The design system is fully documented above.

## Coding Conventions

- Prefer server components for static content; use `"use client"` only when state/interactivity is needed
- Co-locate components with their domain (e.g., `components/transactions/` for transaction-related components)
- Reusable cross-domain components go in `components/shared/` (e.g., `MonthNavigator`)
- Types go in `types/index.ts`; add new types there as the domain grows
- Keep pages thin — delegate to components
- Use the `cn()` helper from `lib/utils.ts` for conditional class names
- Use `formatCurrency()` from `lib/currency.ts` for all money display
- Mock data dates use `d(day)` helper in `lib/mock-data.ts` to generate current-month dates
- Form validation: inline error messages (`text-xs font-medium text-error`) + red ring on field (`ring-2 ring-error/30`) + toast for first error
- Pagination: default page size 10, options [10, 20, 50], styled toggle matching the view toggle pattern

## Documentation

Detailed docs in `docs/`:
- `building_the_project.md` — Dev setup, environment variables, commands, testing
- `app_architecture.md` — Request lifecycle, data fetching, hooks, types, providers, component patterns
- `design_system.md` — Full design system reference: colors, typography, component recipes, layout patterns

Project-wide rules and workflows are in `.claude/rules/` (auto-loaded).
