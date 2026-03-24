# Service Architecture

## Module Layout

The application follows a **module-per-domain** structure. Each domain is a package under `src/` containing:

```
src/<domain>/
├── __init__.py
├── constants.py      # Error codes, string constants
├── dependencies.py   # FastAPI dependency callables
├── exceptions.py     # Domain-specific HTTP exceptions
├── models.py         # SQLAlchemy ORM models
├── repositories.py   # Data access layer (extends BaseRepository)
├── router.py         # FastAPI APIRouter with endpoints
├── schemas.py        # Pydantic models (input/output/filters)
└── service.py        # Business logic (pure functions, no HTTP/ORM coupling)
```

**Infrastructure domains:** `auth`, `tenant`, `security`.

**Budget & expense domains (tenantable):** `account`, `category`, `transaction`, `recurrent`, `budget_allocation`.

## Request Lifecycle

```
HTTP Request
  → Middleware (CORS, SecurityHeaders, ResponseTime, RequestId)
  → Router (FastAPI APIRouter)
  → Dependencies (JWT parsing → user validation → UnitOfWork injection)
  → Route handler
  → Service function (business logic)
  → Repository (SQL via SQLAlchemy)
  → UnitOfWork (commit / rollback)
  → Response
```

## Repository Pattern

**`BaseRepository[T]`** (`src/repository.py`) provides generic CRUD:

- `create(**kwargs)` — instantiate, flush, refresh
- `get_by_id(id)` — raises `NotFound` if missing or soft-deleted
- `update_by_id(id, **kwargs)`
- `delete_by_id(id)` — soft delete
- `hard_delete_by_id(id)` — physical delete
- `bulk_create(values)` / `bulk_update(values)`
- `find_one(filters)` / `find_all(filters, pagination, sort)` / `search(filters, ...)` (OR logic)
- `count(filters)` / `exists(filters)`

Internals handle automatic soft-delete filtering (`WHERE deleted_at IS NULL`), JOIN construction from FK metadata, and cross-table sorting via `table__field` notation.

**`TenantableRepository[T]`** (`src/tenant/repositories.py`) extends `BaseRepository`:

- Requires `tenant_id` on construction
- Injects `WHERE tenant_id = ?` into every query
- Auto-injects `tenant_id` on `create()`
- Rejects cross-tenant records in `bulk_update()`

## Unit of Work

**`UnitOfWork`** (`src/unit_of_work.py`) manages database transactions and repository access.

```python
# Non-tenant usage (auth, registration)
async with UnitOfWork() as uow:
    user = await uow.auth_users.create(...)

# Tenant-scoped usage
async with UnitOfWork(tenant_id=42) as uow:
    invitation = await uow.tenant_invitations.create(...)  # tenant_id auto-injected
```

**General repositories** (always available): `auth_users`, `auth_refresh_tokens`, `security_roles`, `security_permissions`, `security_role_permissions`, `tenants`, `global_tenant_invitations`.

**Tenant-scoped repositories** (lazy-loaded, require `tenant_id`): `tenant_invitations`, `accounts`, `categories`, `category_groups`, `transactions`, `recurrent_transactions`, `budgets`.

Auto-commits on clean exit, rolls back on exception.

## Dependency Injection

| Dependency | Type | Usage |
|---|---|---|
| `UnitOfWorkDependency` | `IUnitOfWork` | Public endpoints (no tenant context). Defined in `src/unit_of_work.py`, re-exported from `src/dependencies.py` |
| `TenantableUnitOfWorkDependency` | `IUnitOfWork` | Tenant-scoped endpoints (reads `tenant_id` from JWT via `verified_user`) |
| `TenantableTenantDependency` | `int` | Returns just the `tenant_id` |
| `PaginationDependency` | `PaginationParams` | Standard pagination from query params |

`get_tenantable_unit_of_work` raises HTTP 403 if the user has no `tenant_id`.

## Authentication

JWT + Refresh Token flow:

1. **Login** (`POST /auth/tokens`): Validates credentials, creates a refresh token in DB, sets an HttpOnly cookie, returns `{ access_token, refresh_token }`.
2. **Refresh** (`PUT /auth/tokens`): Validates cookie-based refresh token, rotates to a new token, expires the old one.
3. **Logout** (`DELETE /auth/tokens`): Expires the refresh token, deletes the cookie.

