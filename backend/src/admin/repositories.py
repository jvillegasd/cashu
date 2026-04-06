from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.account.models import Account
from src.auth.models import AuthUser
from src.budget_allocation.models import Budget
from src.tenant.models import Tenant
from src.transaction.models import Transaction


@dataclass(frozen=True)
class AdminMetricsSnapshot:
    total_users: int
    active_users: int
    total_tenants: int
    total_transactions: int
    total_accounts: int
    total_budget_allocations: int


@dataclass(frozen=True)
class UserGrowthPointRow:
    date: str
    count: int


@dataclass(frozen=True)
class RecentActivityRow:
    id: int
    fullname: str
    tenant_name: str
    created_at: datetime


class AdminAnalyticsRepository:
    """Admin-scoped read repository for cross-tenant analytics queries."""

    def __init__(self, session: AsyncSession):
        self._session = session

    async def get_metrics_snapshot(self, active_since: datetime) -> AdminMetricsSnapshot:
        total_users = await self._count_non_deleted(AuthUser)
        total_tenants = await self._count_non_deleted(Tenant)
        total_transactions = await self._count_non_deleted(Transaction)
        total_accounts = await self._count_non_deleted(Account)
        total_budget_allocations = await self._count_non_deleted(Budget)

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

    async def get_user_growth(self, created_since: datetime) -> list[UserGrowthPointRow]:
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
                AuthUser.id,
                AuthUser.fullname,
                func.coalesce(Tenant.name, "No tenant").label("tenant_name"),
                AuthUser.created_at,
            )
            .outerjoin(
                Tenant,
                (Tenant.id == AuthUser.tenant_id) & Tenant.deleted_at.is_(None),
            )
            .where(AuthUser.deleted_at.is_(None))
            .order_by(AuthUser.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return [
            RecentActivityRow(
                id=row.id,
                fullname=row.fullname,
                tenant_name=row.tenant_name,
                created_at=row.created_at,
            )
            for row in result.all()
        ]

    async def _count_non_deleted(self, model: type[AuthUser | Tenant | Transaction | Account | Budget]) -> int:
        stmt = select(func.count()).select_from(model).where(model.deleted_at.is_(None))
        result = await self._session.execute(stmt)
        return result.scalar_one()
