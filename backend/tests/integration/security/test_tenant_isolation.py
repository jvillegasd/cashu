"""Cross-tenant isolation tests.

Verifies that the TenantableRepository implicit tenant filter prevents users in
one tenant from reading or modifying data belonging to another tenant.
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
from src.dependencies import get_tenantable_unit_of_work, get_unit_of_work
from src.main import app
from src.security.models import (
    SecurityPermission,
    SecurityRole,
    SecurityRolePermission,
)
from src.tenant.models import Tenant

from tests.conftest import TestUnitOfWork as _TestUnitOfWork
from tests.integration.security.conftest import ALL_BUSINESS_PERMISSIONS


@pytest_asyncio.fixture
async def two_tenant_data(_test_session):
    """Seed two tenants, each with a tenant_owner user and a single account."""
    owner_role = SecurityRole(name="tenant_owner", detailed_name="Tenant Owner")
    _test_session.add(owner_role)
    await _test_session.flush()

    # Seed every business permission and grant them all to the owner role
    permissions: dict[str, SecurityPermission] = {}
    for name in ALL_BUSINESS_PERMISSIONS:
        perm = SecurityPermission(name=name, description=f"Test {name}")
        _test_session.add(perm)
        permissions[name] = perm
    await _test_session.flush()

    for name in ALL_BUSINESS_PERMISSIONS:
        _test_session.add(
            SecurityRolePermission(
                role_id=owner_role.id, permission_id=permissions[name].id
            )
        )
    await _test_session.flush()

    tenant_a = Tenant(name="Tenant A")
    tenant_b = Tenant(name="Tenant B")
    _test_session.add_all([tenant_a, tenant_b])
    await _test_session.flush()

    user_a = AuthUser(
        fullname="Alice",
        email="alice@tenanta.example.com",
        password=hash_password("TestPass123!"),
        role_id=owner_role.id,
        tenant_id=tenant_a.id,
    )
    user_b = AuthUser(
        fullname="Bob",
        email="bob@tenantb.example.com",
        password=hash_password("TestPass123!"),
        role_id=owner_role.id,
        tenant_id=tenant_b.id,
    )
    _test_session.add_all([user_a, user_b])
    await _test_session.flush()

    for u in [user_a, user_b]:
        _test_session.add(UserSetting(user_id=u.id))
        _test_session.add(BudgetBook(user_id=u.id))
    await _test_session.flush()

    account_a = Account(
        name="A Checking",
        type="cash",
        balance=1000,
        currency="USD",
        status="active",
        tenant_id=tenant_a.id,
    )
    account_b = Account(
        name="B Checking",
        type="cash",
        balance=2000,
        currency="USD",
        status="active",
        tenant_id=tenant_b.id,
    )
    _test_session.add_all([account_a, account_b])
    await _test_session.flush()

    return {
        "tenant_a_id": tenant_a.id,
        "tenant_b_id": tenant_b.id,
        "user_a_id": user_a.id,
        "user_b_id": user_b.id,
        "account_a_id": account_a.id,
        "account_b_id": account_b.id,
    }


def _build_client_for(_test_session, tenant_id: int, user_id: int) -> AsyncClient:
    async def _override_uow():
        uow = _TestUnitOfWork(session=_test_session)
        try:
            await uow.begin()
            yield uow
            await uow.commit()
        finally:
            await uow.close()

    async def _override_tenantable_uow():
        uow = _TestUnitOfWork(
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


@pytest.mark.asyncio
async def test_user_cannot_read_other_tenant_account(_test_session, two_tenant_data):
    client = _build_client_for(
        _test_session,
        two_tenant_data["tenant_a_id"],
        two_tenant_data["user_a_id"],
    )
    try:
        async with client:
            response = await client.get(f"/accounts/{two_tenant_data['account_b_id']}")
        assert response.status_code == 404
    finally:
        app.dependency_overrides.pop(get_unit_of_work, None)
        app.dependency_overrides.pop(get_tenantable_unit_of_work, None)
        app.dependency_overrides.pop(parse_jwt_user_data, None)


@pytest.mark.asyncio
async def test_user_account_list_only_returns_own_tenant(
    _test_session, two_tenant_data
):
    client = _build_client_for(
        _test_session,
        two_tenant_data["tenant_a_id"],
        two_tenant_data["user_a_id"],
    )
    try:
        async with client:
            response = await client.get("/accounts")
        assert response.status_code == 200
        items = response.json()["items"]
        names = [item["name"] for item in items]
        assert "A Checking" in names
        assert "B Checking" not in names
    finally:
        app.dependency_overrides.pop(get_unit_of_work, None)
        app.dependency_overrides.pop(get_tenantable_unit_of_work, None)
        app.dependency_overrides.pop(parse_jwt_user_data, None)