Access tokens are HS256-signed JWTs with configurable expiry. Refresh tokens are random 64-char strings stored in DB, expiring after 21 days. A maximum of 5 active sessions per user is enforced (oldest evicted).

Password hashing uses bcrypt. A strong password policy requires min 8 chars with lower, upper, digit, and special characters.

Password reset uses short-lived JWTs (1 hour) sent via Resend email API with Jinja2 templates.

## Authorization (RBAC)

`RBACAuthorizer(permission_name)` (`src/security/dependencies.py`) is a callable class used as a FastAPI dependency:

1. Resolves the current user's role
2. Looks up `SecurityRolePermission` for `(role_id, permission_name)`
3. Raises HTTP 403 if the permission is not found

Usage: `Depends(RBACAuthorizer("can_manage_resources"))`.

Seeded roles: `user` (default) and `tenant_owner`.

## Multi-Tenancy

Isolation is enforced at every layer:

- **Model**: `TenantableBase` adds `tenant_id` FK to all tenant-scoped tables.
- **Repository**: `TenantableRepository` injects `WHERE tenant_id = ?` into all queries and auto-sets it on `create()`.
- **Dependency Injection**: `get_tenantable_unit_of_work` reads `tenant_id` from the authenticated user's JWT — never from request headers or body.
- **Cross-tenant safety**: `bulk_update()` rejects records with mismatched `tenant_id`. `get_by_id()` adds an explicit `tenant_id` condition.

## Filtering System

A Django-inspired `FilterSet` system for query parameter-based filtering:

1. Define a `FilterSet` with `FilterField` class variables specifying allowed fields and operators.
2. Create a dependency using `get_filters_with_filter_set(MyFilterSet)`.
3. Pass filters to repository `find_all()` (AND logic) or `search()` (OR logic).

```python
class ItemFilterSet(BaseFilterSet):
    name: ClassVar[FilterField] = FilterField(
        field_name="name",
        allowed_operators=["[eq]", "[ne]", "[ilike]", "[like]"],
    )
```

HTTP usage: `GET /items/?name[ilike]=ABC%&page=1&page_size=20`

Available operators: `[eq]`, `[ne]`, `[gt]`, `[lt]`, `[ge]`, `[le]`, `[like]`, `[ilike]`, `[not_ilike]`, `[in]`, `[not_in]`, `[any]`, `[not_any]`, `[is_null]`, `[is_not_null]`.

Cross-table filtering uses `relation_table_name` in `FilterField` and `__` separator in query params (e.g., `tenant__name[eq]=Acme`).

## Pagination

`PaginationParams` (injected via `Query()`):

- `page` — 1-based (use `-1` to get all records)
- `page_size` — 1 to 100, default 20
- `sort_by` — optional field name
- `sort_order` — `asc` or `desc`, default `desc`

`PaginationResponse[T]` includes: `items`, `total`, `page`, `page_size`, `total_pages`, `has_next`, `has_prev`.

## Middlewares

| Middleware | Purpose |
|---|---|
| `CORSMiddleware` | Configured from `CORS_ORIGINS` and `CORS_HEADERS` env vars |
| `SecurityHeadersMiddleware` | X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy, Permissions-Policy, CSP (prod), HSTS (HTTPS) |
| `ResponseTimeMiddleware` | Adds `X-Response-Time` header |
| `RawContextMiddleware` | Attaches `RequestIdPlugin` and `CorrelationIdPlugin` via starlette-context |

## API Routers

| Router | Prefix | Auth | CRUD |
|---|---|---|---|
| `auth_router` | `/auth` | Mixed (public login/register, protected `/me`) | Custom |
| `tenant_router` | `/tenants` | Protected (tenantable) | Custom |
| `account_router` | `/accounts` | Protected (tenantable) | Full CRUD |
| `category_group_router` | `/category-groups` | Protected (tenantable) | Full CRUD |
| `category_router` | `/categories` | Protected (tenantable) | Full CRUD |
| `transaction_router` | `/transactions` | Protected (tenantable) | Full CRUD |
| `recurrent_router` | `/recurrent-transactions` | Protected (tenantable) | Full CRUD |
| `budget_router` | `/budgets` | Protected (tenantable) | Full CRUD + copy |

All CRUD routers provide: `GET /` (list with pagination + filters), `POST /` (create, 201), `GET /{id}`, `PUT /{id}` (update), `DELETE /{id}` (soft-delete, 204).

In `PROD` mode, OpenAPI docs are disabled.
