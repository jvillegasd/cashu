"""Tenant-related repository classes."""

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any, List, Optional, Type, TypeVar

from sqlalchemy import Select, and_, delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from src.constants import BRACKET_OPERATORS
from src.exceptions import NotFound
from src.pagination import PaginationParams, PaginationResult
from src.repository import BaseRepository
from src.schemas import QueryFilter
from src.tenant.exceptions import TenantAccessDenied
from src.tenant.models import Tenant, TenantableBase, TenantInvitation

if TYPE_CHECKING:
    from src.audit.context import AuditContext

TenantableT = TypeVar("TenantableT", bound=TenantableBase)


class TenantableRepository(BaseRepository[TenantableT]):
    """
    Repository class for tenant-aware models that automatically filters by tenant_id.

    This repository extends BaseRepository and automatically adds tenant filtering
    to all queries to ensure data isolation between tenants. It provides:
    - Automatic tenant filtering for all operations
    - Injected tenant_id for better performance and testability
    - Better error handling and validation
    - Type-safe tenant-aware operations
    - Bulk operations with tenant isolation

    Type Parameters:
        TenantableT: The SQLAlchemy ORM model class that extends TenantableBase
    """

    def __init__(
        self,
        model_class: Type[TenantableT],
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        """
        Initialize the tenantable repository.

        Args:
            model_class: The SQLAlchemy ORM model class that extends TenantableBase
            session: AsyncSession instance
            tenant_id: The tenant ID to filter by (required)
            audit_context: Optional request-scoped audit context forwarded
                to ``BaseRepository``; see that class for behavior details.
        """
        super().__init__(model_class, session, audit_context=audit_context)
        self._tenant_id = tenant_id

    def _add_tenant_filter(
        self, filters: Optional[List[QueryFilter]] = None
    ) -> List[QueryFilter]:
        """
        Add tenant filter to existing filters.

        Args:
            filters: Optional list of existing filters

        Returns:
            List of filters with tenant filter added
        """
        tenant_filter = QueryFilter(
            field_name="tenant_id",
            operation=BRACKET_OPERATORS["[eq]"],
            value=self._tenant_id,
        )

        if filters is None:
            return [tenant_filter]
        else:
            return [tenant_filter] + filters

    async def create(self, **kwargs) -> TenantableT:
        kwargs["tenant_id"] = self._tenant_id
        return await super().create(**kwargs)

    async def get_by_id(self, id: Any) -> TenantableT:
        query = select(self.model_class).where(
            and_(
                self.model_class.id == id,
                self.model_class.tenant_id == self._tenant_id,
                self.model_class.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(query)
        instance = result.scalar_one_or_none()
        if instance is None:
            raise NotFound()
        return instance

    # ``update_by_id`` / ``delete_by_id`` / ``hard_delete_by_id`` intentionally
    # inherit from ``BaseRepository``: they call ``self.get_by_id``, which
    # Python's MRO dispatches to the tenant-aware override above, so the rows
    # they touch are already tenant-scoped. Inheriting the base versions also
    # gives us the auto-audit hook for free.

    async def bulk_hard_delete(self, filters: List[QueryFilter]) -> int:
        """Hard-delete all records matching the given filters (tenant-scoped)."""
        return await super().bulk_hard_delete(self._add_tenant_filter(filters))

    async def hard_delete_all(self) -> int:
        """Hard-delete ALL records for the current tenant (includes soft-deleted)."""
        stmt = delete(self.model_class).where(
            self.model_class.tenant_id == self._tenant_id
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]

    async def bulk_create(self, values: List[dict[str, Any]]) -> List[TenantableT]:
        # Add tenant_id to all records
        tenant_aware_values = []
        for value in values:
            tenant_aware_value = value.copy()
            tenant_aware_value["tenant_id"] = self._tenant_id
            tenant_aware_values.append(tenant_aware_value)

        return await super().bulk_create(tenant_aware_values)

    async def bulk_update(self, values: List[dict[str, Any]]) -> None:
        # Validate that all records belong to current tenant
        for value in values:
            if "tenant_id" in value and value["tenant_id"] != self._tenant_id:
                raise TenantAccessDenied()

        # Add tenant_id to all records for consistency
        tenant_aware_values = []
        for value in values:
            tenant_aware_value = value.copy()
            tenant_aware_value["tenant_id"] = self._tenant_id
            tenant_aware_values.append(tenant_aware_value)

        await super().bulk_update(tenant_aware_values)

    def build_query(
        self,
        filters: Optional[List[QueryFilter]] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc",
        is_search: bool = False,
        include_deleted: bool = False,
    ) -> Select[tuple[Any, ...]]:
        tenant_aware_filters = self._add_tenant_filter(filters)
        return super().build_query(
            tenant_aware_filters, sort_by, sort_order, is_search, include_deleted
        )

    async def find_one(
        self, filters: List[QueryFilter], include_deleted: bool = False
    ) -> Optional[TenantableT]:
        tenant_aware_filters = self._add_tenant_filter(filters)
        return await super().find_one(tenant_aware_filters, include_deleted)

    async def find_all(
        self,
        filters: Optional[List[QueryFilter]] = None,
        pagination: Optional[PaginationParams] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc",
        include_deleted: bool = False,
    ) -> PaginationResult[TenantableT]:
        tenant_aware_filters = self._add_tenant_filter(filters)
        return await super().find_all(
            tenant_aware_filters, pagination, sort_by, sort_order, include_deleted
        )

    async def search(
        self,
        filters: List[QueryFilter],
        pagination: Optional[PaginationParams] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc",
        include_deleted: bool = False,
    ) -> PaginationResult[TenantableT]:
        tenant_aware_filters = self._add_tenant_filter(filters)
        return await super().search(
            tenant_aware_filters, pagination, sort_by, sort_order, include_deleted
        )

    async def count(
        self, filters: Optional[List[QueryFilter]] = None, include_deleted: bool = False
    ) -> int:
        tenant_aware_filters = self._add_tenant_filter(filters)
        return await super().count(tenant_aware_filters, include_deleted)

    async def exists(
        self, filters: List[QueryFilter], include_deleted: bool = False
    ) -> bool:
        tenant_aware_filters = self._add_tenant_filter(filters)
        return await super().exists(tenant_aware_filters, include_deleted)


class TenantRepository(BaseRepository[Tenant]):
    """Repository for Tenant model operations."""

    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(Tenant, session, audit_context=audit_context)

    async def get_by_name(self, name: str) -> Optional[Tenant]:
        """
        Get tenant by name.

        Args:
            name: Tenant name

        Returns:
            Tenant instance or None if not found
        """
        return await self.find_one(
            filters=[
                QueryFilter(
                    field_name="name",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=name,
                )
            ]
        )

    async def name_exists(self, name: str) -> bool:
        """
        Check if a tenant with the given name exists.

        Args:
            name: Tenant name

        Returns:
            True if tenant exists, False otherwise

        """
        return await self.exists(
            filters=[
                QueryFilter(
                    field_name="name",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=name,
                )
            ]
        )


class TenantInvitationRepository(TenantableRepository[TenantInvitation]):
    """Repository for current tenant invitation operations."""

    def __init__(
        self,
        session: AsyncSession,
        tenant_id: int,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            TenantInvitation, session, tenant_id, audit_context=audit_context
        )

    async def get_pending_by_email(self, email: str) -> Optional[TenantInvitation]:
        """
        Get pending invitation by email for the current tenant.

        Args:
            email: Email address

        Returns:
            TenantInvitation instance or None if not found (only returns non-expired)
        """
        now = datetime.now(UTC)
        return await self.find_one(
            filters=[
                QueryFilter(
                    field_name="email",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=email,
                ),
                QueryFilter(
                    field_name="is_used",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=False,
                ),
                QueryFilter(
                    field_name="expires_at",
                    operation=BRACKET_OPERATORS["[gt]"],
                    value=now,
                ),
            ]
        )

    async def get_pending_invitations(self) -> List[TenantInvitation]:
        """
        Get all pending invitations for the current tenant.

        Returns:
            List of pending TenantInvitation instances (not expired)
        """

        now = datetime.now(UTC)
        result = await self.find_all(
            filters=[
                QueryFilter(
                    field_name="is_used",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=False,
                ),
                QueryFilter(
                    field_name="expires_at",
                    operation=BRACKET_OPERATORS["[gt]"],
                    value=now,
                ),
            ]
        )
        return result.items

    async def mark_as_used(self, invitation_id: int) -> TenantInvitation | None:
        """
        Atomically mark an invitation as used (prevents race conditions).

        This method uses an atomic UPDATE operation to prevent TOCTOU (Time-Of-Check
        Time-Of-Use) vulnerabilities. It will only update the invitation if it's not
        already used, ensuring that concurrent requests cannot accept the same invitation.
        Automatically filters by tenant_id for security.

        Args:
            invitation_id: Invitation ID

        Returns:
            Updated TenantInvitation instance if successful, None if already used or expired

        Raises:
            NotFound: If invitation is not found or doesn't belong to this tenant
        """
        now = datetime.now(UTC)
        # Atomic UPDATE: only update if is_used is False, not expired, and belongs to tenant
        stmt = (
            update(TenantInvitation)
            .where(
                and_(
                    TenantInvitation.id == invitation_id,
                    TenantInvitation.tenant_id == self._tenant_id,
                    TenantInvitation.is_used.is_(False),
                    TenantInvitation.expires_at > now,
                    TenantInvitation.deleted_at.is_(None),
                )
            )
            .values(is_used=True, accepted_at=now)
            .returning(TenantInvitation)
        )

        result = await self._session.execute(stmt)
        await self._session.flush()

        updated_invitation = result.scalar_one_or_none()
        if updated_invitation:
            await self._session.refresh(updated_invitation)

        return updated_invitation


class GlobalTenantInvitationRepository(BaseRepository[TenantInvitation]):
    """Repository for global invitation operations (admin/cross-tenant)."""

    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(TenantInvitation, session, audit_context=audit_context)

    async def get_by_token(self, token: str) -> Optional[TenantInvitation]:
        """
        Get invitation by token (global search, not tenant-filtered).

        This method bypasses tenant filtering since invitation tokens
        should be globally accessible for cross-tenant operations.

        Args:
            token: Invitation token

        Returns:
            TenantInvitation instance or None if not found
        """
        query = select(TenantInvitation).where(
            and_(
                TenantInvitation.token == token,
                TenantInvitation.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(query)
        return result.scalar_one_or_none()

    async def get_by_email_and_tenant(
        self, email: str, tenant_id: int
    ) -> Optional[TenantInvitation]:
        """
        Get invitation by email and tenant ID.

        Args:
            email: Email address
            tenant_id: Tenant ID

        Returns:
            TenantInvitation instance or None if not found
        """
        return await self.find_one(
            filters=[
                QueryFilter(
                    field_name="email",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=email,
                ),
                QueryFilter(
                    field_name="tenant_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=tenant_id,
                ),
                QueryFilter(
                    field_name="is_used",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=False,
                ),
            ]
        )

    async def get_pending_invitations_by_tenant(
        self, tenant_id: int
    ) -> List[TenantInvitation]:
        """
        Get all pending invitations for a tenant.

        Args:
            tenant_id: Tenant ID

        Returns:
            List of pending TenantInvitation instances (not expired)
        """
        now = datetime.now(UTC)
        query = select(TenantInvitation).where(
            and_(
                TenantInvitation.tenant_id == tenant_id,
                TenantInvitation.is_used.is_(False),
                TenantInvitation.expires_at > now,
                TenantInvitation.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def mark_as_used(self, invitation_id: int) -> TenantInvitation | None:
        """
        Atomically mark an invitation as used (prevents race conditions).

        This method uses an atomic UPDATE operation to prevent TOCTOU (Time-Of-Check
        Time-Of-Use) vulnerabilities. It will only update the invitation if it's not
        already used, ensuring that concurrent requests cannot accept the same invitation.

        Args:
            invitation_id: Invitation ID

        Returns:
            Updated TenantInvitation instance if successful, None if already used

        Raises:
            NotFound: If invitation is not found
        """
        from src.tenant.models import TenantInvitation

        now = datetime.now(UTC)
        # Atomic UPDATE: only update if is_used is False and not expired
        stmt = (
            update(TenantInvitation)
            .where(
                and_(
                    TenantInvitation.id == invitation_id,
                    TenantInvitation.is_used.is_(False),
                    TenantInvitation.expires_at > now,
                    TenantInvitation.deleted_at.is_(None),
                )
            )
            .values(is_used=True, accepted_at=now)
            .returning(TenantInvitation)
        )

        result = await self._session.execute(stmt)
        await self._session.flush()

        updated_invitation = result.scalar_one_or_none()
        if updated_invitation:
            await self._session.refresh(updated_invitation)

        return updated_invitation
