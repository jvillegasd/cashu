"""
Pytest configuration and fixtures for auth tests.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from src.auth.models import AuthRefreshToken, AuthUser
from src.auth.schemas import (
    JWTData,
    RefreshTokenOut,
    UserCreateIn,
    UserLoginIn,
    UserOut,
)
from src.unit_of_work import UnitOfWork


def test_with_context(context_data):
    """Helper function to test functions that use context directly."""
    from starlette_context import request_cycle_context

    def decorator(func):
        def wrapper(*args, **kwargs):
            with request_cycle_context(context_data):
                return func(*args, **kwargs)

        return wrapper

    return decorator


@pytest.fixture
def mock_uow():
    """Mock UnitOfWork for testing."""
    uow = AsyncMock(spec=UnitOfWork)

    # Mock repositories
    uow.auth_users = AsyncMock()
    uow.auth_refresh_tokens = AsyncMock()
    uow.security_roles = AsyncMock()
    uow.security_role_permissions = AsyncMock()
    uow.tenants = AsyncMock()
    uow.user_settings = AsyncMock()
    uow.budget_books = AsyncMock()
    uow.budget_books.get_active_by_user_id.return_value = None
    uow.budget_books.create_default_for_user_id.return_value = MagicMock()

    return uow


@pytest.fixture
def sample_user_data():
    """Sample user data for testing."""
    return {
        "fullname": "John Doe",
        "email": "john.doe@example.com",
        "password": "SecurePass123!",
    }


@pytest.fixture
def sample_user_create_in(sample_user_data):
    """Sample UserCreateIn object."""
    return UserCreateIn(**sample_user_data)


@pytest.fixture
def sample_user_login_in(sample_user_data):
    """Sample UserLoginIn object."""
    return UserLoginIn(
        email=sample_user_data["email"], password=sample_user_data["password"]
    )


@pytest.fixture
def sample_user_out(sample_user_data):
    """Sample UserOut object."""
    return UserOut(
        id=1,
        fullname=sample_user_data["fullname"],
        email=sample_user_data["email"],
        tenant_id=1,
    )


@pytest.fixture
def sample_auth_user(sample_user_data):
    """Sample AuthUser model instance."""
    user = AuthUser(
        id=1,
        fullname=sample_user_data["fullname"],
        email=sample_user_data["email"],
        password=b"hashed_password",
        role_id=1,
        tenant_id=1,
    )
    # Mock the check_password method
    user.check_password = MagicMock(return_value=True)
    return user


@pytest.fixture
def sample_refresh_token():
    """Sample refresh token data."""
    return RefreshTokenOut(
        uuid=uuid4(),
        refresh_token="test_refresh_token_123",
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
        user_id=1,
    )


@pytest.fixture
def sample_auth_refresh_token(sample_refresh_token):
    """Sample AuthRefreshToken model instance."""
    return AuthRefreshToken(
        uuid=sample_refresh_token.uuid,
        refresh_token=sample_refresh_token.refresh_token,
        expires_at=sample_refresh_token.expires_at,
        user_id=sample_refresh_token.user_id,
    )


@pytest.fixture
def mock_jwt_data():
    """Mock JWT data for testing."""
    return JWTData(sub=1)


@pytest.fixture
def mock_background_tasks():
    """Mock background tasks."""
    return AsyncMock()


@pytest.fixture
def mock_response():
    """Mock FastAPI Response object."""
    response = MagicMock()
    response.set_cookie = MagicMock()
    response.delete_cookie = MagicMock()
    return response


@pytest.fixture
def tenant_id():
    """Create a tenant ID for testing."""
    return 1


@pytest.fixture
def test_client():
    """Test client for FastAPI app with mocked dependencies."""
    from datetime import datetime, timedelta
    from unittest.mock import AsyncMock, MagicMock
    from uuid import uuid4

    from src.dependencies import get_unit_of_work
    from src.main import app

    # Create a mock UnitOfWork with proper mock objects
    mock_uow = AsyncMock()

    # Create mock auth_users with proper attributes
    mock_auth_users = AsyncMock()
    mock_user = MagicMock()
    mock_user.id = 1
    mock_user.fullname = "John Doe"
    mock_user.email = "john@example.com"
    mock_user.role = MagicMock()
    mock_user.role.name = "user"
    mock_user.role.detailed_name = "User"
    mock_user.role.description = "Regular user"
    mock_auth_users.get_by_email = AsyncMock(return_value=mock_user)
    mock_auth_users.get_by_id = AsyncMock(return_value=mock_user)
    mock_auth_users.email_exists = AsyncMock(return_value=False)
    mock_auth_users.create = AsyncMock(return_value=mock_user)
    mock_auth_users.update_by_id = AsyncMock(return_value=mock_user)
    mock_uow.auth_users = mock_auth_users

    # Create mock auth_refresh_tokens with proper attributes
    mock_auth_refresh_tokens = AsyncMock()
    mock_refresh_token = MagicMock()
    mock_refresh_token.uuid = uuid4()
    mock_refresh_token.refresh_token = "test_refresh_token_123"
    mock_refresh_token.expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
    mock_refresh_token.user_id = 1
    mock_auth_refresh_tokens.get_by_token = AsyncMock(return_value=mock_refresh_token)
    mock_auth_refresh_tokens.create = AsyncMock(return_value=mock_refresh_token)
    mock_auth_refresh_tokens.expire_by_token = AsyncMock()
    mock_uow.auth_refresh_tokens = mock_auth_refresh_tokens

    # Create mock security_roles with proper attributes
    mock_security_roles = AsyncMock()
    mock_role = MagicMock()
    mock_role.id = 1
    mock_role.name = "user"
    mock_role.detailed_name = "User"
    mock_role.description = "Regular user"
    mock_security_roles.get_by_id = AsyncMock(return_value=mock_role)
    mock_security_roles.get_by_name = AsyncMock(return_value=mock_role)
    mock_uow.security_roles = mock_security_roles

    # Create mock tenants repository
    mock_tenants = AsyncMock()
    mock_tenant = MagicMock()
    mock_tenant.id = 1
    mock_tenant.name = "Test Tenant"
    mock_uow.tenants = mock_tenants

    # Override the dependency
    app.dependency_overrides[get_unit_of_work] = lambda: mock_uow

    # Override get_tenantable_unit_of_work for tenantable endpoints
    from src.dependencies import get_tenantable_unit_of_work

    async def mock_tenantable_uow():
        """Mock generator for tenantable unit of work."""
        yield mock_uow

    app.dependency_overrides[get_tenantable_unit_of_work] = mock_tenantable_uow

    # Override get_tenantable_tenant_id
    from src.dependencies import get_tenantable_tenant_id

    def mock_tenant_id():
        """Mock tenant ID (will be patched in individual tests)."""
        return 1

    app.dependency_overrides[get_tenantable_tenant_id] = mock_tenant_id

    # Also override the JWT dependency for tests that need it
    from src.auth.jwt_utils import parse_jwt_user_data

    app.dependency_overrides[parse_jwt_user_data] = lambda: (
        None
    )  # Will be overridden in individual tests

    # Create patches for dependencies
    patches = [
        patch("src.unit_of_work.UnitOfWork", return_value=mock_uow),
    ]

    # Apply all patches
    for p in patches:
        p.start()

    client = TestClient(app)

    yield client

    # Clean up
    app.dependency_overrides.clear()

    # Stop all patches
    for p in patches:
        p.stop()
