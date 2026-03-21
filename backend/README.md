# Python FastAPI Backend Template

A production-ready, multi-tenant Python 3.12 + FastAPI backend template with JWT authentication, RBAC, repository pattern, and Unit of Work for transaction management.

## Features

- **Multi-Tenancy** — Automatic tenant isolation at every layer (model, repository, dependency injection)
- **Authentication** — JWT access tokens + refresh token rotation with configurable session limits
- **RBAC** — Role-based access control with granular permissions
- **Repository Pattern** — Generic CRUD with soft deletes, filtering, pagination, and bulk operations
- **Unit of Work** — Transaction management with automatic commit/rollback
- **Filtering** — Django-inspired `FilterSet` system with bracket operators (`?name[ilike]=abc%`)
- **Pagination** — Standardized paginated responses with computed metadata
- **Security Headers** — CSP, HSTS, X-Frame-Options, and more via middleware
- **Email** — Transactional emails (welcome, password reset, invitations) via Resend + Jinja2
- **Docker** — Multi-stage builds for development and production
- **Testing** — Unit and integration test infrastructure with per-test DB rollback

## Tech Stack

| Category | Technology |
|---|---|
| Framework | FastAPI 0.116, Uvicorn, Gunicorn |
| Database | PostgreSQL 15+, SQLAlchemy 2.0 (async), Alembic |
| Auth | PyJWT (HS256), Bcrypt |
| Validation | Pydantic v2 |
| Email | Resend, Jinja2 |
| Testing | pytest, pytest-asyncio, httpx, pytest-mock |
| Code Quality | Ruff, MyPy, Bandit, pre-commit |
| Package Manager | [uv](https://docs.astral.sh/uv/) |

## Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/)
- Docker & Docker Compose
- PostgreSQL 15+ (or use Docker)

### Setup

```bash
# Clone the repository
git clone git@github.com:jvillegasd/backend-template.git
cd backend-template

# Copy environment variables
cp .env.example .env
# Edit .env with your values (especially JWT_SECRET, DATABASE_*)

# Install dependencies
uv sync

# Start the database
docker compose up -d db

# Run migrations
uv run alembic upgrade head

# Seed the database (optional)
uv run python -m seeds.seeder

# Start the dev server
uv run uvicorn src.main:app --reload --port 8000
```

The API is available at `http://localhost:8000`. Swagger docs at `/docs` (DEV mode only).

### Docker Development

```bash
make up          # Start app + database
make migrate     # Run migrations
make seed        # Seed database
make logs        # Tail logs
make down        # Stop everything
```

## Project Structure

```
src/
├── auth/                  # Authentication module
│   ├── constants.py       # Role names, error codes, time constants
│   ├── dependencies.py    # JWT parsing, user validation
│   ├── exceptions.py      # Auth-specific HTTP exceptions
│   ├── jwt_utils.py       # Token creation and decoding
│   ├── models.py          # AuthUser, AuthRefreshToken
│   ├── repositories.py    # User and token repositories
│   ├── router.py          # /auth endpoints
│   ├── schemas.py         # Request/response schemas
│   ├── security.py        # Password hashing (bcrypt)
│   ├── service.py         # Auth business logic
│   ├── settings.py        # JWT config, session limits
│   └── utils.py           # Cookie helpers
├── security/              # RBAC module
│   ├── dependencies.py    # RBACAuthorizer callable
│   ├── models.py          # SecurityRole, SecurityPermission, SecurityRolePermission
│   ├── repositories.py    # Role and permission repositories
│   └── service.py         # Permission lookup logic
├── tenant/                # Multi-tenancy module
│   ├── models.py          # Tenant, TenantInvitation, TenantableBase
│   ├── repositories.py    # TenantRepository, TenantInvitationRepository
│   ├── router.py          # /tenants endpoints (invitations, user management)
│   ├── service.py         # Tenant business logic
│   └── settings.py        # Invitation config, feature flags
├── templates/             # Jinja2 email templates
├── constants.py           # Filter operators, DB naming conventions
├── dependencies.py        # UnitOfWork injection, filter parsing, pagination
├── exceptions.py          # Base HTTP exceptions
├── interfaces.py          # IUnitOfWork abstract interface
├── main.py                # FastAPI app with middleware stack
├── middlewares.py          # SecurityHeaders, ResponseTime
├── models.py              # Base model (soft delete, timestamps)
├── pagination.py          # PaginationParams, PaginationResult, PaginationResponse
├── repository.py          # BaseRepository (generic CRUD)
├── schemas.py             # QueryFilter, BaseFilterSet, FilterField
├── settings.py            # App configuration (Pydantic Settings)
├── unit_of_work.py        # UnitOfWork implementation
└── utils.py               # Utility functions
```

## Architecture

### Request Lifecycle

```
HTTP Request
  → Middleware (CORS, SecurityHeaders, ResponseTime, RequestId)
  → Router (FastAPI APIRouter)
  → Dependencies (JWT → user validation → UnitOfWork injection)
  → Route handler
  → Service (business logic)
  → Repository (SQL via SQLAlchemy)
  → UnitOfWork (commit / rollback)
  → Response
```

### Module Convention

Each domain module follows the same structure:

```
src/<domain>/
├── constants.py      # Error codes, string constants
├── dependencies.py   # FastAPI dependency callables
├── exceptions.py     # Domain-specific HTTP exceptions
├── models.py         # SQLAlchemy ORM models
├── repositories.py   # Data access (extends BaseRepository)
├── router.py         # FastAPI APIRouter with endpoints
├── schemas.py        # Pydantic models (input/output/filters)
└── service.py        # Business logic (pure functions)
```

## Core Patterns

### Unit of Work

Manages database transactions and provides access to repositories within a single session:

```python
# Non-tenant endpoint (registration, login)
async with UnitOfWork() as uow:
    user = await uow.auth_users.create(name="John", email="john@example.com")
    role = await uow.security_roles.get_by_name(role_name="user")

# Tenant-scoped endpoint
async with UnitOfWork(tenant_id=42) as uow:
    invitation = await uow.tenant_invitations.create(email="new@user.com")
    # tenant_id is auto-injected into all tenantable operations
```

In FastAPI endpoints, use the provided dependencies:

```python
@router.get("/items")
async def list_items(uow: UnitOfWorkDependency):
    return await uow.items.find_all()

@router.get("/tenant-items")
async def list_tenant_items(uow: TenantableUnitOfWorkDependency):
    return await uow.tenant_items.find_all()  # auto-filtered by tenant
```

### Repository Pattern

`BaseRepository[T]` provides generic CRUD operations:

```python
# Create
item = await repo.create(name="Widget", price=9.99)

# Read
item = await repo.get_by_id(1)                          # raises NotFound if missing
items = await repo.find_all(filters=filters, pagination=params)
exists = await repo.exists(filters=[...])

# Update
updated = await repo.update_by_id(1, name="New Name")

# Delete
await repo.delete_by_id(1)       # soft delete (sets deleted_at)
await repo.hard_delete_by_id(1)  # permanent delete

# Bulk
await repo.bulk_create([{"name": "A"}, {"name": "B"}])

# Search (OR logic)
results = await repo.search(filters=[...], pagination=params)
```

`TenantableRepository[T]` extends `BaseRepository` with automatic tenant isolation:
- Injects `WHERE tenant_id = ?` into every query
- Auto-sets `tenant_id` on `create()`
- Rejects cross-tenant records in `bulk_update()`

### Filtering System

Define allowed filters using a Django-inspired `FilterSet`:

```python
from typing import ClassVar
from src.schemas import BaseFilterSet, FilterField

class ItemFilterSet(BaseFilterSet):
    name: ClassVar[FilterField] = FilterField(
        field_name="name",
        allowed_operators=["[eq]", "[ne]", "[ilike]", "[like]"],
    )
    status: ClassVar[FilterField] = FilterField(
        field_name="status",
        allowed_operators=["[eq]", "[in]"],
    )
    tenant__name: ClassVar[FilterField] = FilterField(
        field_name="name",
        allowed_operators=["[eq]", "[ilike]"],
        relation_table_name="tenant",
    )
```

Use in endpoints:

```python
@router.get("/items")
async def list_items(
    filters: Annotated[list[QueryFilter], Depends(get_filters_with_filter_set(ItemFilterSet))],
    pagination: PaginationDependency,
    uow: TenantableUnitOfWorkDependency,
):
    return await uow.items.find_all(filters=filters, pagination=pagination)
```

Query: `GET /items/?name[ilike]=widget%&status[in]=[1,2]&page=1&page_size=20&sort_by=created_at&sort_order=desc`

Available operators: `[eq]`, `[ne]`, `[gt]`, `[lt]`, `[ge]`, `[le]`, `[like]`, `[ilike]`, `[not_ilike]`, `[in]`, `[not_in]`, `[is_null]`, `[is_not_null]`

### Pagination

Every paginated response returns:

```json
{
  "items": [...],
  "total": 100,
  "page": 1,
  "page_size": 20,
  "total_pages": 5,
  "has_next": true,
  "has_prev": false
}
```

Use `page=-1` to retrieve all records without pagination.

## Authentication

### Endpoints

| Method | Path | Description | Auth |
|---|---|---|---|
| `POST` | `/auth/` | Register tenant + owner user | Public |
| `POST` | `/auth/register-invitation` | Register via invitation token | Public |
| `POST` | `/auth/tokens` | Login (returns JWT + refresh token) | Public |
| `PUT` | `/auth/tokens` | Refresh access token | Cookie |
| `DELETE` | `/auth/tokens` | Logout (expires refresh token) | Cookie |
| `GET` | `/auth/me` | Get current user info | Bearer |
| `POST` | `/auth/password-reset` | Request password reset email | Public |
| `PUT` | `/auth/password-reset/confirm` | Confirm password reset | Token |

### Token Flow

1. **Login** — Validates credentials, creates refresh token in DB, sets HttpOnly cookie, returns `{ access_token, refresh_token }`
2. **Refresh** — Validates cookie-based refresh token, rotates to new token, expires old one
3. **Logout** — Expires refresh token, deletes cookie

Access tokens are HS256-signed JWTs. Refresh tokens are random 64-char strings stored in DB (21-day expiry). Max 5 active sessions per user (oldest evicted).

### Password Policy

Minimum 8 characters with at least one lowercase, uppercase, digit, and special character.

## Authorization (RBAC)

Use `RBACAuthorizer` as a FastAPI dependency to enforce permissions:

```python
@router.delete("/items/{item_id}", dependencies=[Depends(RBACAuthorizer("can_delete_items"))])
async def delete_item(item_id: int, uow: TenantableUnitOfWorkDependency):
    await uow.items.delete_by_id(item_id)
```

Seeded roles: `user` (default), `tenant_owner`.

## Multi-Tenancy

Tenant isolation is enforced at every layer:

- **Model** — `TenantableBase` adds `tenant_id` FK to all tenant-scoped tables
- **Repository** — `TenantableRepository` injects `WHERE tenant_id = ?` and auto-sets it on `create()`
- **Dependency Injection** — `get_tenantable_unit_of_work` reads `tenant_id` from the authenticated user's JWT (never from headers or body)
- **Cross-tenant safety** — `bulk_update()` rejects records with mismatched `tenant_id`; `get_by_id()` adds explicit `tenant_id` condition

### Adding a New Tenant-Scoped Domain

1. Create the module under `src/<domain>/` following the module convention
2. Extend `TenantableBase` in your model
3. Create a `TenantableRepository` subclass in `repositories.py`
4. Add a lazy-loaded property to `IUnitOfWork` and `UnitOfWork`
5. Register the router in `src/main.py`
6. Import the model in `alembic/env.py`
7. Generate a migration: `uv run alembic revision --autogenerate -m "create_<domain>_model"`

## Database

### Schema

| Table | Description |
|---|---|
| `tenant` | Organizations/companies |
| `tenant_invitation` | Invitation tokens with expiration |
| `auth_user` | Application users (belongs to tenant) |
| `auth_refresh_token` | Active refresh token sessions |
| `security_role` | RBAC roles |
| `security_permission` | Named permissions |
| `security_role_permission` | Role-permission junction table |

### Conventions

- **Primary keys**: `BigInteger` with `Identity()` (auto-increment)
- **Timestamps**: `created_at` (server default `now()`), `updated_at`, `deleted_at`
- **Soft delete**: Records are never physically deleted; `deleted_at` is set instead
- **Naming**: Indexes `{column}_idx`, unique constraints `{table}_{column}_key`, FKs `{table}_{col}_{ref_table}_fkey`

### Migrations

```bash
uv run alembic upgrade head                                    # Apply migrations
uv run alembic revision --autogenerate -m "description"        # Generate migration
uv run alembic downgrade -1                                    # Rollback one
```

### Seeding

```bash
uv run python -m seeds.seeder                                  # Seed from JSON files
uv run python -m seeds.seeder --number-of-records 50           # Generate fake data
uv run python -m seeds.seeder --exclude-list auth_user         # Skip specific tables
```

Seed data files go in `seeds/` as JSON with format:

```json
{
  "table_name": "security_role",
  "rows": [
    {"id": 1, "name": "user", "detailed_name": "User", "description": "Default role"}
  ]
}
```

## Testing

```bash
make test                                      # Run all tests
uv run pytest -m "not integration"             # Unit tests only (no DB needed)
uv run pytest -m integration                   # Integration tests only (requires DB)
uv run pytest tests/unit/auth/ -v              # Specific module
uv run pytest tests/unit/auth/test_auth_service.py::test_name  # Specific test
```

### Test Structure

```
tests/
├── conftest.py                    # Infrastructure fixtures (engine, sessions, TestUnitOfWork)
├── unit/                          # Fast, no DB — pure logic
│   ├── auth/                      # Auth unit tests (service, routes, schemas, JWT, dependencies)
│   └── test_service_uow_*.py     # Cross-cutting UoW tests
└── integration/                   # Real DB, full HTTP stack, per-test rollback
    └── auth/                      # Auth integration tests
```

### Integration Tests

Integration tests use a real PostgreSQL database with automatic per-test rollback:

1. An outer transaction wraps each test
2. `TestUnitOfWork` flushes instead of committing
3. All data is rolled back after each test — no cleanup needed

To write new integration tests:

```python
# tests/integration/<domain>/conftest.py
@pytest_asyncio.fixture
async def seed_data(_test_session):
    role = SecurityRole(name="test_role", detailed_name="Test")
    _test_session.add(role)
    await _test_session.flush()
    # ... seed tenant, user
    return {"tenant_id": tenant.id, "user_id": user.id}

@pytest.fixture
def tenant_id(seed_data):
    return seed_data["tenant_id"]

@pytest.fixture
def user_id(seed_data):
    return seed_data["user_id"]
```

## Environment Variables

| Variable | Description | Default |
|---|---|---|
| `DATABASE_USER` | PostgreSQL username | — |
| `DATABASE_PASSWORD` | PostgreSQL password | — |
| `DATABASE_HOST` | Database host | `localhost` |
| `DATABASE_PORT` | Database port | `5432` |
| `DATABASE_NAME` | Database name | `template_db` |
| `DATABASE_URL` | Full async connection string | — |
| `TITLE` | App title | `Template backend` |
| `VERSION` | App version | `1.0.0` |
| `API_PORT` | HTTP port | `8000` |
| `API_ENV` | `DEV`, `TEST`, or `PROD` | `DEV` |
| `JWT_ALG` | JWT algorithm | `HS256` |
| `JWT_SECRET` | JWT signing secret | — |
| `JWT_EXP` | Access token expiry (seconds) | `3600` |
| `REFRESH_TOKEN_KEY` | Cookie name for refresh token | `refreshToken` |
| `REFRESH_TOKEN_EXP` | Refresh token expiry (seconds) | `1814400` |
| `SECURE_COOKIES` | Use Secure flag on cookies | `true` |
| `MAX_ACTIVE_SESSIONS_PER_USER` | Max concurrent sessions | `5` |
| `CORS_ORIGINS` | Allowed origins (JSON array) | `["http://localhost:8000"]` |
| `CORS_HEADERS` | Allowed headers (JSON array) | `["*"]` |
| `RESEND_API_KEY` | Resend email API key | — |
| `RESEND_SENDER_EMAIL` | Sender email address | — |

## Code Quality

```bash
make lint          # Run ruff linter
make lint-fix      # Auto-fix issues
make format        # Format with ruff
make format-check  # Check formatting only
```

Pre-commit hooks run automatically: trailing whitespace, ruff (lint + format + imports), mypy, and bandit.

## Deployment

### Production Docker Build

```bash
make build         # Build production image
```

The production image uses Gunicorn with UvicornWorker. OpenAPI docs are disabled in `PROD` mode. The container runs as a non-root user (`nonroot:1000`).

## Makefile Reference

| Command | Description |
|---|---|
| `make up` | Start development environment |
| `make down` | Stop all services |
| `make restart` | Restart app service |
| `make build` | Build production image |
| `make migrate` | Run Alembic migrations |
| `make seed` | Seed database |
| `make test` | Run test suite |
| `make lint` | Run linter |
| `make format` | Format code |
| `make logs` | Tail all logs |
| `make shell` | Shell into app container |
| `make backup` | Backup database |
| `make restore` | Restore database |
| `make clean` | Remove stopped containers |
| `make clean-all` | Remove all containers, images, volumes |

## License

MIT
