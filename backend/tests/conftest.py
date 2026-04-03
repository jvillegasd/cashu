import subprocess
import sys
from pathlib import Path
from typing import Optional

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
from src.auth.jwt_utils import parse_jwt_user_data
from src.auth.schemas import JWTData
from src.dependencies import get_tenantable_unit_of_work, get_unit_of_work
from src.main import app
from src.models import Base
from src.settings import settings
from src.unit_of_work import UnitOfWork

BACKEND_DIR = Path(__file__).resolve().parent.parent


def _alembic_upgrade_head() -> None:
    """Ensure DB schema is up to date via Alembic migrations."""
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(BACKEND_DIR),
        check=True,
        capture_output=True,
    )


class TestUnitOfWork(UnitOfWork):
    """UnitOfWork subclass that reuses an injected session for integration tests.

    commit() flushes instead of committing so the outer test transaction
    remains open and is rolled back after the test.
    close() clears the session reference without closing the session so the
    fixture that owns the session can clean it up.
    """

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: Optional[int] = None,
        user_id: Optional[int] = None,
    ):
        super().__init__(tenant_id=tenant_id, user_id=user_id)
        self._injected_session = session

    async def begin(self):
        if self._session is not None:
            raise RuntimeError("Session already active. Call close() first.")
        self._session = self._injected_session
        self._init_general_repositories()

    async def commit(self):
        if self._session is None:
            raise RuntimeError("No active session to commit.")
        await self._session.flush()

    async def close(self):
        self._session = None


@pytest_asyncio.fixture(scope="session", autouse=False)
async def sa_engine():
    # Ensure schema is up to date via Alembic (non-destructive, idempotent).
    _alembic_upgrade_head()

    engine = create_async_engine(
        str(settings.DATABASE_URL),
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=300,
    )

    # Truncate all data so integration tests start with a clean slate.
    # Schema stays intact; only rows are removed.
    table_names = [t.name for t in reversed(Base.metadata.sorted_tables)]
    if table_names:
        async with engine.begin() as conn:
            await conn.execute(
                text(
                    f"TRUNCATE TABLE {', '.join(table_names)} RESTART IDENTITY CASCADE"
                )
            )

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(sa_engine):
    """Create a database session for testing."""
    async_session = async_sessionmaker(
        sa_engine, expire_on_commit=False, autoflush=False, autocommit=False
    )

    async with async_session() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def _test_connection(sa_engine):
    """Open a fresh, non-pooled connection and start an outer transaction.

    Uses NullPool so each test gets a brand-new connection that is not shared
    with the session-scoped sa_engine pool. This avoids asyncpg connection-reuse
    errors when pytest-asyncio creates a new event loop per test function.

    Depends on sa_engine to ensure tables exist before the connection is opened.
    All data created within the test is erased on rollback at teardown.
    """
    _engine = create_async_engine(str(settings.DATABASE_URL), poolclass=NullPool)
    try:
        async with _engine.connect() as conn:
            await conn.begin()
            yield conn
            await conn.rollback()
    finally:
        await _engine.dispose()


@pytest_asyncio.fixture
async def _test_session(_test_connection):
    """AsyncSession bound to _test_connection.

    join_transaction_mode="create_savepoint" ensures SQLAlchemy does not try
    to begin a nested real transaction and instead uses a savepoint, keeping
    the outer rollback-able transaction intact.
    """
    session = AsyncSession(
        bind=_test_connection,
        expire_on_commit=False,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    )
    async with session:
        yield session


@pytest_asyncio.fixture
async def integration_client(_test_session, tenant_id, user_id):
    """httpx AsyncClient wired to the real FastAPI app with dependency overrides.

    Requires tenant_id and user_id fixtures to be provided by the test module's
    conftest (typically via a seed-data fixture).
    """

    async def _override_uow():
        uow = TestUnitOfWork(session=_test_session)
        try:
            await uow.begin()
            yield uow
            await uow.commit()
        except Exception:
            raise
        finally:
            await uow.close()

    async def _override_tenantable_uow():
        uow = TestUnitOfWork(
            session=_test_session, tenant_id=tenant_id, user_id=user_id
        )
        try:
            await uow.begin()
            yield uow
            await uow.commit()
        except Exception:
            raise
        finally:
            await uow.close()

    async def _override_jwt():
        return JWTData(sub=user_id)

    app.dependency_overrides[get_unit_of_work] = _override_uow
    app.dependency_overrides[get_tenantable_unit_of_work] = _override_tenantable_uow
    app.dependency_overrides[parse_jwt_user_data] = _override_jwt

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_unit_of_work, None)
        app.dependency_overrides.pop(get_tenantable_unit_of_work, None)
        app.dependency_overrides.pop(parse_jwt_user_data, None)
