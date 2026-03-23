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

- **Backend**: Multi-tenant FastAPI with JWT auth, RBAC, tenant isolation, repository pattern, Unit of Work, Django-inspired filtering, and pagination. Domains: auth, tenant, security, account, category, transaction, recurrent, budget_allocation — all with full CRUD endpoints.
- **Frontend**: Next.js 15 App Router wired to the backend API via TanStack Query hooks. Pages: Dashboard, Transactions, Accounts, Budgets, Recurrent, Categories, Settings, Login, Register. Dashboard components still use mock data (no backend endpoints yet). Design follows the "Architectural Ledger" system.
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
