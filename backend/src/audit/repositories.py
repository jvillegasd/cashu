"""Audit logging domain repository."""

from typing import TYPE_CHECKING

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.audit.models import AuditLog
from src.audit.schemas import AuditLogRow
from src.auth.models import AuthUser
from src.pagination import PaginationParams, PaginationResult
from src.repository import BaseRepository
from src.tenant.models import Tenant

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class AuditLogRepository(BaseRepository[AuditLog]):
    # The audit log is the trail; it must never audit its own writes. The
    # auto-audit hook in ``BaseRepository`` checks this flag and bails so any
    # ``audit_logs.create(...)`` call (or, defensively, any future explicit
    # write that goes through this repository) does not recurse.
    __audit_skip__ = True

    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(AuditLog, session, audit_context=audit_context)

    async def list_with_actor(
        self,
        *,
        action: str | None,
        resource_type: str | None,
        user_id: int | None,
        pagination: PaginationParams,
    ) -> PaginationResult[AuditLogRow]:
        """List audit log rows joined with actor (user) and tenant metadata."""

        conditions = [AuditLog.deleted_at.is_(None)]
        if action is not None:
            conditions.append(AuditLog.action == action)
        if resource_type is not None:
            conditions.append(AuditLog.resource_type == resource_type)
        if user_id is not None:
            conditions.append(AuditLog.user_id == user_id)

        count_stmt = select(func.count()).select_from(AuditLog).where(*conditions)
        total = (await self._session.execute(count_stmt)).scalar_one()

        stmt = (
            select(
                AuditLog.id,
                AuditLog.user_id,
                AuthUser.email.label("user_email"),
                AuthUser.fullname.label("user_fullname"),
                AuditLog.tenant_id,
                Tenant.name.label("tenant_name"),
                AuditLog.action,
                AuditLog.resource_type,
                AuditLog.resource_id,
                AuditLog.ip_address,
                AuditLog.details,
                AuditLog.performed_at,
            )
            .outerjoin(
                AuthUser,
                (AuthUser.id == AuditLog.user_id) & AuthUser.deleted_at.is_(None),
            )
            .outerjoin(
                Tenant,
                (Tenant.id == AuditLog.tenant_id) & Tenant.deleted_at.is_(None),
            )
            .where(*conditions)
            .order_by(AuditLog.performed_at.desc())
        )

        if not pagination.get_all:
            stmt = stmt.limit(pagination.page_size).offset(
                (pagination.page - 1) * pagination.page_size
            )

        result = await self._session.execute(stmt)
        rows = [
            AuditLogRow(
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
            for row in result.all()
        ]

        return PaginationResult[AuditLogRow](
            items=rows,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )
