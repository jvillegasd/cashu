<p align="center">
  <img src="frontend/src/app/icon.svg" alt="Cashu" width="120" height="120">
</p>
<h1 align="center">Cashu</h1>
<p align="center">A modern budget and expense tracker built with FastAPI and Next.js</p>

<p align="center">
  <a href="https://github.com/jvillegasd/cashu/actions/workflows/ci.yml">
    <img src="https://github.com/jvillegasd/cashu/actions/workflows/ci.yml/badge.svg?branch=main" alt="Backend CI">
  </a>
  <a href="https://github.com/jvillegasd/cashu/actions/workflows/frontend-ci.yml">
    <img src="https://github.com/jvillegasd/cashu/actions/workflows/frontend-ci.yml/badge.svg?branch=main" alt="Frontend CI">
  </a>
  <img src="https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/Next.js-15-black?logo=next.js&logoColor=white" alt="Next.js 15">
  <img src="https://img.shields.io/badge/FastAPI-0.116-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-15-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL 15">
  <img src="https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose">
</p>

---

## Overview

Cashu is a full-stack personal finance application for tracking budgets, expenses, accounts, and recurring transactions. It features a multi-tenant architecture with role-based access control, a zero-based budgeting system, and a polished UI built on a custom design system.

### Key Features

- **Budget Management** — Zero-based budgeting with monthly allocations, activity tracking, and remaining balance computation
- **Transaction Tracking** — Full CRUD with filtering, pagination, calendar view, and CSV import
- **Account Management** — Support for cash, credit, investment, and loan accounts with net worth tracking
- **Recurring Transactions** — Automatic tracking of subscriptions and bills
- **Category System** — Grouped categories with income/expense separation and visibility controls
- **Multi-tenant** — Tenant isolation with invitations and role-based access control (RBAC)
- **Admin Panel** — User management, system metrics, and RBAC enforcement
- **Internationalization** — Full EN/ES support via react-i18next
- **GDPR Compliance** — Frontend security compliance and data privacy features

## Architecture

```
cashu/
├── backend/          # Python 3.12 + FastAPI + SQLAlchemy + PostgreSQL
├── frontend/         # Next.js 15 + TypeScript + Tailwind CSS v4 + shadcn/ui
└── docker-compose.yml
```

### Backend

- **FastAPI** with async SQLAlchemy 2.0 and AsyncPG
- **Repository pattern** with Unit of Work for clean data access
- **JWT authentication** with refresh token rotation (HttpOnly cookies)
- **RBAC** with permission-based authorization
- **Alembic** for database migrations
- **Django-inspired filtering** with `?field[operator]=value` query syntax
- Domains: `auth`, `tenant`, `security`, `account`, `category`, `transaction`, `recurrent`, `budget`

### Frontend

- **Next.js 15** App Router with server-side authentication
- **TanStack Query v5** for data fetching and cache management
- **React Hook Form + Zod** for form handling and validation
- **Tailwind CSS v4** with a custom "Architectural Ledger" design system
- **shadcn/ui** component library (Radix primitives)
- **Recharts** for data visualization

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose
- [Node.js](https://nodejs.org/) 20+ and [pnpm](https://pnpm.io/)
- [Python 3.12](https://www.python.org/) and [uv](https://docs.astral.sh/uv/)

### Quick Start

```bash
# Clone the repository
git clone https://github.com/jvillegasd/cashu.git
cd cashu

# Start all services (PostgreSQL + Backend + Frontend)
make up

# The app is now running:
#   Frontend → http://localhost:3000
#   Backend  → http://localhost:8000
#   Database → localhost:5432
```

### Environment Variables

Create a `backend/.env` file based on the backend's configuration requirements. The Docker Compose file provides sensible defaults for the database connection.

## Commands

| Command | Description |
|---------|-------------|
| `make up` | Start all services (db + backend + frontend) |
| `make down` | Stop all services |
| `make logs` | Show logs for all services |
| `make backend-test` | Run backend tests |
| `make backend-lint` | Run backend linting (Ruff) |
| `make backend-migrate` | Run database migrations (Alembic) |
| `make frontend-dev` | Start frontend dev server locally |
| `make frontend-build` | Build frontend for production |
| `make frontend-lint` | Run frontend linting (ESLint) |

## Testing

### Backend

```bash
cd backend

uv run pytest                        # All tests
uv run pytest -m "not integration"   # Unit tests only
uv run pytest -m integration         # Integration tests (requires running db)
```

### Frontend

```bash
cd frontend

pnpm test              # Vitest unit + hook tests
pnpm test:watch        # Vitest in watch mode
pnpm cy:component      # Cypress component tests (headless)
pnpm cy:e2e            # Cypress e2e tests (requires dev server)
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.0, Pydantic 2, Alembic |
| **Frontend** | Next.js 15, React 19, TypeScript, Tailwind CSS v4, shadcn/ui |
| **Database** | PostgreSQL 15 |
| **Auth** | JWT (HS256) + HttpOnly refresh cookies |
| **Data Fetching** | TanStack Query v5, Axios |
| **Forms** | React Hook Form, Zod |
| **Charts** | Recharts |
| **i18n** | react-i18next (EN/ES) |
| **Testing** | pytest, Vitest, Cypress |
| **CI/CD** | GitHub Actions |
| **Infra** | Docker Compose |
| **Package Mgmt** | uv (backend), pnpm (frontend) |

## CI/CD

The project uses GitHub Actions with separate pipelines:

- **Backend CI** — Triggered on changes to `backend/`, runs linting and tests
- **Frontend CI** — Triggered on changes to `frontend/`, runs linting and tests
- **Pre-commit Checker** — Validates pre-commit hooks
- **uv Lock Checker** — Ensures `uv.lock` is up to date

## Project Structure

```
cashu/
├── .github/workflows/       # CI/CD pipelines
├── backend/
│   ├── src/                 # Application source
│   │   ├── auth/            # Authentication & JWT
│   │   ├── tenant/          # Multi-tenancy
│   │   ├── security/        # RBAC & permissions
│   │   ├── account/         # Financial accounts
│   │   ├── category/        # Categories & groups
│   │   ├── transaction/     # Transactions
│   │   ├── recurrent/       # Recurring transactions
│   │   └── budget/             # Budget, periods, allocations, rollover
│   ├── alembic/             # Database migrations
│   ├── tests/               # Unit & integration tests
│   └── seeds/               # Database seeders
├── frontend/
│   ├── src/
│   │   ├── app/             # Next.js App Router pages
│   │   ├── components/      # UI components by domain
│   │   ├── hooks/           # TanStack Query hooks
│   │   ├── lib/             # Utilities & API client
│   │   ├── types/           # TypeScript interfaces
│   │   ├── providers/       # React context providers
│   │   └── i18n/            # Translations (EN/ES)
│   └── cypress/             # Component & E2E tests
├── docker-compose.yml       # Service orchestration
└── Makefile                 # Root-level commands
```
