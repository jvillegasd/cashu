# Cashu

Budget and expense tracker. Monorepo with a Python/FastAPI backend and a Next.js frontend.

## Monorepo Structure

```
cashu/
├── backend/    # Python 3.12 + FastAPI + SQLAlchemy + PostgreSQL
├── frontend/   # Next.js 15 + TypeScript + Tailwind CSS + shadcn/ui
```

Each subfolder has its own `CLAUDE.md` with detailed, domain-specific instructions:

- **`backend/CLAUDE.md`** — Architecture, patterns, coding standards, commands, and feature workflow for the Python/FastAPI backend. Agents working on backend code should read this.
- **`frontend/CLAUDE.md`** — Tech stack, project structure, design system tokens, component patterns, and conventions for the Next.js frontend. Agents working on frontend code should read this.

When working on a specific side of the stack, defer to the subfolder's CLAUDE.md for authoritative guidance. This root file provides only cross-cutting context.

## Project Overview

- **Backend**: Multi-tenant FastAPI with JWT auth, RBAC, tenant isolation, repository pattern, Unit of Work, Django-inspired filtering, and pagination. Domains: auth, tenant, security, account, category, transaction, recurrent, budget — all with full CRUD endpoints.
- **Frontend**: Next.js 15 App Router wired to the backend API via TanStack Query hooks. Pages: Dashboard, Transactions, Accounts, Budgets, Recurrent, Categories, Settings, Login, Register. Design follows the "Architectural Ledger" system. Full i18n support (EN/ES) via react-i18next.
- **User Settings**: Per-user preferences (language, currencies) stored in `user_setting` table, synced via `UserSettingsProvider`. Period and base-income config live on `Budget`, not `user_setting`.
- **Budget System**: One `Budget` per tenant owns period config and base-income mode. `BudgetPeriod` and `BudgetCategoryAllocation` are materialized in a rolling 12-past + 12-future window. `activity` is stored on the allocation row and updated by transaction-side hooks; `available` is a Postgres `GENERATED` column. Carryover propagates forward eagerly. `GET /budgets/summary` returns everything the budget page needs in one call. Full reference: [`backend/docs/budgets.md`](backend/docs/budgets.md).
- **Design mockups**: 27 HTML references in `stitch_budget_expense_tracker/` (not part of the build).

## Full Stack Commands

```bash
make up           # Start all services (db + backend + frontend)
make down         # Stop all services
make backend-test # Run backend tests
make frontend-dev # Start frontend dev server locally
```

## Infrastructure

- **Docker Compose** (`docker-compose.yml` at root): Orchestrates `db` (PostgreSQL 15), `backend` (FastAPI dev server on :8000), and `frontend` (Next.js dev server on :3000)
- **CI**: GitHub Actions in `.github/workflows/` — separate pipelines for backend and frontend, triggered by path filters
- **Backend package manager**: uv
- **Frontend package manager**: pnpm

## Docker — Important Rules

- **Code changes**: Use `docker compose restart backend` — the volume mount (`./backend:/backend`) syncs code automatically. No rebuild needed.
- **Rebuild image** (dependency changes): Use `docker compose up -d --build backend`.
- **NEVER use `--force-recreate`** on individual services — it cascades to dependencies via `depends_on` and recreates the `db` container, which can cause PostgreSQL data loss or stale connection errors ("relation does not exist").
- The `db` service has a healthcheck (`pg_isready`). The backend waits for it before starting.
- If you see "relation X does not exist" after a container restart, check if `alembic_version` exists but tables don't — if so, clear the stamp (`DELETE FROM alembic_version`) and re-run `alembic upgrade head`.
