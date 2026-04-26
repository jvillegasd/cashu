"""Multi-role fixtures for RBAC integration tests.

Seeds three users (admin, tenant_owner, regular user) sharing a tenant, all
business permissions, the admin_panel_access permission, and the role-permission
mappings needed by the RBACAuthorizer dependency.
"""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from src.account.models import Account
from src.auth.jwt_utils import parse_jwt_user_data
from src.auth.models import AuthUser, UserSetting
from src.auth.schemas import JWTData
from src.auth.security import hash_password
from src.budget_allocation.models import BudgetBook
from src.category.models import Category, CategoryGroup
from src.dependencies import get_tenantable_unit_of_work, get_unit_of_work
from src.main import app
from src.security.models import (
    SecurityPermission,
    SecurityRole,
    SecurityRolePermission,
)
from src.tenant.models import Tenant

from tests.conftest import TestUnitOfWork

ALL_BUSINESS_PERMISSIONS = [
    "read_account",
    "create_account",
    "update_account",
    "delete_account",
    "read_category",
    "create_category",
    "update_category",
    "delete_category",
    "read_transaction",
    "create_transaction",
    "update_transaction",
    "delete_transaction",
    "export_transaction",
    "import_transaction",
    "read_budget",
    "create_budget",
    "update_budget",
    "delete_budget",
    "read_recurrent",
    "create_recurrent",
    "update_recurrent",
    "delete_recurrent",
    "read_dashboard",
    "manage_notifications",
]

USER_ROLE_PERMISSIONS = [
    "read_account",
    "read_category",
    "read_transaction",
    "export_transaction",
    "read_budget",
    "read_recurrent",
    "read_dashboard",
    "manage_notifications",
]

ADMIN_ONLY_PERMISSIONS = [
    "admin_panel_access",
    "view_sensitive_data",
    "read_user",
    "create_user",
    "update_user",
    "delete_user",
    "manage_roles",
]


@pytest_asyncio.fixture
async def rbac_test_data(_test_session):
    """Seed roles, permissions, role-permission mappings, tenant, and 3 users."""
    # Roles
    admin_role = SecurityRole(name="admin", detailed_name="Administrator")
    user_role = SecurityRole(name="user", detailed_name="Regular User")
    owner_role = SecurityRole(name="tenant_owner", detailed_name="Tenant Owner")
    _test_session.add_all([admin_role, user_role, owner_role])
    await _test_session.flush()

    # Permissions: every business permission + admin-only permissions
    permissions: dict[str, SecurityPermission] = {}
    for name in [*ALL_BUSINESS_PERMISSIONS, *ADMIN_ONLY_PERMISSIONS]:
        perm = SecurityPermission(name=name, description=f"Test {name}")
        _test_session.add(perm)
        permissions[name] = perm
    await _test_session.flush()

    # Admin role: every business permission + admin-only permissions
    for name in [*ALL_BUSINESS_PERMISSIONS, *ADMIN_ONLY_PERMISSIONS]:
        _test_session.add(
            SecurityRolePermission(
                role_id=admin_role.id, permission_id=permissions[name].id
            )
        )

    # Tenant owner: every business permission, no admin panel access
    for name in ALL_BUSINESS_PERMISSIONS:
        _test_session.add(
            SecurityRolePermission(
                role_id=owner_role.id, permission_id=permissions[name].id
            )
        )

    # Regular user: read-only subset, no admin panel access
    for name in USER_ROLE_PERMISSIONS:
        _test_session.add(
            SecurityRolePermission(
                role_id=user_role.id, permission_id=permissions[name].id
            )
        )
    await _test_session.flush()

    # Tenant
    tenant = Tenant(name="RBAC Test Corp")
    _test_session.add(tenant)
    await _test_session.flush()

    # Three users in the same tenant
    admin_user = AuthUser(
        fullname="Admin User",
        email="admin@rbac.example.com",
        password=hash_password("TestPass123!"),
        role_id=admin_role.id,
        tenant_id=tenant.id,
    )
    owner_user = AuthUser(
        fullname="Owner User",
        email="owner@rbac.example.com",
        password=hash_password("TestPass123!"),
        role_id=owner_role.id,
        tenant_id=tenant.id,
    )
    regular_user = AuthUser(
        fullname="Regular User",
        email="regular@rbac.example.com",
        password=hash_password("TestPass123!"),
        role_id=user_role.id,
        tenant_id=tenant.id,
    )
    _test_session.add_all([admin_user, owner_user, regular_user])
    await _test_session.flush()

    # User settings (primary_currency is required for all endpoints)
    for u in [admin_user, owner_user, regular_user]:
        _test_session.add(UserSetting(user_id=u.id))
        _test_session.add(BudgetBook(user_id=u.id))
    await _test_session.flush()

    # FK seed data so endpoints have valid references for create/update calls
    account = Account(
        name="RBAC Checking",
        type="cash",
        balance=10000,
        currency="USD",
        status="active",
        tenant_id=tenant.id,
    )
    _test_session.add(account)
    await _test_session.flush()

    group = CategoryGroup(
        name="RBAC Group",
        description="Test group",
        treat_as_income=False,
        hidden=False,
        tenant_id=tenant.id,
    )
    _test_session.add(group)
    await _test_session.flush()

    category = Category(
        name="RBAC Category",
        description="Test category",
        treat_as_income=False,
        hidden=False,
        category_group_id=group.id,
        tenant_id=tenant.id,
    )
    _test_session.add(category)
    await _test_session.flush()

    return {
        "tenant_id": tenant.id,
        "admin_user_id": admin_user.id,
        "owner_user_id": owner_user.id,
        "regular_user_id": regular_user.id,
        "account_id": account.id,
        "category_id": category.id,
    }


