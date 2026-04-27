# Backend — Cashu

Multi-tenant Python 3.12 + FastAPI backend for the Cashu budget and expense tracker.

**Scope**: Work only in `backend/`. Do not modify frontend files from this guide's context.

## Tech Stack

- Python 3.12 with `uv`
- FastAPI + Pydantic v2
- SQLAlchemy 2 async + PostgreSQL
- Alembic migrations
- JWT auth with refresh tokens
- Ruff, mypy, pytest

## Architecture

Backend code lives in `src/` and follows a domain-module layout:

```text
src/<domain>/
├── models.py
├── schemas.py
├── router.py
├── repositories.py
├── service.py
├── dependencies.py
├── exceptions.py
└── constants.py
```

Core patterns:

- Repository pattern via `src/repository.py`
- Unit of Work via `src/unit_of_work.py`
- Soft deletes through `deleted_at`
- Tenant isolation via tenant-aware base models and repositories
- Filter syntax like `?field[operator]=value`
- Pagination and RBAC provided through shared dependencies

## Commands

Run from `backend/`:

```bash
make up
make down
make test
make lint
make lint-fix
make format
make migrate
make seed
uv run pytest -m "not integration"
uv run pytest -m integration
```

## Standards

- Use 4-space indentation, explicit type hints, and clear names.
- Keep business logic in `service.py` and persistence in `repositories.py`.
- Avoid `print`, hardcoded config, duplicated logic, and unfinished TODOs.
- Use soft delete unless a model explicitly requires otherwise.
- Keep backend changes clean under Ruff, mypy, and pytest before handing off.

## Budget Rules

- One `Budget` per tenant owns period config and `base_income_mode`. Period and base-income settings are **not** on `user_setting`.
- `BudgetCategory` is the membership/rollover row, `BudgetPeriod` is the materialized period, `BudgetCategoryAllocation` holds the per-period × per-category numbers.
- `available` is a Postgres `GENERATED` column on the allocation row (`budgeted + activity + carryover_in`). Never assign to it.
- `activity` is **stored**, not recomputed. `transaction.service.{create,update,delete}_transaction` calls hooks in `src/budget/transaction_hooks.py` inside the same DB transaction.
- Carryover is propagated forward by `propagate_carryover_forward` whenever an upstream allocation's `budgeted`, `activity`, or `carryover_in` changes.
- Money is `Decimal` end-to-end internally; `Out` schemas use `float` only at the JSON boundary.
- `POST /budgets` is an upsert. `GET /budgets/summary` is the canonical budget-page endpoint and its wire format is unchanged from the pre-rewrite system.
- Full reference: [`docs/budgets.md`](docs/budgets.md). Design rationale: [`docs/specs/budget-system-rewrite/plan.md`](docs/specs/budget-system-rewrite/plan.md).

## Docs

Read these before larger changes:

- `docs/building_the_project.md`
- `docs/database_schema.md`
- `docs/service_architecture.md`
- `docs/specs/` for active feature specs
