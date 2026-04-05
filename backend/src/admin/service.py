from datetime import datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from src.admin.constants import PROTECTED_ROLE_NAMES
from src.admin.exceptions import (
    AdminEmailTaken,
    AdminPermissionNotFound,
    AdminRoleNotFound,
    AdminTenantNotFound,
    AdminUserNotFound,
    CannotDeleteOwnAccount,
    CannotDeleteProtectedRole,
    PermissionAlreadyAssigned,
)
from src.admin.schemas import (
    AdminMetricsOut,
    AdminRoleCreateIn,
    AdminRoleUpdateIn,
    AdminUserCreateIn,
    AdminUserOut,
    AdminUserUpdateIn,
    RecentActivityOut,
    RoleWithPermissionsOut,
    UserGrowthPointOut,
)
from src.auth.security import hash_password
from src.interfaces import IUnitOfWork
from src.pagination import PaginationParams, PaginationResponse
from src.schemas import QueryFilter
from src.security.models import SecurityRole
from src.security.schemas import PermissionOut

# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


async def get_admin_metrics(uow: IUnitOfWork) -> AdminMetricsOut:
    session = uow.session

    total_users = (
        await session.scalar(
            text("SELECT COUNT(*) FROM auth_user WHERE deleted_at IS NULL")
        )
        or 0
    )

    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    active_users = (
        await session.scalar(
            text(
                "SELECT COUNT(DISTINCT au.id) FROM auth_user au "
                "WHERE au.deleted_at IS NULL AND au.created_at >= :cutoff"
            ),
            {"cutoff": thirty_days_ago},
        )
        or 0
    )

    total_tenants = (
        await session.scalar(
            text("SELECT COUNT(*) FROM tenant WHERE deleted_at IS NULL")
        )
        or 0
    )

    total_transactions = (
        await session.scalar(
            text("SELECT COUNT(*) FROM transaction WHERE deleted_at IS NULL")
        )
        or 0
    )

    total_accounts = (
        await session.scalar(
            text("SELECT COUNT(*) FROM account WHERE deleted_at IS NULL")
        )
        or 0
    )

    total_budget_allocations = (
        await session.scalar(
            text("SELECT COUNT(*) FROM budget WHERE deleted_at IS NULL")
        )
        or 0
    )

    return AdminMetricsOut(
        total_users=int(total_users),
        active_users=int(active_users),
        total_tenants=int(total_tenants),
        total_transactions=int(total_transactions),
        total_accounts=int(total_accounts),
        total_budget_allocations=int(total_budget_allocations),
    )


async def get_user_growth(uow: IUnitOfWork, days: int = 30) -> list[UserGrowthPointOut]:
    session = uow.session
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    rows = await session.execute(
        text(
            "SELECT DATE(created_at) AS date, COUNT(*) AS count "
            "FROM auth_user "
            "WHERE deleted_at IS NULL AND created_at >= :cutoff "
            "GROUP BY DATE(created_at) "
            "ORDER BY DATE(created_at) ASC"
        ),
        {"cutoff": cutoff},
    )

    return [
        UserGrowthPointOut(date=str(row.date), count=int(row.count)) for row in rows
    ]


async def get_recent_activity(
    uow: IUnitOfWork, limit: int = 20
) -> list[RecentActivityOut]:
    session = uow.session

    rows = await session.execute(
        text(
            "SELECT "
            "  au.id, "
            "  'user_registered' AS type, "
            "  CONCAT('New user registered: ', au.fullname) AS description, "
            "  au.fullname AS user_name, "
            "  COALESCE(t.name, 'No tenant') AS tenant_name, "
            "  au.created_at "
            "FROM auth_user au "
            "LEFT JOIN tenant t ON t.id = au.tenant_id AND t.deleted_at IS NULL "
            "WHERE au.deleted_at IS NULL "
            "ORDER BY au.created_at DESC "
            "LIMIT :limit"
        ),
        {"limit": limit},
    )

    return [
        RecentActivityOut(
            id=row.id,
            type=row.type,
            description=row.description,
            user_name=row.user_name,
            tenant_name=row.tenant_name,
            created_at=row.created_at,
        )
        for row in rows
    ]


# ---------------------------------------------------------------------------
# User Management
# ---------------------------------------------------------------------------


async def _build_admin_user_out(user, uow: IUnitOfWork) -> AdminUserOut:
    """Build AdminUserOut by joining tenant name."""
    tenant_name = ""
    if user.tenant_id:
        tenant = await uow.tenants.get_by_id(user.tenant_id)
        tenant_name = tenant.name if tenant else ""

    return AdminUserOut(
        id=user.id,
        fullname=user.fullname,
        email=user.email,
        role=user.role,
        tenant_id=user.tenant_id or 0,
        tenant_name=tenant_name,
        email_verified_at=user.email_verified_at,
        created_at=user.created_at,
        deleted_at=user.deleted_at,
    )


async def list_users(
    uow: IUnitOfWork,
    pagination: PaginationParams,
    filters: list[QueryFilter],
) -> PaginationResponse[AdminUserOut]:
    result = await uow.auth_users.find_all(
        filters=filters,
        pagination=pagination,
    )

    items = []
    for user in result.items:
        items.append(await _build_admin_user_out(user, uow))

    return PaginationResponse.from_pagination_result(result, items)


async def get_user(uow: IUnitOfWork, user_id: int) -> AdminUserOut:
    user = await uow.auth_users.get_by_id(user_id)
    if not user:
        raise AdminUserNotFound()
    return await _build_admin_user_out(user, uow)


