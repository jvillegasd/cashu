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
- `src/budget_allocation/` — Monthly budget allocations per category with copy support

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
