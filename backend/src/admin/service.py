from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from src.admin.constants import PROTECTED_ROLE_NAMES
from src.admin.exceptions import (
    AdminEmailTaken,
    AdminPermissionNameTaken,
    AdminPermissionNotFound,
    AdminRoleNotFound,
    AdminTenantNotFound,
    AdminUserNotFound,
    CannotDeleteOwnAccount,
    CannotDeleteProtectedRole,
    PermissionAlreadyAssigned,
    PermissionInUse,
)
from src.admin.schemas import (
    AdminMetricsOut,
    AdminPermissionCreateIn,
    AdminPermissionUpdateIn,
    AdminRoleCreateIn,
    AdminRoleUpdateIn,
    AdminUserCreateIn,
    AdminUserOut,
    AdminUserUpdateIn,
    RecentActivityOut,
    RoleWithPermissionsOut,
    UserGrowthPointOut,
)
from src.audit.schemas import AuditLogOut
from src.auth.security import hash_password
from src.exceptions import NotFound
from src.interfaces import IUnitOfWork
from src.pagination import PaginationParams, PaginationResponse
from src.schemas import QueryFilter
from src.security.models import SecurityRole
from src.security.schemas import PermissionOut

# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


async def get_admin_metrics(uow: IUnitOfWork) -> AdminMetricsOut:
    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    snapshot = await uow.admin_analytics.get_metrics_snapshot(
        active_since=thirty_days_ago
    )

    return AdminMetricsOut(
        total_users=snapshot.total_users,
        active_users=snapshot.active_users,
        total_tenants=snapshot.total_tenants,
        total_transactions=snapshot.total_transactions,
        total_accounts=snapshot.total_accounts,
        total_budget_allocations=snapshot.total_budget_allocations,
    )


async def get_user_growth(uow: IUnitOfWork, days: int = 30) -> list[UserGrowthPointOut]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = await uow.admin_analytics.get_user_growth(created_since=cutoff)

    return [UserGrowthPointOut(date=row.date, count=row.count) for row in rows]


async def get_recent_activity(
    uow: IUnitOfWork, limit: int = 20
) -> list[RecentActivityOut]:
    rows = await uow.admin_analytics.get_recent_activity(limit=limit)

    return [
        RecentActivityOut(
            id=row.id,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            user_name=row.fullname or "System",
            tenant_name=row.tenant_name,
            details=row.details,
            performed_at=row.performed_at,
        )
        for row in rows
    ]


async def list_audit_events(
    uow: IUnitOfWork,
    *,
    pagination: PaginationParams,
    action: str | None = None,
    resource_type: str | None = None,
    user_id: int | None = None,
) -> PaginationResponse[AuditLogOut]:
    result = await uow.audit_logs.list_with_actor(
        action=action,
        resource_type=resource_type,
        user_id=user_id,
        pagination=pagination,
    )
    items = [
        AuditLogOut(
            id=row.id,
            user_id=row.user_id,
            user_email=row.user_email,
            user_fullname=row.user_fullname,
            tenant_id=row.tenant_id,
            tenant_name=row.tenant_name,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            ip_address=row.ip_address,
            details=row.details,
            performed_at=row.performed_at,
        )
        for row in result.items
    ]
    return PaginationResponse.from_pagination_result(result, items)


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

    return PaginationResponse[AdminUserOut](
        items=items,
        total=result.total,
        page=result.page,
        page_size=result.page_size,
    )


async def get_user(uow: IUnitOfWork, user_id: int) -> AdminUserOut:
    try:
        user = await uow.auth_users.get_by_id(user_id)
    except NotFound:
        raise AdminUserNotFound()
    return await _build_admin_user_out(user, uow)