async def create_user(uow: IUnitOfWork, data: AdminUserCreateIn) -> AdminUserOut:
    if await uow.auth_users.email_exists(data.email):
        raise AdminEmailTaken()

    role = await uow.security_roles.get_by_id(data.role_id)
    if not role:
        raise AdminRoleNotFound()

    tenant = await uow.tenants.get_by_id(data.tenant_id)
    if not tenant:
        raise AdminTenantNotFound()

    hashed = hash_password(data.password)
    try:
        user = await uow.auth_users.create(
            fullname=data.fullname,
            email=data.email,
            password=hashed,
            role_id=data.role_id,
            tenant_id=data.tenant_id,
        )
    except IntegrityError:
        raise AdminEmailTaken()

    return await _build_admin_user_out(user, uow)


async def update_user(
    uow: IUnitOfWork, user_id: int, data: AdminUserUpdateIn
) -> AdminUserOut:
    user = await uow.auth_users.get_by_id(user_id)
    if not user:
        raise AdminUserNotFound()

    if data.email and data.email != user.email:
        if await uow.auth_users.email_exists(data.email):
            raise AdminEmailTaken()

    if data.role_id is not None:
        role = await uow.security_roles.get_by_id(data.role_id)
        if not role:
            raise AdminRoleNotFound()

    update_fields = data.model_dump(exclude_none=True)
    if update_fields:
        await uow.auth_users.update_by_id(user_id, **update_fields)

    updated = await uow.auth_users.get_by_id(user_id)
    return await _build_admin_user_out(updated, uow)


async def delete_user(uow: IUnitOfWork, user_id: int, current_user_id: int) -> None:
    if user_id == current_user_id:
        raise CannotDeleteOwnAccount()

    user = await uow.auth_users.get_by_id(user_id)
    if not user:
        raise AdminUserNotFound()

    await uow.auth_users.delete_by_id(user_id)


# ---------------------------------------------------------------------------
# Role Management
# ---------------------------------------------------------------------------


async def _build_role_with_permissions(
    role: SecurityRole, uow: IUnitOfWork
) -> RoleWithPermissionsOut:
    role_perms = await uow.security_role_permissions.get_permissions_by_role(role.id)
    permissions = []
    for rp in role_perms.items:
        perm = await uow.security_permissions.get_by_id(rp.permission_id)
        if perm:
            permissions.append(PermissionOut.model_validate(perm))

    return RoleWithPermissionsOut(
        id=role.id,
        name=role.name,
        detailed_name=role.detailed_name,
        description=role.description,
        permissions=permissions,
    )


async def list_roles(uow: IUnitOfWork) -> list[RoleWithPermissionsOut]:
    result = await uow.security_roles.find_all()
    roles = []
    for role in result.items:
        roles.append(await _build_role_with_permissions(role, uow))
    return roles


async def create_role(
    uow: IUnitOfWork, data: AdminRoleCreateIn
) -> RoleWithPermissionsOut:
    role = await uow.security_roles.create(
        name=data.name,
        detailed_name=data.detailed_name,
        description=data.description,
    )
    return RoleWithPermissionsOut(
        id=role.id,
        name=role.name,
        detailed_name=role.detailed_name,
        description=role.description,
        permissions=[],
    )


async def update_role(
    uow: IUnitOfWork, role_id: int, data: AdminRoleUpdateIn
) -> RoleWithPermissionsOut:
    role = await uow.security_roles.get_by_id(role_id)
    if not role:
        raise AdminRoleNotFound()

    update_fields = data.model_dump(exclude_none=True)
    if update_fields:
        await uow.security_roles.update_by_id(role_id, **update_fields)

    updated = await uow.security_roles.get_by_id(role_id)
    return await _build_role_with_permissions(updated, uow)


async def delete_role(uow: IUnitOfWork, role_id: int) -> None:
    role = await uow.security_roles.get_by_id(role_id)
    if not role:
        raise AdminRoleNotFound()

    if role.name in PROTECTED_ROLE_NAMES:
        raise CannotDeleteProtectedRole()

    await uow.security_roles.delete_by_id(role_id)


async def list_permissions(uow: IUnitOfWork) -> list[PermissionOut]:
    result = await uow.security_permissions.find_all()
    return [PermissionOut.model_validate(p) for p in result.items]


async def assign_permission(uow: IUnitOfWork, role_id: int, permission_id: int) -> None:
    role = await uow.security_roles.get_by_id(role_id)
    if not role:
        raise AdminRoleNotFound()

    permission = await uow.security_permissions.get_by_id(permission_id)
    if not permission:
        raise AdminPermissionNotFound()

    existing = await uow.security_role_permissions.get_by_role_and_permission(
        role_id=role_id, permission_id=permission_id
    )
    if existing:
        raise PermissionAlreadyAssigned()

    await uow.security_role_permissions.create(
        role_id=role_id,
        permission_id=permission_id,
    )


async def revoke_permission(uow: IUnitOfWork, role_id: int, permission_id: int) -> None:
    role = await uow.security_roles.get_by_id(role_id)
    if not role:
        raise AdminRoleNotFound()

    existing = await uow.security_role_permissions.get_by_role_and_permission(
        role_id=role_id, permission_id=permission_id
    )
    if not existing:
        raise AdminPermissionNotFound()

    await uow.security_role_permissions.hard_delete_by_id(existing.id)
