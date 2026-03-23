"""Seed data fixtures for domain integration tests."""

import pytest
import pytest_asyncio
from src.account.models import Account
from src.auth.models import AuthUser
from src.auth.security import hash_password
from src.category.models import Category, CategoryGroup
from src.security.models import SecurityRole
from src.tenant.models import Tenant


@pytest_asyncio.fixture
async def domain_test_data(_test_session):
    """Seed the minimum data required for domain CRUD integration tests.

    Creates roles, tenant, user, and base domain objects (account, category group,
    category) so that endpoints have valid FK references. All data is rolled back
    after the test.
    """
    # Roles
    user_role = SecurityRole(name="user", detailed_name="Regular User")
    _test_session.add(user_role)
    await _test_session.flush()

    owner_role = SecurityRole(name="tenant_owner", detailed_name="Tenant Owner")
    _test_session.add(owner_role)
    await _test_session.flush()

    # Tenant & user
    tenant = Tenant(name="Domain Test Corp")
    _test_session.add(tenant)
    await _test_session.flush()

    user = AuthUser(
        fullname="Domain Test User",
        email="domain@test.com",
        password=hash_password("TestPass123!"),
        role_id=owner_role.id,
        tenant_id=tenant.id,
    )
    _test_session.add(user)
    await _test_session.flush()

    # Account (needed as FK for transactions)
    account = Account(
        name="Test Checking",
        type="cash",
        balance=10000,
        currency="USD",
        status="active",
        tenant_id=tenant.id,
    )
    _test_session.add(account)
    await _test_session.flush()

    # Category group + category (needed as FK for transactions/budgets)
    group = CategoryGroup(
        name="Housing",
        description="Housing expenses",
        treat_as_income=False,
        hidden=False,
        tenant_id=tenant.id,
    )
    _test_session.add(group)
    await _test_session.flush()

    category = Category(
        name="Rent",
        description="Monthly rent",
        treat_as_income=False,
        hidden=False,
        category_group_id=group.id,
        tenant_id=tenant.id,
    )
    _test_session.add(category)
    await _test_session.flush()

    return {
        "tenant_id": tenant.id,
        "user_id": user.id,
        "account_id": account.id,
        "category_group_id": group.id,
        "category_id": category.id,
    }


@pytest.fixture
def tenant_id(domain_test_data):
    return domain_test_data["tenant_id"]


@pytest.fixture
def user_id(domain_test_data):
    return domain_test_data["user_id"]


@pytest.fixture
def account_id(domain_test_data):
    return domain_test_data["account_id"]


@pytest.fixture
def category_group_id(domain_test_data):
    return domain_test_data["category_group_id"]


@pytest.fixture
def category_id(domain_test_data):
    return domain_test_data["category_id"]
