"""Category domain API endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import AuditContextDependency
from src.audit.service import log_audit_event
from src.category.constants import RolloverType
from src.category.dependencies import (
    CategoryFilterSet,
    CategoryGroupFilterSet,
    require_create_category,
    require_delete_category,
    require_read_category,
    require_update_category,
)
from src.category.schemas import (
    CategoryCreateIn,
    CategoryGroupCreateIn,
    CategoryGroupOut,
    CategoryGroupUpdateIn,
    CategoryOut,
    CategoryUpdateIn,
)
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
    get_filters_with_filter_set,
)
from src.pagination import PaginationResponse
from src.schemas import QueryFilter

CategoryFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(CategoryFilterSet))
]
CategoryGroupFiltersDep = Annotated[
    list[QueryFilter], Depends(get_filters_with_filter_set(CategoryGroupFilterSet))
]

# ─── Category Groups ───

category_group_router = APIRouter(prefix="/category-groups", tags=["Categories"])


@category_group_router.get(
    "",
    response_model=PaginationResponse[CategoryGroupOut],
    dependencies=[require_read_category],
)
async def list_category_groups(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: CategoryGroupFiltersDep,
):
    result = await uow.category_groups.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by,
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(
        result,
        [
            CategoryGroupOut.model_validate(i, from_attributes=True)
            for i in result.items
        ],
    )


@category_group_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CategoryGroupOut,
    dependencies=[require_create_category],
)
async def create_category_group(
    data: CategoryGroupCreateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    group = await uow.category_groups.create(**data.model_dump())
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.CATEGORY_GROUP_CREATED,
            resource_type=AuditResource.CATEGORY_GROUP,
            resource_id=group.id,
            details={"name": group.name},
        ),
    )
    return CategoryGroupOut.model_validate(group, from_attributes=True)


@category_group_router.get(
    "/{group_id}",
    response_model=CategoryGroupOut,
    dependencies=[require_read_category],
)
async def get_category_group(group_id: int, uow: TenantableUnitOfWorkDependency):
    group = await uow.category_groups.get_by_id(group_id)
    return CategoryGroupOut.model_validate(group, from_attributes=True)


@category_group_router.put(
    "/{group_id}",
    response_model=CategoryGroupOut,
    dependencies=[require_update_category],
)
async def update_category_group(
    group_id: int,
    data: CategoryGroupUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    group = await uow.category_groups.update_by_id(
        group_id, **data.model_dump(exclude_unset=True)
    )
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.CATEGORY_GROUP_UPDATED,
            resource_type=AuditResource.CATEGORY_GROUP,
            resource_id=group.id,
            details={"name": group.name},
        ),
    )
    return CategoryGroupOut.model_validate(group, from_attributes=True)


@category_group_router.delete(
    "/{group_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_category],
)
async def delete_category_group(
    group_id: int,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    group = await uow.category_groups.get_by_id(group_id)
    await uow.category_groups.delete_by_id(group_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.CATEGORY_GROUP_DELETED,
            resource_type=AuditResource.CATEGORY_GROUP,
            resource_id=group_id,
            details={"name": group.name if group else None},
        ),
    )


# ─── Categories ───

category_router = APIRouter(prefix="/categories", tags=["Categories"])


@category_router.get(
    "",
    response_model=PaginationResponse[CategoryOut],
    dependencies=[require_read_category],
)
async def list_categories(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: CategoryFiltersDep,
):
    result = await uow.categories.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by,
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(
        result,
        [CategoryOut.model_validate(i, from_attributes=True) for i in result.items],
    )


@category_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CategoryOut,
    dependencies=[require_create_category],
)
async def create_category(
    data: CategoryCreateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    category = await uow.categories.create(**data.model_dump())
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.CATEGORY_CREATED,
            resource_type=AuditResource.CATEGORY,
            resource_id=category.id,
            details={"name": category.name},
        ),
    )
    return CategoryOut.model_validate(category, from_attributes=True)


@category_router.get(
    "/{category_id}",
    response_model=CategoryOut,
    dependencies=[require_read_category],
)
async def get_category(category_id: int, uow: TenantableUnitOfWorkDependency):
    category = await uow.categories.get_by_id(category_id)
    return CategoryOut.model_validate(category, from_attributes=True)


@category_router.put(
    "/{category_id}",
    response_model=CategoryOut,
    dependencies=[require_update_category],
)
async def update_category(
    category_id: int,
    data: CategoryUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    # Validate rollover coherence against the MERGED persisted + patch state.
    # Doing this here (rather than in the schema) lets partial updates that
    # only send ``rollover_type`` succeed when the stored row already carries
    # a valid ``rollover_start_month``.
    payload = data.model_dump(exclude_unset=True)
    if "rollover_type" in payload or "rollover_start_month" in payload:
        current = await uow.categories.get_by_id(category_id)
        merged_type = payload.get("rollover_type", current.rollover_type)
        merged_start = payload.get(
            "rollover_start_month", current.rollover_start_month
        )
        if merged_type != RolloverType.NONE and merged_start is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="rollover_start_month is required when rollover is enabled",
            )
        if merged_type == RolloverType.NONE:
            payload["rollover_start_month"] = None

    category = await uow.categories.update_by_id(category_id, **payload)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.CATEGORY_UPDATED,
            resource_type=AuditResource.CATEGORY,
            resource_id=category.id,
            details={"name": category.name},
        ),
    )
    return CategoryOut.model_validate(category, from_attributes=True)


@category_router.delete(
    "/{category_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[require_delete_category],
)
async def delete_category(
    category_id: int,
    uow: TenantableUnitOfWorkDependency,
    audit: AuditContextDependency,
):
    category = await uow.categories.get_by_id(category_id)
    await uow.categories.delete_by_id(category_id)
    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.CATEGORY_DELETED,
            resource_type=AuditResource.CATEGORY,
            resource_id=category_id,
            details={"name": category.name if category else None},
        ),
    )
