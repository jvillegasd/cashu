# Backend — Cashu

Multi-tenant Python 3.12 + FastAPI backend for the Cashu budget and expense tracker.

**Scope**: This agent works exclusively in `backend/`. Do not modify frontend files.

## Tech Stack

- **Python 3.12** with **uv** package manager
- **FastAPI** (async) with **Pydantic 2.0** validation
- **SQLAlchemy 2.0** (async) with **AsyncPG** driver
- **PostgreSQL 15+**
- **Alembic** for migrations (auto-generation)
- **JWT (HS256)** + refresh tokens (HttpOnly cookies) for auth
- **Ruff** for linting/formatting, **mypy** for type checking, **pytest** for tests

## Architecture

Module-per-domain structure. Each domain (e.g., `src/auth/`) contains:

```
src/<domain>/
├── models.py         # SQLAlchemy ORM models
├── schemas.py        # Pydantic input/output schemas
├── router.py         # FastAPI APIRouter with endpoints
├── repositories.py   # Domain repos extending BaseRepository
├── service.py        # Business logic (pure functions)
├── dependencies.py   # FastAPI dependency callables
├── exceptions.py     # HTTP exceptions
├── constants.py      # String constants
└── utils.py          # Domain utilities
```

### Key Patterns

- **Repository pattern**: `BaseRepository[T]` for generic CRUD, `TenantableRepository[T]` auto-injects `tenant_id`
- **Unit of Work**: `UnitOfWork` context manager (async), auto-commits/rollbacks, repositories accessed as properties
- **Soft delete**: All models use `deleted_at` field, never physically delete
- **Tenant isolation**: `TenantableBase` adds `tenant_id` FK, `TenantableRepository` auto-filters
- **Django-inspired filtering**: `FilterSet` with `?field[operator]=value` query syntax
- **Pagination**: `PaginationParams` (1-based pages, max 100, default 20)
- **RBAC**: `RBACAuthorizer("permission_name")` dependency

### Key Files

| File | Purpose |
|------|---------|
| `src/repository.py` | Generic CRUD base (create, find_all, search, bulk ops) |
| `src/unit_of_work.py` | Transaction manager, repository access, `get_unit_of_work`, `UnitOfWorkDependency` |
| `src/models.py` | Base model with soft delete + timestamps |
| `src/dependencies.py` | Tenantable UoW, pagination, filters, RBAC (re-exports `UnitOfWorkDependency` from `unit_of_work`) |
| `src/middlewares.py` | CORS, security headers, response time |
| `src/settings.py` | Environment config loader |

### Current Domains

**Infrastructure:**
- `src/auth/` — Login, register, password reset, JWT tokens, refresh rotation
- `src/tenant/` — Tenant CRUD, invitations
- `src/security/` — Roles, permissions, RBAC

**Budget & Expense (tenantable):**
- `src/account/` — Financial accounts (cash, credit, investment, loan) with CRUD
- `src/category/` — Categories and category groups with nested relationships
- `src/transaction/` — Financial transactions with account/category/recurrent FKs
- `src/recurrent/` — Recurring transactions (subscriptions, bills)
- `src/budget/` — One `Budget` per tenant owns period config and primary currency. `BudgetCategory` is the membership/rollover row, `BudgetPeriod` materializes a single period (e.g. one row per month), and `BudgetCategoryAllocation` holds the per-period × per-category numbers. `available` is a PostgreSQL `GENERATED` column. Activity is **stored** and kept current via transaction-side hooks; carryover is propagated eagerly into later periods.

## Commands

```bash
# Development (from backend/)
make up              # Start backend + db via Docker
make down            # Stop services
make test            # Run all tests (uv run pytest)
make lint            # Ruff check
make lint-fix        # Ruff auto-fix
make format          # Ruff format
make migrate         # Alembic upgrade head
make seed            # Run database seeders

# Tests
uv run pytest                           # All tests
uv run pytest -m "not integration"      # Unit tests only
uv run pytest -m integration            # Integration tests only
uv run pytest tests/unit/auth/          # Specific domain

# Migrations
alembic revision --autogenerate -m "description"
alembic upgrade head
alembic downgrade -1
```

## Budget Business Logic

### Data Model
Four entities (see `src/budget/models.py`):
- `budget` — one row per tenant, owns `period_type` (`monthly` / `days`), `period_anchor`, `period_interval`, `base_income_mode`, and `primary_currency`. Unique partial index on `tenant_id` (active rows).
- `budget_category` — membership row joining `budget` to `category`, plus `rollover_type` (`none` / `enabled`) and `rollover_start_period_id`.
- `budget_period` — a materialized period for a budget; `period_start` / `period_end`. Unique partial index on `(budget_id, period_start)` (active rows).
- `budget_category_allocation` — the workhorse, one row per `(period, category)`. Stores `budgeted`, `activity`, `recurring_activity`, `other_activity`, `carryover_in` as `Numeric(19, 4)`. **`available` is a PostgreSQL `Computed` column (`budgeted + activity + carryover_in`, persisted)** — never assign to it directly.

