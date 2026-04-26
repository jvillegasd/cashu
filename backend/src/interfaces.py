"""
Interfaces for the application.

This module defines abstract interfaces that provide contracts for
implementations, ensuring consistent behavior across the codebase.
"""

from abc import ABC, abstractmethod

from sqlalchemy.ext.asyncio import AsyncSession
from src.account.repositories import AccountRepository
from src.admin.repositories import AdminAnalyticsRepository
from src.attachment.repositories import TransactionAttachmentRepository
from src.audit.repositories import AuditLogRepository
from src.auth.repositories import (
    AuthRefreshTokenRepository,
    AuthUserRepository,
    UserSettingRepository,
)
from src.budget_allocation.repositories import (
    BudgetBookRepository,
    BudgetCarryoverRepository,
    BudgetPoolBalanceRepository,
    BudgetRepository,
)
from src.category.repositories import CategoryGroupRepository, CategoryRepository
from src.exchange_rate.repositories import ExchangeRateRepository
from src.notification.repositories import NotificationRepository
from src.recurrent.repositories import (
    RecurrentPaymentRepository,
    RecurrentTransactionRepository,
)
from src.security.repositories import (
    SecurityPermissionRepository,
    SecurityRolePermissionRepository,
    SecurityRoleRepository,
)
from src.tenant.repositories import (
    GlobalTenantInvitationRepository,
    TenantInvitationRepository,
    TenantRepository,
)
from src.transaction.repositories import TransactionRepository