async def create_user(uow: IUnitOfWork, data: AdminUserCreateIn) -> AdminUserOut:
    if await uow.auth_users.email_exists(data.email):
        raise AdminEmailTaken()

    try:
        await uow.security_roles.get_by_id(data.role_id)
    except NotFound:
        raise AdminRoleNotFound()

    try:
        await uow.tenants.get_by_id(data.tenant_id)
    except NotFound:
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
    try:
        user = await uow.auth_users.get_by_id(user_id)
    except NotFound:
        raise AdminUserNotFound()

    if data.email and data.email != user.email:
        if await uow.auth_users.email_exists(data.email):
            raise AdminEmailTaken()

    if data.role_id is not None:
        try:
            await uow.security_roles.get_by_id(data.role_id)
        except NotFound:
            raise AdminRoleNotFound()

    update_fields = data.model_dump(exclude_none=True)
    if update_fields:
        await uow.auth_users.update_by_id(user_id, **update_fields)

    updated = await uow.auth_users.get_by_id(user_id)
    return await _build_admin_user_out(updated, uow)


async def delete_user(uow: IUnitOfWork, user_id: int, current_user_id: int) -> None:
    if user_id == current_user_id:
        raise CannotDeleteOwnAccount()

    try:
        await uow.auth_users.get_by_id(user_id)
    except NotFound:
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
    try:
        await uow.security_roles.get_by_id(role_id)
    except NotFound:
        raise AdminRoleNotFound()

    update_fields = data.model_dump(exclude_none=True)
    if update_fields:
        await uow.security_roles.update_by_id(role_id, **update_fields)

    updated = await uow.security_roles.get_by_id(role_id)
    return await _build_role_with_permissions(updated, uow)


async def delete_role(uow: IUnitOfWork, role_id: int) -> None:
    try:
        role = await uow.security_roles.get_by_id(role_id)
    except NotFound:
        raise AdminRoleNotFound()

    if role.name in PROTECTED_ROLE_NAMES:
        raise CannotDeleteProtectedRole()

    await uow.security_roles.delete_by_id(role_id)


async def list_permissions(uow: IUnitOfWork) -> list[PermissionOut]:
    result = await uow.security_permissions.find_all()
    return [PermissionOut.model_validate(p) for p in result.items]


async def assign_permission(uow: IUnitOfWork, role_id: int, permission_id: int) -> None:
    try:
        await uow.security_roles.get_by_id(role_id)
    except NotFound:
        raise AdminRoleNotFound()

    try:
        await uow.security_permissions.get_by_id(permission_id)
    except NotFound:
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
    try:
        await uow.security_roles.get_by_id(role_id)
    except NotFound:
        raise AdminRoleNotFound()

    existing = await uow.security_role_permissions.get_by_role_and_permission(
        role_id=role_id, permission_id=permission_id
    )
    if not existing:
        raise AdminPermissionNotFound()

    await uow.security_role_permissions.hard_delete_by_id(existing.id)


# ---------------------------------------------------------------------------
# Permission CRUD
# ---------------------------------------------------------------------------


async def create_permission(
    uow: IUnitOfWork, data: AdminPermissionCreateIn
) -> PermissionOut:
    existing = await uow.security_permissions.get_by_name(data.name)
    if existing:
        raise AdminPermissionNameTaken()

    perm = await uow.security_permissions.create(
        name=data.name,
        description=data.description,
    )
    return PermissionOut.model_validate(perm)


async def update_permission(
    uow: IUnitOfWork, permission_id: int, data: AdminPermissionUpdateIn
) -> PermissionOut:
    try:
        await uow.security_permissions.get_by_id(permission_id)
    except NotFound:
        raise AdminPermissionNotFound()

    if data.name is not None:
        existing = await uow.security_permissions.get_by_name(data.name)
        if existing and existing.id != permission_id:
            raise AdminPermissionNameTaken()

    update_fields = data.model_dump(exclude_none=True)
    if update_fields:
        await uow.security_permissions.update_by_id(permission_id, **update_fields)

    updated = await uow.security_permissions.get_by_id(permission_id)
    return PermissionOut.model_validate(updated)


async def delete_permission(uow: IUnitOfWork, permission_id: int) -> None:
    try:
        await uow.security_permissions.get_by_id(permission_id)
    except NotFound:
        raise AdminPermissionNotFound()

    roles_using = await uow.security_role_permissions.get_roles_by_permission(
        permission_id
    )
    if roles_using.items:
        raise PermissionInUse()

    await uow.security_permissions.delete_by_id(permission_id)
