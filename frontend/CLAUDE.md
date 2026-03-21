# Frontend — Cashu

Next.js 15 frontend for the Cashu budget and expense tracker.

**Scope**: This agent works exclusively in `frontend/`. Do not modify backend files.

@AGENTS.md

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

## Design System

Based on the DESIGN.md spec ("The Architectural Ledger"). Tokens are defined in `src/app/globals.css`.

### Key Principles

- **No-line rule**: Separate sections via background color shifts, NOT borders
- **Surface hierarchy**: `surface` (#f8f9ff) → `surface-container-low` (#eff4ff) → `surface-container` (#e5eeff) → `surface-container-lowest` (#ffffff for cards)
- **Ambient shadows**: `shadow-ambient` class — `0px 12px 32px rgba(11, 28, 48, 0.06)`
- **Glass nav**: `glass-nav` class — 80% opacity + 20px backdrop-blur
- **Ghost borders**: Use `border-outline-variant/15` only when contrast is needed
- **No pure black**: Always use `text-on-surface` (#0b1c30), never `text-black`
- **Rounded corners**: 4px default (`rounded`), 12px for large cards (`rounded-xl`)
- **Typography**: Inter variable weight; dramatic scale shifts (`text-4xl font-extrabold` for headlines, `text-xs font-bold uppercase tracking-widest` for labels)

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
| `error` | #ba1a1a | Errors, negative amounts |
| `tertiary-fixed` | #6ffbbe | Positive values, income |
| `on-tertiary-fixed-variant` | #005236 | Text on green backgrounds |

### Icons

Material Symbols Outlined loaded via Google Fonts in root layout. Usage:
```tsx
<span className="material-symbols-outlined">icon_name</span>
```

### Component Patterns

- **Side drawers** (right modals): Use shadcn `Sheet` component (`side="right"`)
- **Confirmation modals**: Use shadcn `Dialog` component
- **Toasts**: Use `sonner` (via shadcn Sonner component)
- **Tables**: Use the grid layout pattern (`grid grid-cols-12`) from mockups, NOT the shadcn Table
- **Hover states**: `hover:bg-surface-container-high rounded-xl transition-colors`

## Data Fetching Pattern

Currently using mock data in `lib/mock-data.ts`. When wiring to the backend API:

1. Create a TanStack Query hook in `hooks/use-<domain>.ts`
2. Use `apiClient` from `lib/api-client.ts` for requests
3. Return `{ data, isLoading, error }` from the hook
4. Invalidate queries on mutations

```tsx
// Example pattern
export function useTransactions(filters) {
  return useQuery({
    queryKey: ['transactions', filters],
    queryFn: () => apiClient.get('/transactions', { params: filters }),
  });
}
```

## Design Mockups

HTML reference designs are in `../stitch_budget_expense_tracker/` (27 mockups). The design system doc is at `../stitch_budget_expense_tracker/equinox_ledger/DESIGN.md`. These are reference only — not part of the build.

## Coding Conventions

- Prefer server components for static content; use `"use client"` only when state/interactivity is needed
- Co-locate components with their domain (e.g., `components/transactions/` for transaction-related components)
- Types go in `types/index.ts`; add new types there as the domain grows
- Keep pages thin — delegate to components
- Use the `cn()` helper from `lib/utils.ts` for conditional class names
- Use `formatCurrency()` from `lib/currency.ts` for all money display
