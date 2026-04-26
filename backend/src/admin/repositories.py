from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.account.models import Account
from src.admin.schemas import (
    AdminMetricsSnapshot,
    RecentActivityRow,
    UserGrowthPointRow,
)
from src.audit.models import AuditLog
from src.auth.models import AuthUser
from src.budget.models import BudgetCategoryAllocation
from src.tenant.models import Tenant
from src.transaction.models import Transaction


class AdminAnalyticsRepository:
    """Admin-scoped read repository for cross-tenant analytics queries."""

    def __init__(self, session: AsyncSession):
        self._session = session

    async def get_metrics_snapshot(
        self, active_since: datetime
    ) -> AdminMetricsSnapshot:
        total_users = await self._count_non_deleted(AuthUser)
        total_tenants = await self._count_non_deleted(Tenant)
        total_transactions = await self._count_non_deleted(Transaction)
        total_accounts = await self._count_non_deleted(Account)
        total_budget_allocations = await self._count_non_deleted(
            BudgetCategoryAllocation
        )

        active_users_stmt = select(func.count(func.distinct(AuthUser.id))).where(
            AuthUser.deleted_at.is_(None),
            AuthUser.created_at >= active_since,
        )
        active_users_result = await self._session.execute(active_users_stmt)

        return AdminMetricsSnapshot(
            total_users=total_users,
            active_users=active_users_result.scalar_one(),
            total_tenants=total_tenants,
            total_transactions=total_transactions,
            total_accounts=total_accounts,
            total_budget_allocations=total_budget_allocations,
        )

    async def get_user_growth(
        self, created_since: datetime
    ) -> list[UserGrowthPointRow]:
        date_bucket = func.date(AuthUser.created_at)
        stmt = (
            select(
                date_bucket.label("date"),
                func.count(AuthUser.id).label("count"),
            )
            .where(
                AuthUser.deleted_at.is_(None),
                AuthUser.created_at >= created_since,
            )
            .group_by(date_bucket)
            .order_by(date_bucket.asc())
        )
        result = await self._session.execute(stmt)
        return [
            UserGrowthPointRow(
                date=str(row.date),
                count=row._mapping["count"],
            )
            for row in result.all()
        ]

    async def get_recent_activity(self, limit: int) -> list[RecentActivityRow]:
        stmt = (
            select(
                AuditLog.id,
                AuditLog.action,
                AuditLog.resource_type,
                AuditLog.resource_id,
                AuthUser.fullname,
                Tenant.name.label("tenant_name"),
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
            .where(AuditLog.deleted_at.is_(None))
            .order_by(AuditLog.performed_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return [
            RecentActivityRow(
                id=row.id,
                action=row.action,
                resource_type=row.resource_type,
                resource_id=row.resource_id,
                fullname=row.fullname,
                tenant_name=row.tenant_name,
                details=row.details,
                performed_at=row.performed_at,
            )
            for row in result.all()
        ]

    async def _count_non_deleted(
        self,
        model: type[
            AuthUser | Tenant | Transaction | Account | BudgetCategoryAllocation
        ],
    ) -> int:
        stmt = select(func.count()).select_from(model).where(model.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one()
