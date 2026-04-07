from typing import TYPE_CHECKING, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from src.constants import BRACKET_OPERATORS
from src.pagination import PaginationResult
from src.repository import BaseRepository
from src.schemas import QueryFilter
from src.security.models import SecurityPermission, SecurityRole, SecurityRolePermission

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class SecurityRoleRepository(BaseRepository[SecurityRole]):
    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(SecurityRole, session, audit_context=audit_context)

    async def get_by_name(self, role_name: str) -> Optional[SecurityRole]:
        """
        Get security role by name.

        Args:
            role_name: The role name to search for

        Returns:
            SecurityRole instance or None if not found
        """
        return await self.find_one(
            [
                QueryFilter(
                    field_name="name",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=role_name,
                )
            ]
        )


class SecurityPermissionRepository(BaseRepository[SecurityPermission]):
    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(SecurityPermission, session, audit_context=audit_context)

    async def get_by_name(self, permission_name: str) -> Optional[SecurityPermission]:
        """
        Get security permission by name.

        Args:
            permission_name: The permission name to search for

        Returns:
            SecurityPermission instance or None if not found
        """
        return await self.find_one(
            [
                QueryFilter(
                    field_name="name",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=permission_name,
                )
            ]
        )


class SecurityRolePermissionRepository(BaseRepository[SecurityRolePermission]):
    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(
            SecurityRolePermission, session, audit_context=audit_context
        )

    async def get_by_role_and_permission_name(
        self, role_id: int, permission_name: str
    ) -> Optional[SecurityRolePermission]:
        """
        Get role permission by role ID and permission name.

        Args:
            role_id: The role ID
            permission_name: The permission name

        Returns:
            SecurityRolePermission instance or None if not found
        """
        return await self.find_one(
            [
                QueryFilter(
                    field_name="role_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=role_id,
                ),
                QueryFilter(
                    field_name="name",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=permission_name,
                    relation_table_name="security_permission",
                ),
            ]
        )

    async def get_by_role_and_permission(
        self, role_id: int, permission_id: int
    ) -> Optional[SecurityRolePermission]:
        """
        Get role permission by role ID and permission ID.

        Args:
            role_id: The role ID
            permission_id: The permission ID

        Returns:
            SecurityRolePermission instance or None if not found
        """
        return await self.find_one(
            [
                QueryFilter(
                    field_name="role_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=role_id,
                ),
                QueryFilter(
                    field_name="permission_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=permission_id,
                ),
            ]
        )

    async def get_permissions_by_role(
        self, role_id: int
    ) -> PaginationResult[SecurityRolePermission]:
        """
        Get all permissions for a specific role.

        Args:
            role_id: The role ID

        Returns:
            List of SecurityRolePermission instances
        """
        return await self.find_all(
            filters=[
                QueryFilter(
                    field_name="role_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=role_id,
                )
            ],
        )

    async def get_permission_names_for_role(self, role_id: int) -> list[str]:
        """Return a flat list of permission names granted to a role.

        Used to embed permissions in the user profile response so the frontend
        can hide write controls without making a separate API call.
        """
        stmt = (
            select(SecurityPermission.name)
            .join(
                SecurityRolePermission,
                SecurityRolePermission.permission_id == SecurityPermission.id,
            )
            .where(
                SecurityRolePermission.role_id == role_id,
                SecurityRolePermission.deleted_at.is_(None),
                SecurityPermission.deleted_at.is_(None),
            )
        )
        result = await self._session.execute(stmt)
        return [row[0] for row in result.all()]

    async def get_roles_by_permission(
        self, permission_id: int
    ) -> PaginationResult[SecurityRolePermission]:
        """
        Get all roles for a specific permission.

        Args:
            permission_id: The permission ID

        Returns:
            List of SecurityRolePermission instances
        """
        return await self.find_all(
            filters=[
                QueryFilter(
                    field_name="permission_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=permission_id,
                )
            ],
        )
