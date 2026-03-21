# Design: Integration Test Infrastructure

## Architecture Overview

Integration tests reuse the existing FastAPI app and SQLAlchemy models but replace the database session management layer so that all data is rolled back after each test. This is achieved through SQLAlchemy 2.0's `join_transaction_block` feature.

## Fixture Hierarchy

```
sa_engine (session-scoped)
│   Creates/drops all tables once per test session.
│
├── _test_connection (function-scoped)
│   Opens a connection, starts an OUTER transaction (never committed).
│   Rolled back at test end → all data vanishes.
│
├── _test_session (function-scoped)
│   AsyncSession bound to _test_connection with join_transaction_block=True.
│   Can flush but cannot truly commit — outer txn controls that.
│
└── integration_client (function-scoped)
    httpx.AsyncClient with dependency overrides.
    Uses TestUnitOfWork bound to _test_session.
    Accepts tenant_id and user_id parameters set by each test's own fixtures.
```

No global seed data fixture is provided. Each test (or test-specific fixture) is responsible for inserting the data it needs via `_test_session`. This keeps tests explicit about their preconditions and avoids hidden coupling.

## TestUnitOfWork Subclass

A subclass of `UnitOfWork` (`src/unit_of_work.py`) that accepts an injected session:

- `__init__(session, tenant_id=None)` — stores the pre-existing session
- `begin()` — uses the injected session instead of `AsyncSessionLocal()`; initializes repositories
- `commit()` — calls `flush()` instead of `commit()` (outer transaction controls the real commit)
- `close()` — sets `_session = None` but does NOT close the session (the fixture owns it)

This preserves the full repository initialization flow while keeping data within the rollback-able transaction.

## Dependency Override Strategy

The `integration_client` fixture overrides three FastAPI dependencies. Since there is no global seed data, the `integration_client` fixture must receive `tenant_id` and `user_id` from the test's own fixtures:

| Dependency | Override behavior |
|---|---|
| `get_unit_of_work` | Yields `TestUnitOfWork(session=_test_session)` |
| `get_tenantable_unit_of_work` | Yields `TestUnitOfWork(session=_test_session, tenant_id=<from test fixture>)` |
| `parse_jwt_user_data` | Returns `JWTData(sub=<user_id from test fixture>)` directly (no JWT decoding) |

The `valid_user` dependency is NOT overridden — it still does a real DB lookup via the test session, which exercises the auth_users repository.

Each test module's `conftest.py` provides its own seed fixtures that insert the required role, tenant, and user, then yield a dict with IDs that `integration_client` consumes.

## HTTP Client

Uses `httpx.AsyncClient` with `ASGITransport(app=app)` instead of Starlette's sync `TestClient`. This is necessary because:

- Integration tests are async (use `async def test_...`)
- The project uses `asyncio_mode = "auto"`
- `ASGITransport` sends real ASGI requests through the full middleware stack

## Test Data Strategy

No global seed data is provided. Each test or test-module `conftest.py` inserts exactly the data it needs via `_test_session`. This makes test preconditions explicit and avoids hidden dependencies.

A typical test-module fixture pattern:

```python
# tests/integration/<domain>/conftest.py
@pytest_asyncio.fixture
async def domain_test_data(_test_session):
    role = SecurityRole(name="test_role", detailed_name="Test Role")
    _test_session.add(role)
    await _test_session.flush()

    tenant = Tenant(name="Test Corp")
    _test_session.add(tenant)
    await _test_session.flush()

    user = AuthUser(fullname="Test User", email="test@test.com", ...)
    _test_session.add(user)
    await _test_session.flush()

    return {"tenant_id": tenant.id, "user_id": user.id}
```

All data is automatically rolled back after the test via the outer transaction.

## Directory Structure

```
tests/
├── conftest.py                    # Shared fixtures (existing + new integration fixtures)
├── unit/                          # Existing unit tests (unchanged)
├── ...
└── integration/                   # NEW
    ├── __init__.py
    ├── conftest.py                # pytestmark = pytest.mark.integration
    └── auth/                      # Auth integration tests
        ├── __init__.py
        ├── conftest.py
        └── test_auth.py
```

## Transaction Isolation Mechanism

```
Test starts
  → _test_connection opens connection
  → _test_connection begins OUTER transaction (savepoint-aware)
  → _test_session joins the outer transaction (join_transaction_block=True)
  → Test-specific fixture inserts required data (flushed, not committed)
  → integration_client makes HTTP requests
    → TestUnitOfWork.begin() uses the shared session
    → Repositories execute real SQL (INSERT/SELECT/UPDATE)
    → TestUnitOfWork.commit() flushes (does not truly commit)
  → Test assertions run against real query results
Test ends
  → _test_connection rolls back OUTER transaction
  → ALL data created during the test is gone
  → PostgreSQL sequences advance (IDs are not reusable, which is fine)
```
