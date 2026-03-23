# Building the Project

## Prerequisites

- Node.js 20+
- [pnpm](https://pnpm.io/) (package manager)
- Backend API running on port 8000 (for API-connected development)

## Environment Variables

Create a `.env.local` file in `frontend/`:

| Variable | Description | Default |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Backend API base URL | `http://localhost:8000` |
| `NEXT_PUBLIC_USE_API` | Enable real API calls (`true`/`false`) | `false` |
| `NEXT_PUBLIC_ENABLE_REGISTRATION` | Show registration page and link | `false` |

## Local Development

```bash
# Install dependencies
pnpm install

# Start dev server (hot reload)
pnpm dev
```

The app will be available at `http://localhost:3000`.

## Docker Development

From the monorepo root:

```bash
make up           # Start all services (db + backend + frontend)
make frontend-dev # Start frontend dev server only
make down         # Stop all services
```

The Docker Compose service mounts the source directory and `node_modules` as volumes for hot reload.

## Production Build

```bash
pnpm build        # TypeScript check + production build
pnpm start        # Start production server
```

The build verifies TypeScript correctness and generates optimized static pages.

## Code Quality

```bash
pnpm lint         # ESLint
pnpm build        # TypeScript type-checking (strict mode)
```

## Testing

```bash
# Unit + hook tests (Vitest)
pnpm test

# Watch mode
pnpm test:watch

# Cypress component tests (headless)
pnpm cy:component

# Cypress e2e tests (requires dev server on :3000)
pnpm cy:e2e

# Cypress interactive mode
pnpm cy:open
```

## Adding UI Components

This project uses [shadcn/ui](https://ui.shadcn.com/) for primitives. Components are copy-pasted into `src/components/ui/` — do NOT manually edit these files.

To add a new shadcn component:

```bash
npx shadcn@latest add <component-name>
```

## Adding Icons

Icons use [Material Symbols Outlined](https://fonts.google.com/icons) loaded via Google Fonts in the root layout. Usage:

```tsx
<span className="material-symbols-outlined">icon_name</span>
```

Browse available icons at [fonts.google.com/icons](https://fonts.google.com/icons).
