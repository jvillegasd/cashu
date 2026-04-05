# Frontend — Cashu

Next.js frontend for the Cashu budget and expense tracker.

**Scope**: Work only in `frontend/`. Do not modify backend files from this guide's context.

**Version note**: The project currently uses Next.js 16. Verify unfamiliar APIs against the installed version before introducing new patterns.

## Tech Stack

- Next.js App Router + TypeScript
- Tailwind CSS v4
- shadcn/ui primitives in `src/components/ui/`
- TanStack Query for data fetching
- React Hook Form + Zod
- Axios API client
- Vitest and Cypress
- `pnpm`

## Project Structure

```text
src/
├── app/          # Routes, layouts, server components
├── components/   # UI by feature area
├── hooks/        # TanStack Query hooks
├── lib/          # API client, utilities, session helpers
├── providers/    # Query, auth, i18n, theme, settings
└── types/        # Shared TypeScript types
```

Key routes live under `src/app/(auth)`, `src/app/(dashboard)`, and `src/app/(marketing)`.

## Commands

Run from `frontend/`:

```bash
pnpm dev
pnpm build
pnpm lint
pnpm test
pnpm cy:component
pnpm cy:e2e
```

## Standards

- Use 2-space indentation, double quotes, and semicolons.
- Keep file names in kebab-case such as `category-sheet.tsx`.
- Put data access behind hooks in `src/hooks/`; do not scatter raw requests across components.
- Prefer `clientApi` or `serverApi` from `src/lib/api-client.ts` over raw `fetch()`.
- Keep auth server-side: no token storage in `localStorage` or `sessionStorage`.

## UI System

The design language is defined in `src/app/globals.css` and the frontend docs.

- Prefer surface changes over hard dividers.
- Use `bg-surface-container-lowest rounded-xl shadow-ambient` for cards.
- Use `text-on-surface` instead of pure black.
- Treat `error` as critical-only; normal expenses are not automatically red alerts.

## Data & i18n

- API calls from client components should flow through `/api/*` via the proxy.
- Query hooks live in `src/hooks/use-*.ts`.
- Translations live in `src/i18n/locales/en.json` and `es.json`.
- User settings and language are coordinated through `UserSettingsProvider`.

## Docs

Read these before larger UI or architecture changes:

- `docs/app_architecture.md`
- `docs/api_client.md`
- `docs/design_system.md`
- `docs/specs/` for active feature specs