### Materialization
- **Rolling window**: `materialize_window` materializes 12 past + current + 12 future periods per budget. Wired into the daily APScheduler job via `src/budget/jobs.run_daily_budget_materialization`.
- **Lazy fallback**: `get_or_create_period` materializes on demand for any reference date outside the window. `BudgetPeriodRepository.insert_if_missing` uses `INSERT … ON CONFLICT DO NOTHING` so concurrent requests for the same period don't trip the unique partial index.
- **Category bootstrap**: `ensure_budget_categories` inserts a `budget_category` row for every tenant category that doesn't yet have one (also via `ON CONFLICT DO NOTHING`).

### Transaction hooks
`src/budget/transaction_hooks.py` provides three entry points called inside the same `UnitOfWork` as the transaction write — atomicity is guaranteed:
- `apply_transaction(uow, txn)` — after create
- `revert_transaction(uow, txn)` — before delete
- `reapply_transaction(uow, old, new)` — on update (revert old + apply new; handles category swaps)

Each hook resolves the budget, lazily materializes the covering period, finds the matching allocation, increments `activity` (and either `recurring_activity` or `other_activity` based on `recurrent_id`), and propagates carryover forward.

### Carryover (`src/budget/carryover.py`)
- When `rollover_type = 'enabled'`, period N+1's `carryover_in` mirrors period N's `available`. Both surplus and overspend roll forward.
- Periods strictly before `rollover_start_period_id` are forced to `carryover_in = 0`.
- `propagate_carryover_forward` short-circuits as soon as a downstream allocation already has the expected `carryover_in`.

### Money handling
- Monetary fields are `Decimal` end-to-end (model annotations, In schemas, service arithmetic, transaction-hook plumbing).
- `Out` schemas remain `float` so the wire format is unchanged. The conversion happens only at the projection boundary in `_to_budget_out` and the summary builder.

### Endpoints (key ones)
- `GET /budgets/summary?month=…` — single-call summary: per-category numbers, inflow/outflow totals, `general_pool_carryover`. Hidden categories/groups are excluded.
- `POST /budgets` — upsert one allocation row for `(month, category)` with a budgeted amount.
- `POST /budgets/move` — move budgeted amount between two non-income categories within the same period (uses `pg_advisory_xact_lock` via `uow.toctou_lock`).
- `POST /budgets/copy` — copy budgeted amounts between periods.
- `GET /budgets/suggestions?month=…&category_id=…` — previous-period budget/activity, 3-month average, projected recurring, `left_to_budget`.
- `GET /budget` / `PUT /budget` — settings (period_type, period_anchor, period_interval, base_income_mode).
- `POST /budget/reconcile?period_start=…` — recomputes `activity` totals from raw transactions for a period and propagates carryover.
- `GET / POST / PUT / DELETE /budget/categories[/{id}]` — manage `budget_category` rows including rollover settings.

### Base Income mode
`Budget.base_income_mode` (`expected` / `current` / `larger`) controls how inflow available is derived for the suggestions endpoint and the sidebar "Remaining to Assign":
- `expected`: budgeted amount
- `current`: actual income activity
- `larger`: max(budgeted, activity)

## Coding Standards

### Forbidden

- `print` statements in production code
- Hardcoded values (use constants/configs)
- Code duplication
- Ignored errors/exceptions
- TODOs in final code

### Required

- Soft-delete all models (unless explicitly specified otherwise)
- UTC conversion for datetime fields
- Meaningful names, early returns, explicit error handling
- Repository pattern for all data access
- 100% clean: ruff, mypy, pytest must all pass

## Feature Development Workflow

New features follow a spec-driven process via skills (see `.claude/rules/workflows.md`):

1. `/spec-requirements` → `docs/specs/<feature>/requirements.md` — EARS notation user stories
2. `/spec-design` → `docs/specs/<feature>/design.md` — Architecture (no code)
3. `/spec-tasks` → `docs/specs/<feature>/tasks.md` — Implementation plan with subtasks
4. `/spec-execute` → Implement tasks one by one
5. `/spec-review` → Code review, fix issues, iterate until clean

## Documentation

Detailed docs in `docs/`:
- `building_the_project.md` — Dev setup, Docker, env vars, migrations
- `database_schema.md` — Models, relationships, conventions
- `service_architecture.md` — Request lifecycle, patterns, filtering, pagination

Project-wide rules and workflows are in `.claude/rules/` (auto-loaded).
