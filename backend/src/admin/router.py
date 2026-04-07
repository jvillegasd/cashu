from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from src.admin import service
from src.admin.dependencies import (
    require_admin,
    require_create_user,
    require_delete_user,
    require_manage_roles,
    require_read_user,
    require_update_user,
    require_view_metrics,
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
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.schemas import AuditLogOut
from src.audit.service import log_audit_event
from src.auth.jwt_utils import parse_jwt_user_data
from src.auth.schemas import JWTData
from src.dependencies import PaginationDependency, UnitOfWorkDependency
from src.pagination import PaginationParams, PaginationResponse
from src.security.schemas import PermissionOut

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[require_admin],
)


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


@router.get(
    "/metrics",
    response_model=AdminMetricsOut,
    dependencies=[require_view_metrics],
)
async def get_metrics(uow: UnitOfWorkDependency) -> AdminMetricsOut:
    return await service.get_admin_metrics(uow)


@router.get(
    "/metrics/user-growth",
    response_model=list[UserGrowthPointOut],
    dependencies=[require_view_metrics],
)
async def get_user_growth(
    uow: UnitOfWorkDependency,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
) -> list[UserGrowthPointOut]:
    return await service.get_user_growth(uow, days=days)


@router.get(
    "/metrics/recent-activity",
    response_model=list[RecentActivityOut],
    dependencies=[require_view_metrics],
)
async def get_recent_activity(
    uow: UnitOfWorkDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[RecentActivityOut]:
    return await service.get_recent_activity(uow, limit=limit)


@router.get(
    "/audit",
    response_model=PaginationResponse[AuditLogOut],
    dependencies=[require_view_metrics],
)
async def list_audit_events(
    uow: UnitOfWorkDependency,
    pagination: Annotated[PaginationParams, Depends()],
    action: Annotated[str | None, Query()] = None,
    resource_type: Annotated[str | None, Query()] = None,
    user_id: Annotated[int | None, Query()] = None,
) -> PaginationResponse[AuditLogOut]:
    return await service.list_audit_events(
        uow,
        pagination=pagination,
        action=action,
        resource_type=resource_type,
        user_id=user_id,
    )


# ---------------------------------------------------------------------------
# User Management
# ---------------------------------------------------------------------------


@router.get(
    "/users",
    response_model=PaginationResponse[AdminUserOut],
    dependencies=[require_read_user],
)
async def list_users(
    uow: UnitOfWorkDependency,
    pagination: PaginationDependency,
) -> PaginationResponse[AdminUserOut]:
    return await service.list_users(uow, pagination=pagination, filters=[])


@router.get(
    "/users/{user_id}",
    response_model=AdminUserOut,
    dependencies=[require_read_user],
)
async def get_user(user_id: int, uow: UnitOfWorkDependency) -> AdminUserOut:
    return await service.get_user(uow, user_id=user_id)


@router.post(
    "/users",
    response_model=AdminUserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[require_create_user],
)
async def create_user(
    data: AdminUserCreateIn,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> AdminUserOut:
    user = await service.create_user(uow, data=data)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.USER_CREATED,
            resource_type=AuditResource.USER,
            resource_id=user.id,
            details={"email": user.email, "tenant_id": user.tenant_id},
        ),
    )
    return user


@router.patch(
    "/users/{user_id}",
    response_model=AdminUserOut,
    dependencies=[require_update_user],
)
async def update_user(
    user_id: int,
    data: AdminUserUpdateIn,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> AdminUserOut:
    user = await service.update_user(uow, user_id=user_id, data=data)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.USER_UPDATED,
            resource_type=AuditResource.USER,
            resource_id=user.id,
            details={"email": user.email},
        ),
    )
    return user


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_user],
)
async def delete_user(
    user_id: int,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
    current_user: JWTData = Depends(parse_jwt_user_data),
) -> None:
    await service.delete_user(
        uow, user_id=user_id, current_user_id=current_user.user_id
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.USER_DELETED,
            resource_type=AuditResource.USER,
            resource_id=user_id,
        ),
    )


