from unittest.mock import patch

import pytest
import pytest_asyncio
from src.auth.models import AuthUser
from src.auth.security import hash_password
from src.security.models import SecurityRole
from src.tenant.models import Tenant


@pytest.fixture(autouse=True)
def _enable_registration():
    """Enable registration feature flag for all auth integration tests."""
    with patch("src.auth.router.auth_settings.FEATURE_FLAG_REGISTRATION", True):
        yield


@pytest_asyncio.fixture
async def auth_test_data(_test_session):
    """Insert the minimum data required for auth integration tests.

    Creates roles, tenant, and user so that the integration_client has a
    valid authenticated context. All data is rolled back after the test.
    """
    # Seed required roles (registration depends on these existing)
    user_role = SecurityRole(name="user", detailed_name="Regular User")
    _test_session.add(user_role)
    await _test_session.flush()

    owner_role = SecurityRole(name="tenant_owner", detailed_name="Tenant Owner")
    _test_session.add(owner_role)
    await _test_session.flush()

    tenant = Tenant(name="Integration Test Corp")
    _test_session.add(tenant)
    await _test_session.flush()

    user = AuthUser(
        fullname="Integration Test User",
        email="integration@test.com",
        password=hash_password("IntegrationPass123!"),
        role_id=owner_role.id,
        tenant_id=tenant.id,
    )
    _test_session.add(user)
    await _test_session.flush()

    return {"tenant_id": tenant.id, "user_id": user.id}


@pytest.fixture
def tenant_id(auth_test_data):
    return auth_test_data["tenant_id"]


@pytest.fixture
def user_id(auth_test_data):
    return auth_test_data["user_id"]