def _build_client(_test_session, tenant_id: int, user_id: int) -> AsyncClient:
    """Wire FastAPI dependency overrides for the given user/tenant."""

    async def _override_uow():
        uow = TestUnitOfWork(session=_test_session)
        try:
            await uow.begin()
            yield uow
            await uow.commit()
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
        finally:
            await uow.close()

    async def _override_jwt():
        return JWTData(sub=user_id)

    app.dependency_overrides[get_unit_of_work] = _override_uow
    app.dependency_overrides[get_tenantable_unit_of_work] = _override_tenantable_uow
    app.dependency_overrides[parse_jwt_user_data] = _override_jwt

    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest_asyncio.fixture
async def admin_client(_test_session, rbac_test_data):
    client = _build_client(
        _test_session, rbac_test_data["tenant_id"], rbac_test_data["admin_user_id"]
    )
    try:
        async with client:
            yield client
    finally:
        app.dependency_overrides.pop(get_unit_of_work, None)
        app.dependency_overrides.pop(get_tenantable_unit_of_work, None)
        app.dependency_overrides.pop(parse_jwt_user_data, None)


@pytest_asyncio.fixture
async def owner_client(_test_session, rbac_test_data):
    client = _build_client(
        _test_session, rbac_test_data["tenant_id"], rbac_test_data["owner_user_id"]
    )
    try:
        async with client:
            yield client
    finally:
        app.dependency_overrides.pop(get_unit_of_work, None)
        app.dependency_overrides.pop(get_tenantable_unit_of_work, None)
        app.dependency_overrides.pop(parse_jwt_user_data, None)


@pytest_asyncio.fixture
async def regular_user_client(_test_session, rbac_test_data):
    client = _build_client(
        _test_session, rbac_test_data["tenant_id"], rbac_test_data["regular_user_id"]
    )
    try:
        async with client:
            yield client
    finally:
        app.dependency_overrides.pop(get_unit_of_work, None)
        app.dependency_overrides.pop(get_tenantable_unit_of_work, None)
        app.dependency_overrides.pop(parse_jwt_user_data, None)


@pytest.fixture
def account_id(rbac_test_data):
    return rbac_test_data["account_id"]


@pytest.fixture
def category_id(rbac_test_data):
    return rbac_test_data["category_id"]
