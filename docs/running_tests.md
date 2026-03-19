# Running Tests

## Framework & Tools

- **pytest** with **pytest-asyncio** (`asyncio_mode = "auto"`)
- **pytest-mock** for mock helpers
- **pytest-random-order** — tests run in random order by default
- **async-asgi-testclient** and **FastAPI TestClient** for HTTP testing

## Running Tests

```bash
# Run all tests
make test

# Or directly with uv
uv run pytest

# Verbose output
uv run pytest -v

# Run a specific domain
uv run pytest tests/unit/auth/

# Run a specific file
uv run pytest tests/auth/test_auth_service.py

# Run a specific test
uv run pytest tests/auth/test_auth_service.py::test_function_name
```

## Test Database

For tests that require a real database:

```bash
# Start the database
docker compose up -d db

# Run tests
uv run pytest
```

### Fixtures

- **`sa_engine`** (session-scoped): Creates an async engine, drops and recreates all tables once per test session.
- **`db_session`** (function-scoped): Provides an `AsyncSession` that rolls back at the end of each test — no data pollution between tests.

## Integration Tests

Integration tests exercise the full HTTP → router → service → repository → PostgreSQL path with a real database. All data is automatically rolled back after each test via an outer transaction.

### Requirements

Integration tests require a running PostgreSQL database:

```bash
docker compose up -d db
```

### Running integration tests

```bash
# Run only integration tests
uv run pytest tests/integration/

# Run only integration tests by marker
uv run pytest -m integration

# Exclude integration tests (fast unit-test feedback loop)
uv run pytest -m "not integration"

# Run all tests (unit + integration)
uv run pytest
```

### Integration test fixtures

| Fixture | Scope | Description |
|---|---|---|
| `sa_engine` | session | Creates/drops all tables once per test session |
| `_test_connection` | function | Opens a connection and starts an outer transaction (always rolled back) |
| `_test_session` | function | `AsyncSession` bound to `_test_connection`; flushes are visible within the test but never committed |
| `integration_client` | function | `httpx.AsyncClient` with dependency overrides; requires `tenant_id` and `user_id` fixtures from the test module's conftest |

### Writing new integration tests

1. Create `tests/integration/<domain>/` with an `__init__.py`
2. Add a `conftest.py` that:
   - Provides a seed-data fixture to insert required rows via `_test_session`
   - Exposes `tenant_id` and `user_id` fixtures consumed by `integration_client`
3. Write `async def test_*` functions that accept `integration_client`
4. All inserted data is rolled back automatically — no cleanup needed

```python
# tests/integration/<domain>/conftest.py
@pytest_asyncio.fixture
async def my_test_data(_test_session):
    tenant = Tenant(name="Test Corp")
    _test_session.add(tenant)
    await _test_session.flush()
    # ... insert user, role, etc.
    return {"tenant_id": tenant.id, "user_id": user.id}

@pytest.fixture
def tenant_id(my_test_data):
    return my_test_data["tenant_id"]

@pytest.fixture
def user_id(my_test_data):
    return my_test_data["user_id"]
```

## Test Structure

```
tests/
├── conftest.py                    # Infrastructure fixtures only:
│                                  #   sa_engine, db_session, TestUnitOfWork,
│                                  #   _test_connection, _test_session, integration_client
│
├── unit/                          # Fast, no DB — pure logic
│   ├── __init__.py
│   ├── conftest.py                # Shared mock helpers (if any)
│   ├── auth/
│   │   ├── conftest.py            # mock_uow, test_client, sample data
│   │   ├── test_auth_dependencies.py
│   │   ├── test_auth_jwt.py
│   │   ├── test_auth_routes.py
│   │   ├── test_auth_schemas.py
│   │   └── test_auth_service.py
│   └── test_service_uow_*.py      # Cross-cutting UoW tests
│
└── integration/                   # Real DB, full HTTP stack, per-test rollback
    ├── __init__.py
    ├── conftest.py                # pytestmark = pytest.mark.integration
    └── auth/
        ├── __init__.py
        ├── conftest.py            # auth_test_data → tenant_id, user_id
        └── test_auth.py           # Auth endpoint tests
```

Each domain follows the same pattern: `conftest.py` with domain fixtures, then test files per layer (routes, service, repository, schemas).

## Testing Patterns

### Unit Tests (Service Layer)

Use `AsyncMock(spec=UnitOfWork)` with mocked repositories. No database needed.

```python
mock_uow = AsyncMock(spec=UnitOfWork)
mock_uow.auth_users = AsyncMock()
mock_uow.auth_users.email_exists.return_value = False
mock_uow.auth_users.create.return_value = mock_user

result = await create_user(user_data, tenant_id, mock_uow)

mock_uow.auth_users.create.assert_called_once()
```

### Route Tests

Use `FastAPI.dependency_overrides` to replace real dependencies with mocks:

```python
app.dependency_overrides[get_unit_of_work] = lambda: mock_uow
app.dependency_overrides[get_tenantable_unit_of_work] = tenantable_uow_override
app.dependency_overrides[get_tenantable_tenant_id] = lambda: 1
app.dependency_overrides[parse_jwt_user_data] = lambda: None

client = TestClient(app)
response = client.get("/auth/me")
```

### Repository Tests

Instantiate repositories with a mocked `AsyncSession`:

```python
mock_session = AsyncMock()
repo = TenantInvitationRepository(session=mock_session, tenant_id=1)
```

### Integration Tests

Test service functions with a fully mocked `UnitOfWork` to verify correct repository calls and return value transformations.

## Conventions

- Every domain should have tests for its service, routes, and schemas.
- Unit tests mock external dependencies — services mock the UoW, routes mock dependencies.
- Test names should clearly describe the scenario being tested.
- Tests must be independent and not rely on execution order (enforced by `pytest-random-order`).
