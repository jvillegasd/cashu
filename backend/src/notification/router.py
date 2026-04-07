"""Notification domain API endpoints."""

from fastapi import APIRouter, status
from src.dependencies import PaginationDependency, TenantableUnitOfWorkDependency
from src.notification.dependencies import require_manage_notifications
from src.notification.schemas import NotificationOut, UnreadCountOut
from src.pagination import PaginationResponse

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    dependencies=[require_manage_notifications],
)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=PaginationResponse[NotificationOut],
)
async def list_notifications(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
):
    result = await uow.notifications.find_all(
        pagination=pagination,
        sort_by="created_at",
        sort_order="desc",
    )
    items = [NotificationOut.model_validate(n) for n in result.items]
    return PaginationResponse.from_pagination_result(result, items)


@router.get(
    "/unread-count",
    status_code=status.HTTP_200_OK,
    response_model=UnreadCountOut,
)
async def get_unread_count(uow: TenantableUnitOfWorkDependency):
    count = await uow.notifications.count_unread()
    return UnreadCountOut(count=count)


@router.patch(
    "/read",
    status_code=status.HTTP_200_OK,
)
async def mark_all_as_read(uow: TenantableUnitOfWorkDependency):
    updated = await uow.notifications.mark_all_as_read()
    return {"updated": updated}


@router.delete(
    "",
    status_code=status.HTTP_200_OK,
)
async def delete_all_notifications(uow: TenantableUnitOfWorkDependency):
    deleted = await uow.notifications.hard_delete_all()
    return {"deleted": deleted}


@router.delete(
    "/{notification_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_notification(
    notification_id: int,
    uow: TenantableUnitOfWorkDependency,
):
    await uow.notifications.hard_delete_by_id(notification_id)
