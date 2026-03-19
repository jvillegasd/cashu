"""
Unit of Work pattern implementation for managing database transactions.

This module provides a Unit of Work pattern that manages database sessions
and provides transaction management capabilities similar to C#'s DbContext.
"""

from typing import Optional, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from src.auth.repositories import AuthRefreshTokenRepository, AuthUserRepository
from src.interfaces import IUnitOfWork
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

# Database engine and session factory
DATABASE_URL = str(settings.DATABASE_URL)
engine = create_async_engine(DATABASE_URL)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

T = TypeVar("T")


class UnitOfWork(IUnitOfWork):
    """
    SQLAlchemy-based implementation of the Unit of Work pattern.

    This concrete implementation uses SQLAlchemy's AsyncSession for database
    session management and provides direct access to repository instances.
    See IUnitOfWork interface for comprehensive usage examples and documentation.
    """

    def __init__(self, tenant_id: Optional[int] = None):
        """
        Initialize the Unit of Work.

        Args:
            tenant_id: Optional tenant ID to use for tenantable repositories.
        """
        self._session: AsyncSession | None = None
        self._tenant_id = tenant_id
        self._tenant_invitations: TenantInvitationRepository | None = None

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
                self.session, self._tenant_id
            )

        return self._tenant_invitations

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
        self.auth_users = AuthUserRepository(self.session)
        self.auth_refresh_tokens = AuthRefreshTokenRepository(self.session)
        self.security_roles = SecurityRoleRepository(self.session)
        self.security_permissions = SecurityPermissionRepository(self.session)
        self.security_role_permissions = SecurityRolePermissionRepository(self.session)
        self.tenants = TenantRepository(self.session)
        self.global_tenant_invitations = GlobalTenantInvitationRepository(self.session)
