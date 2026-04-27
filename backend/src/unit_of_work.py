"""
Unit of Work pattern implementation for managing database transactions.

This module provides a Unit of Work pattern that manages database sessions
and provides transaction management capabilities similar to C#'s DbContext.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING, Annotated, Optional, TypeVar

if TYPE_CHECKING:
    from src.admin.repositories import AdminAnalyticsRepository
    from src.audit.context import AuditContext
    from src.notification.repositories import NotificationRepository

from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from src.account.repositories import AccountRepository
from src.admin.repositories import AdminAnalyticsRepository
from src.attachment.repositories import TransactionAttachmentRepository
from src.audit.repositories import AuditLogRepository
from src.auth.repositories import (
    AuthRefreshTokenRepository,
    AuthUserRepository,
    UserSettingRepository,
)
from src.budget.repositories import (
    BudgetCategoryAllocationRepository,
    BudgetCategoryRepository,
    BudgetPeriodRepository,
    BudgetRepository,
)
from src.category.repositories import CategoryGroupRepository, CategoryRepository
from src.exchange_rate.repositories import ExchangeRateRepository
from src.interfaces import IUnitOfWork
from src.recurrent.repositories import (
    RecurrentPaymentRepository,
    RecurrentTransactionRepository,
)
from src.security.repositories import (
    SecurityPermissionRepository,
    SecurityRolePermissionRepository,
    SecurityRoleRepository,
)
from src.settings import settings
from src.tenant.exceptions import TenantNotFound
from src.tenant.repositories import (
    GlobalTenantInvitationRepository,
    TenantInvitationRepository,
    TenantRepository,
)
from src.transaction.repositories import TransactionRepository

# Database engine and session factory
DATABASE_URL = str(settings.DATABASE_URL)
engine = create_async_engine(
    DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_pre_ping=True,
    pool_recycle=1800,
)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

T = TypeVar("T")


class UnitOfWork(IUnitOfWork):
    """
    SQLAlchemy-based implementation of the Unit of Work pattern.

    This concrete implementation uses SQLAlchemy's AsyncSession for database
    session management and provides direct access to repository instances.
    See IUnitOfWork interface for comprehensive usage examples and documentation.
    """

    def __init__(
        self,
        tenant_id: Optional[int] = None,
        user_id: Optional[int] = None,
        audit_context: "Optional[AuditContext]" = None,
    ):
        """
        Initialize the Unit of Work.

        Args:
            tenant_id: Optional tenant ID for tenantable repositories.
            user_id: Optional user ID for user-scoped repositories (notifications).
            audit_context: Optional request-scoped actor + client metadata.
                When set, every repository built by this UoW writes audit
                rows automatically from its CRUD methods. When ``None`` (e.g.
                background tasks, tests bypassing the dependency factory)
                the auto-audit hook silently no-ops.
        """
        self._session: AsyncSession | None = None
        self._tenant_id = tenant_id
        self._user_id = user_id
        self._audit_context = audit_context
        self._tenant_invitations: TenantInvitationRepository | None = None
        self._accounts: AccountRepository | None = None
        self._category_groups: CategoryGroupRepository | None = None
        self._categories: CategoryRepository | None = None
        self._transactions: TransactionRepository | None = None
        self._transaction_attachments: TransactionAttachmentRepository | None = None
        self._recurrent_transactions: RecurrentTransactionRepository | None = None
        self._recurrent_payments: RecurrentPaymentRepository | None = None
        self._budgets: BudgetRepository | None = None
        self._budget_categories: BudgetCategoryRepository | None = None
        self._budget_periods: BudgetPeriodRepository | None = None
        self._budget_category_allocations: BudgetCategoryAllocationRepository | None = (
            None
        )
        self._notifications: NotificationRepository | None = None

    @property
    def session(self) -> AsyncSession:
        """
        Get the current database session.

        Returns:
            The current AsyncSession instance

        Raises:
            RuntimeError: If no session is active
        """
        if self._session is None:
            raise RuntimeError(
                "No active session. Use UnitOfWork as context manager or call begin() first."
            )
        return self._session

    async def toctou_lock(self, key: str) -> None:
        """Acquire a transaction-scoped advisory lock keyed by *key*.

        See ``IUnitOfWork.toctou_lock`` for rationale. Implementation
        uses PostgreSQL ``pg_advisory_xact_lock`` with a ``bigint``
        derived from ``hashtextextended`` so any string key maps to a
        stable integer slot.
        """
        await self.session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
            {"k": key},
        )

    @property
    def tenant_invitations(self) -> TenantInvitationRepository:
        """
        Lazy-loaded property for tenant invitations repository.

        This property only initializes the repository when accessed, allowing
        non-tenant endpoints to work without tenant context.

        Returns:
            TenantInvitationRepository instance

        Raises:
            TenantNotFound: If no tenant_id is available when repository is accessed
        """
        if self._tenant_id is None:
            raise TenantNotFound()

        if self._tenant_invitations is None:
            self._tenant_invitations = TenantInvitationRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )

        return self._tenant_invitations

    @property
    def accounts(self) -> AccountRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._accounts is None:
            self._accounts = AccountRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._accounts

    @property
    def category_groups(self) -> CategoryGroupRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._category_groups is None:
            self._category_groups = CategoryGroupRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._category_groups

    @property
    def categories(self) -> CategoryRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._categories is None:
            self._categories = CategoryRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._categories

    @property
    def transactions(self) -> TransactionRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._transactions is None:
            self._transactions = TransactionRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._transactions

    @property
    def transaction_attachments(self) -> TransactionAttachmentRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._transaction_attachments is None:
            self._transaction_attachments = TransactionAttachmentRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._transaction_attachments

    @property
    def recurrent_transactions(self) -> RecurrentTransactionRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._recurrent_transactions is None:
            self._recurrent_transactions = RecurrentTransactionRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._recurrent_transactions

    @property
    def recurrent_payments(self) -> RecurrentPaymentRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._recurrent_payments is None:
            self._recurrent_payments = RecurrentPaymentRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._recurrent_payments

    @property
    def budgets(self) -> BudgetRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._budgets is None:
            self._budgets = BudgetRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._budgets

    @property
    def budget_categories(self) -> BudgetCategoryRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._budget_categories is None:
            self._budget_categories = BudgetCategoryRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._budget_categories

    @property
    def budget_periods(self) -> BudgetPeriodRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._budget_periods is None:
            self._budget_periods = BudgetPeriodRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._budget_periods

    @property
    def budget_category_allocations(self) -> BudgetCategoryAllocationRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._budget_category_allocations is None:
            self._budget_category_allocations = BudgetCategoryAllocationRepository(
                self.session,
                self._tenant_id,
                audit_context=self._audit_context,
            )
        return self._budget_category_allocations

    @property
    def notifications(self) -> NotificationRepository:
        if self._tenant_id is None:
            raise TenantNotFound()
        if self._user_id is None:
            raise RuntimeError("user_id required for notifications repository.")
        if self._notifications is None:
            from src.notification.repositories import NotificationRepository

            self._notifications = NotificationRepository(
                self.session,
                self._tenant_id,
                self._user_id,
                audit_context=self._audit_context,
            )
        return self._notifications

    async def begin(self):
        """
        Begin a new database session and transaction.

        Raises:
            RuntimeError: If session is already active
        """
        if self._session is not None:
            raise RuntimeError("Session already active. Call close() first.")

        self._session = AsyncSessionLocal()

        # Initialize all repositories
        self._init_general_repositories()

    async def commit(self):
        """
        Commit the current transaction.

        Raises:
            RuntimeError: If no active session to commit
        """
        if self._session is None:
            raise RuntimeError("No active session to commit.")

        await self._session.commit()

    async def rollback(self):
        """
        Rollback the current transaction.

        Raises:
            RuntimeError: If no active session to rollback
        """
        if self._session is None:
            raise RuntimeError("No active session to rollback.")

        await self._session.rollback()

    async def close(self):
        """
        Close the current session and clean up resources."""
        if self._session is None:
            return

        await self._session.close()
        self._session = None

    async def __aenter__(self) -> "UnitOfWork":
        """
        Async context manager entry point."""
        await self.begin()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """
        Async context manager exit point.

        Automatically commits on success, rolls back on exception."""
        try:
            if exc_type is not None:
                # Exception occurred, rollback
                await self.rollback()
            else:
                # No exception, commit
                await self.commit()
        finally:
            await self.close()

    def _init_general_repositories(self):
        """Initialize repositories that don't require tenant context."""
        ctx = self._audit_context
        self.exchange_rates = ExchangeRateRepository(self.session)
        self.audit_logs = AuditLogRepository(self.session, audit_context=ctx)
        self.admin_analytics = AdminAnalyticsRepository(self.session)
        self.auth_users = AuthUserRepository(self.session, audit_context=ctx)
        self.auth_refresh_tokens = AuthRefreshTokenRepository(
            self.session, audit_context=ctx
        )
        self.user_settings = UserSettingRepository(self.session, audit_context=ctx)
        self.security_roles = SecurityRoleRepository(self.session, audit_context=ctx)
        self.security_permissions = SecurityPermissionRepository(
            self.session, audit_context=ctx
        )
        self.security_role_permissions = SecurityRolePermissionRepository(
            self.session, audit_context=ctx
        )
        self.tenants = TenantRepository(self.session, audit_context=ctx)
        self.global_tenant_invitations = GlobalTenantInvitationRepository(
            self.session, audit_context=ctx
        )


async def get_unit_of_work() -> AsyncGenerator[IUnitOfWork, None]:
    """Dependency injection for IUnitOfWork.

    Provides a UnitOfWork instance with automatic transaction management.
    Does not include tenant context — for tenantable endpoints, use
    get_tenantable_unit_of_work from src.dependencies instead.
    """
    uow = UnitOfWork()

    try:
        await uow.begin()
        yield uow
        await uow.commit()
    except Exception:
        await uow.rollback()
        raise
    finally:
        await uow.close()


UnitOfWorkDependency = Annotated[IUnitOfWork, Depends(get_unit_of_work)]
