# Tasks: Integration Test Infrastructure

## Task 1: Add TestUnitOfWork and integration fixtures to `tests/conftest.py`

**Description:** Add the `TestUnitOfWork` subclass and integration-specific fixtures (`_test_connection`, `_test_session`, `integration_client`) to the root conftest. No global seed data — each test provides its own. Keep all existing fixtures unchanged.

**Outcome:** Integration fixtures are available to any test that requests them. Existing unit tests are unaffected.

**Files:** `tests/conftest.py`

## Task 2: Create `tests/integration/` directory structure

**Description:** Create the integration test directory with `__init__.py` and a `conftest.py` that applies the `pytest.mark.integration` marker to all tests in the directory.

**Outcome:** All tests under `tests/integration/` are automatically marked as `integration`.

**Files:** `tests/integration/__init__.py`, `tests/integration/conftest.py`

## Task 3: Write template integration test for auth

**Description:** Create `tests/integration/auth/test_auth.py` with its own `conftest.py` that provides an `auth_test_data` fixture (inserts role, tenant, user). Tests cover:
- Register a tenant with owner user (POST /auth/)
- Get current user (GET /auth/me)
- Healthcheck endpoint (GET /healthcheck)
- Verify data isolation (no leaks between tests)

**Outcome:** A working template that demonstrates the integration test pattern and can be replicated for other domains.

**Files:** `tests/integration/auth/test_auth.py`, `tests/integration/auth/conftest.py`

## Task 4: Add integration marker to `pyproject.toml`

**Description:** Register the `integration` marker in pytest configuration to avoid unknown marker warnings.

**Outcome:** `uv run pytest -m integration` and `uv run pytest -m "not integration"` work without warnings.

**Files:** `pyproject.toml`

## Task 5: Update test documentation

**Description:** Add a section to `docs/running_tests.md` explaining how to run integration tests, how to exclude them, and the database requirement.

**Outcome:** Developers know how to use the new integration test infrastructure.

**Files:** `docs/running_tests.md`

## Task 6: Verify all tests pass

**Description:** Run the full test suite (`uv run pytest`) and linter (`make lint`) to confirm no regressions.

**Outcome:** All existing unit tests + new integration tests pass. No lint errors.