# ---------------------------------------------------------------------------
# Role Management
# ---------------------------------------------------------------------------


@router.get(
    "/roles",
    response_model=list[RoleWithPermissionsOut],
    dependencies=[require_manage_roles],
)
async def list_roles(uow: UnitOfWorkDependency) -> list[RoleWithPermissionsOut]:
    return await service.list_roles(uow)


@router.post(
    "/roles",
    response_model=RoleWithPermissionsOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[require_manage_roles],
)
async def create_role(
    data: AdminRoleCreateIn,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> RoleWithPermissionsOut:
    role = await service.create_role(uow, data=data)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ROLE_CREATED,
            resource_type=AuditResource.ROLE,
            resource_id=role.id,
            details={"name": role.name, "detailed_name": role.detailed_name},
        ),
    )
    return role


@router.patch(
    "/roles/{role_id}",
    response_model=RoleWithPermissionsOut,
    dependencies=[require_manage_roles],
)
async def update_role(
    role_id: int,
    data: AdminRoleUpdateIn,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> RoleWithPermissionsOut:
    role = await service.update_role(uow, role_id=role_id, data=data)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ROLE_UPDATED,
            resource_type=AuditResource.ROLE,
            resource_id=role.id,
            details={"name": role.name, "detailed_name": role.detailed_name},
        ),
    )
    return role


@router.delete(
    "/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_manage_roles],
)
async def delete_role(
    role_id: int,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> None:
    await service.delete_role(uow, role_id=role_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.ROLE_DELETED,
            resource_type=AuditResource.ROLE,
            resource_id=role_id,
        ),
    )


@router.get(
    "/permissions",
    response_model=list[PermissionOut],
    dependencies=[require_manage_roles],
)
async def list_permissions(uow: UnitOfWorkDependency) -> list[PermissionOut]:
    return await service.list_permissions(uow)


@router.post(
    "/permissions",
    response_model=PermissionOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[require_manage_roles],
)
async def create_permission(
    data: AdminPermissionCreateIn,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> PermissionOut:
    permission = await service.create_permission(uow, data=data)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.PERMISSION_CREATED,
            resource_type=AuditResource.PERMISSION,
            resource_id=permission.id,
            details={"name": permission.name},
        ),
    )
    return permission


@router.patch(
    "/permissions/{permission_id}",
    response_model=PermissionOut,
    dependencies=[require_manage_roles],
)
async def update_permission(
    permission_id: int,
    data: AdminPermissionUpdateIn,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> PermissionOut:
    permission = await service.update_permission(
        uow, permission_id=permission_id, data=data
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.PERMISSION_UPDATED,
            resource_type=AuditResource.PERMISSION,
            resource_id=permission.id,
            details={"name": permission.name},
        ),
    )
    return permission


@router.delete(
    "/permissions/{permission_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_manage_roles],
)
async def delete_permission(
    permission_id: int,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> None:
    await service.delete_permission(uow, permission_id=permission_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.PERMISSION_DELETED,
            resource_type=AuditResource.PERMISSION,
            resource_id=permission_id,
        ),
    )


@router.post(
    "/roles/{role_id}/permissions/{permission_id}",
    status_code=status.HTTP_201_CREATED,
    dependencies=[require_manage_roles],
)
async def assign_permission(
    role_id: int,
    permission_id: int,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> None:
    await service.assign_permission(uow, role_id=role_id, permission_id=permission_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.PERMISSION_ASSIGNED,
            resource_type=AuditResource.ROLE_PERMISSION,
            resource_id=role_id,
            details={"permission_id": permission_id},
        ),
    )


@router.delete(
    "/roles/{role_id}/permissions/{permission_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_manage_roles],
)
async def revoke_permission(
    role_id: int,
    permission_id: int,
    uow: UnitOfWorkDependency,
    audit: AuditContextDependency,
) -> None:
    await service.revoke_permission(uow, role_id=role_id, permission_id=permission_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.PERMISSION_REVOKED,
            resource_type=AuditResource.ROLE_PERMISSION,
            resource_id=role_id,
            details={"permission_id": permission_id},
        ),
    )