class IUnitOfWork(ABC):
    """
    Abstract interface for Unit of Work pattern.

    This interface defines the contract for managing database transactions
    and providing access to repositories within a single transaction context.
    Similar to C#'s DbContext, it maintains a single session for all operations
    and provides transaction management capabilities.

    Repository Management:
    - General repositories are initialized directly when begin() is called,
      providing immediate access to all standard repositories
    - Tenant-specific repositories (tenant_invitations) are lazy-loaded properties
      that only initialize when accessed, allowing non-tenant endpoints to work
      without tenant context
    - Tenant repositories will raise TenantNotFound if accessed without a valid
      tenant_id

    Usage Examples:
        # Non-tenant endpoint (registration, login)
        async with UnitOfWork() as uow:
            user = await uow.auth_users.create(name="John", email="john@example.com")
            role = await uow.security_roles.create(name="admin", description="Administrator")
            # tenant_invitations not accessed, no tenant context needed

        # Tenant-aware endpoint
        async with UnitOfWork(tenant_id=123) as uow:
            user = await uow.auth_users.create(name="Jane", email="jane@example.com")
            invitation = await uow.tenant_invitations.create(...)  # Lazy-loaded
            # All operations are in the same transaction

        # Manual session management
        uow = UnitOfWork(tenant_id=456)
        await uow.begin()
        try:
            user = await uow.auth_users.create(name="Bob", email="bob@example.com")
            await uow.commit()
        except Exception:
            await uow.rollback()
            raise
        finally:
            await uow.close()

    Transaction Management:
    - All operations within a context are part of a single transaction
    - Automatic commit on successful completion, rollback on exceptions
    - Manual transaction control available via commit()/rollback() methods
    - Repositories should never commit changes themselves - they only flush
      changes to the session, and the UnitOfWork handles the actual commit
    """

    # Repository attributes - these are initialized directly as instance attributes
    # when begin() is called, providing direct access to repository instances
    audit_logs: AuditLogRepository
    exchange_rates: ExchangeRateRepository
    auth_users: AuthUserRepository
    auth_refresh_tokens: AuthRefreshTokenRepository
    user_settings: UserSettingRepository
    security_roles: SecurityRoleRepository
    security_permissions: SecurityPermissionRepository
    security_role_permissions: SecurityRolePermissionRepository
    tenants: TenantRepository
    global_tenant_invitations: GlobalTenantInvitationRepository
    admin_analytics: AdminAnalyticsRepository
    budget_books: BudgetBookRepository

    @property
    @abstractmethod
    def session(self) -> AsyncSession:
        """
        Return the active ``AsyncSession`` bound to the current transaction.

        Intended for cross-cutting concerns (e.g. audit logging via a
        SAVEPOINT) that need to run work inside the ongoing transaction
        without reaching into repository internals. Raises if ``begin()``
        has not been called.
        """

    @abstractmethod
    async def toctou_lock(self, key: str) -> None:
        """
        Acquire a transaction-scoped advisory lock keyed by *key*.

        Serializes read-modify-write code paths (time-of-check vs
        time-of-use races) that application logic cannot delegate to
        row-level locking — typically because the invariant spans
        rows that may not exist yet.

        Blocks until the lock is granted. Released automatically on
        commit or rollback — no manual unlock required. The *key*
        string should uniquely identify the resource being serialized
        (e.g. ``"move_budget:42:2026-04-01"``).

        Multiple calls with different keys in the same transaction
        are safe; with the same key they are re-entrant no-ops on
        most backends.
        """
        pass

    @abstractmethod
    async def begin(self) -> None:
        """
        Begin a new database session and transaction.

        This method should create a new database session and start a transaction.
        All subsequent operations will be part of this transaction until
        commit() or rollback() is called.

        Repository attributes are initialized during this call, making them
        immediately available for use. Tenant-specific repositories will raise
        TenantNotFound if no valid tenant_id is provided.
        """
        pass

    @abstractmethod
    async def commit(self) -> None:
        """
        Commit the current transaction.

        This method should commit all pending changes to the database.
        After committing, the session should remain active for further operations.
        """
        pass

    @abstractmethod
    async def rollback(self) -> None:
        """
        Rollback the current transaction.

        This method should roll back all pending changes in the current transaction.
        After rollback, the session should remain active for further operations.
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """
        Close the current session.

        This method should close the database session and clean up resources.
        After closing, a new session must be started with begin().
        """
        pass

    @abstractmethod
    async def __aenter__(self) -> "IUnitOfWork":
        """
        Async context manager entry point.

        Returns:
            Self for use in async with statement
        """
        pass

    @abstractmethod
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """
        Async context manager exit point.

        This method should handle cleanup when exiting the context manager.
        If an exception occurred, it should roll back the transaction.
        Otherwise, it should commit the transaction.
        """
        pass

    @property
    @abstractmethod
    def tenant_invitations(self) -> TenantInvitationRepository:
        """Lazy-loaded repository for tenant invitations."""
        pass

    @property
    @abstractmethod
    def accounts(self) -> AccountRepository:
        """Lazy-loaded repository for accounts."""
        pass

    @property
    @abstractmethod
    def category_groups(self) -> CategoryGroupRepository:
        """Lazy-loaded repository for category groups."""
        pass

    @property
    @abstractmethod
    def categories(self) -> CategoryRepository:
        """Lazy-loaded repository for categories."""
        pass

    @property
    @abstractmethod
    def transactions(self) -> TransactionRepository:
        """Lazy-loaded repository for transactions."""
        pass

    @property
    @abstractmethod
    def transaction_attachments(self) -> TransactionAttachmentRepository:
        """Lazy-loaded repository for transaction attachments."""
        pass

    @property
    @abstractmethod
    def recurrent_transactions(self) -> RecurrentTransactionRepository:
        """Lazy-loaded repository for recurrent transactions."""
        pass

    @property
    @abstractmethod
    def recurrent_payments(self) -> RecurrentPaymentRepository:
        """Lazy-loaded repository for recurrent payments."""
        pass

    @property
    @abstractmethod
    def budgets(self) -> BudgetRepository:
        """Lazy-loaded repository for budgets."""
        pass

    @property
    @abstractmethod
    def budget_books(self) -> BudgetBookRepository:
        """Lazy-loaded repository for user-owned budget settings."""
        pass

    @property
    @abstractmethod
    def carryovers(self) -> BudgetCarryoverRepository:
        """Lazy-loaded repository for budget rollover snapshots."""
        pass

    @property
    @abstractmethod
    def budget_pool_balances(self) -> BudgetPoolBalanceRepository:
        """Lazy-loaded repository for general-pool ledger snapshots."""
        pass

    @property
    @abstractmethod
    def notifications(self) -> NotificationRepository:
        """Lazy-loaded repository for notifications."""
        pass
