# Repository Guidelines

## Project Structure & Module Organization
This repository is split into `backend/` and `frontend/`, with shared orchestration in the root `Makefile` and `docker-compose.yml`.

- `backend/src/`: FastAPI application code. Domain modules such as `auth/`, `account/`, `transaction/`, and `notification/` follow a consistent `router.py`, `service.py`, `repositories.py`, `schemas.py`, `models.py` layout.
- `backend/tests/`: pytest suite, divided into `unit/` and `integration/`.
- `backend/alembic/versions/`: database migrations.
- `frontend/src/app/`: Next.js App Router pages and layouts.
- `frontend/src/components/`, `hooks/`, `lib/`, `providers/`, `types/`: UI, data hooks, utilities, context providers, and shared types.
- `frontend/public/`: static assets.

## Build, Test, and Development Commands
Use the root commands when working across the full stack:

- `make up`: start `db`, backend, and frontend via Docker.
- `make down`: stop all services.
- `make backend-test` / `make backend-lint`: run backend pytest or Ruff checks.
- `make frontend-dev`: run the Next.js dev server locally.
- `make frontend-build` / `make frontend-lint`: build or lint the frontend.

Backend-only commands run from `backend/`:

- `make test`: run pytest with `uv`.
- `make lint` / `make format`: run Ruff checks or formatting.
- `make migrate`: apply Alembic migrations inside the container.

Frontend-only commands run from `frontend/`:

- `pnpm dev`, `pnpm build`, `pnpm lint`
- `pnpm test`: run Vitest.
- `pnpm cy:component` or `pnpm cy:e2e`: run Cypress suites.

## Coding Style & Naming Conventions
Python uses 4-space indentation, type hints, and Ruff formatting. Keep backend modules aligned with the existing domain pattern and place migrations in `backend/alembic/versions/` with descriptive snake_case names.

TypeScript and React use 2-space indentation, double quotes, and semicolons. Frontend files use descriptive kebab-case names such as `category-sheet.tsx`; hooks use `use-*.ts`; tests live beside source as `*.test.ts` or `*.test.tsx`.

## Testing Guidelines
Backend tests use `pytest`; integration tests require PostgreSQL and are marked `integration`. Example: `uv run pytest -m "not integration"`.

Frontend unit tests use Vitest with `jsdom` and live under `src/**/*.test.{ts,tsx}`. Cypress specs use `cypress/**/*.cy.{ts,tsx}`.

## Commit & Pull Request Guidelines
Recent history favors short, imperative commit subjects in Title Case, for example `Add in-app notification system` or `Fix all mypy strict type errors across backend`. Keep subjects specific and scoped.

PRs should include a concise description, linked issue or task when applicable, test evidence, and screenshots for UI changes. Call out migrations, new environment variables, or breaking API changes explicitly.
