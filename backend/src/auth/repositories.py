from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Optional

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.auth.models import AuthRefreshToken, AuthUser, UserSetting
from src.constants import BRACKET_OPERATORS
from src.pagination import PaginationParams, PaginationResult
from src.repository import BaseRepository
from src.schemas import QueryFilter

if TYPE_CHECKING:
    from src.audit.context import AuditContext


class AuthUserRepository(BaseRepository[AuthUser]):
    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(AuthUser, session, audit_context=audit_context)

    async def get_by_email(self, email: str) -> Optional[AuthUser]:
        """
        Get user by email with role information loaded.

        Args:
            email: User's email address

        Returns:
            AuthUser instance with role relationship loaded, or None if not found
        """
        filters = [
            QueryFilter(
                field_name="email", operation=BRACKET_OPERATORS["[eq]"], value=email
            )
        ]

        return await self.find_one(filters=filters)

    async def update_password(self, user_id: int, hashed_password: bytes):
        """
        Update user's password.

        Args:
            user_id: User's ID
            hashed_password: Hashed password to set
        """
        await self.update_by_id(user_id, password=hashed_password)

    async def email_exists(self, email: str) -> bool:
        """
        Check if a user with the given email exists.

        Args:
            email: Email to check

        Returns:
            True if email exists, False otherwise
        """
        filters = [
            QueryFilter(
                field_name="email", operation=BRACKET_OPERATORS["[eq]"], value=email
            )
        ]

        return await self.exists(filters=filters)

    async def get_users_by_role(
        self, role_id: int, params: PaginationParams | None = None
    ) -> PaginationResult[AuthUser]:
        """
        Get all users with a specific role.

        Args:
            role_id: The role ID to filter by
            params: Pagination parameters

        Returns:
            List of AuthUser instances with the specified role
        """
        filters = [
            QueryFilter(
                field_name="role_id",
                operation=BRACKET_OPERATORS["[eq]"],
                value=role_id,
            )
        ]

        return await self.find_all(filters=filters, pagination=params)

    async def get_users_by_tenant(
        self, tenant_id: int, params: PaginationParams | None = None
    ) -> PaginationResult[AuthUser]:
        """
        Get all users belonging to a specific tenant.

        Args:
            tenant_id: The tenant ID to filter by
            params: Pagination parameters

        Returns:
            List of AuthUser instances belonging to the specified tenant
        """
        filters = [
            QueryFilter(
                field_name="tenant_id",
                operation=BRACKET_OPERATORS["[eq]"],
                value=tenant_id,
            )
        ]

        return await self.find_all(filters=filters, pagination=params)

    async def get_users_by_tenant_and_role(
        self, tenant_id: int, role_id: int, params: PaginationParams | None = None
    ) -> PaginationResult[AuthUser]:
        """
        Get all users with a specific role belonging to a specific tenant.

        Args:
            tenant_id: The tenant ID to filter by
            role_id: The role ID to filter by
            params: Pagination parameters

        Returns:
            List of AuthUser instances with the specified role and tenant
        """
        filters = [
            QueryFilter(
                field_name="tenant_id",
                operation=BRACKET_OPERATORS["[eq]"],
                value=tenant_id,
            ),
            QueryFilter(
                field_name="role_id",
                operation=BRACKET_OPERATORS["[eq]"],
                value=role_id,
            ),
        ]

        return await self.find_all(filters=filters, pagination=params)

    async def count_by_tenant(self, tenant_id: int) -> int:
        """Count non-deleted users in a tenant."""
        stmt = select(func.count()).where(
            AuthUser.tenant_id == tenant_id,
            AuthUser.deleted_at.is_(None),
        )
        result = await self._session.execute(stmt)
        return result.scalar_one()


class UserSettingRepository(BaseRepository[UserSetting]):
    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(UserSetting, session, audit_context=audit_context)

    async def get_by_user_id(self, user_id: int) -> Optional[UserSetting]:
        filters = [
            QueryFilter(
                field_name="user_id",
                operation=BRACKET_OPERATORS["[eq]"],
                value=user_id,
            )
        ]
        return await self.find_one(filters=filters)

    async def get_or_create_by_user_id(self, user_id: int) -> UserSetting:
        """Return the user's settings row, creating one with defaults if missing.

        Existing users from before the settings-at-registration change and
        users created via code paths that skipped settings creation will get
        a default row on first read. Callers can rely on this returning a
        populated ``UserSetting`` with ``primary_currency`` set.
        """
        existing = await self.get_by_user_id(user_id)
        if existing is not None:
            return existing
        return await self.create(user_id=user_id)

    async def hard_delete_by_user_id(self, user_id: int) -> int:
        """Hard-delete all settings for a user."""
        stmt = delete(UserSetting).where(UserSetting.user_id == user_id)
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]


class AuthRefreshTokenRepository(BaseRepository[AuthRefreshToken]):
    __audit_skip__ = True

    def __init__(
        self,
        session: AsyncSession,
        audit_context: "AuditContext | None" = None,
    ):
        super().__init__(AuthRefreshToken, session, audit_context=audit_context)

    async def get_by_token(self, refresh_token: str) -> Optional[AuthRefreshToken]:
        """
        Get refresh token by token value.

        Args:
            refresh_token: The refresh token value

        Returns:
            AuthRefreshToken instance or None if not found
        """
        return await self.find_one(
            [
                QueryFilter(
                    field_name="refresh_token",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=refresh_token,
                )
            ]
        )

    async def expire_token(self, token_uuid: str):
        """
        Expire a specific refresh token by setting expires_at to past.

        Args:
            token_uuid: The UUID of the token to expire
        """
        past_time = datetime.now(timezone.utc) - timedelta(seconds=1)
        token = await self.find_one(
            [
                QueryFilter(
                    field_name="uuid",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=token_uuid,
                )
            ]
        )
        if token:
            await self.update_by_id(token.id, expires_at=past_time)

    async def expire_all_user_tokens(self, user_id: int):
        """
        Expire all refresh tokens for a specific user.

        Args:
            user_id: The user's ID
        """
        tokens = await self.find_all(
            filters=[
                QueryFilter(
                    field_name="user_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=user_id,
                ),
                QueryFilter(
                    field_name="expires_at",
                    operation=BRACKET_OPERATORS["[ge]"],
                    value=datetime.now(timezone.utc),
                ),
            ],
            pagination=PaginationParams(page=-1),
        )

        await self.bulk_update(
            [
                {
                    "id": token.id,
                    "expires_at": datetime.now(timezone.utc) - timedelta(days=1),
                }
                for token in tokens.items
            ]
        )

    async def get_valid_tokens_for_user(self, user_id: int) -> list[AuthRefreshToken]:
        """
        Get all valid (non-expired) refresh tokens for a user.

        Args:
            user_id: The user ID

        Returns:
            List of valid AuthRefreshToken instances
        """
        result = await self.find_all(
            filters=[
                QueryFilter(
                    field_name="user_id",
                    operation=BRACKET_OPERATORS["[eq]"],
                    value=user_id,
                ),
                QueryFilter(
                    field_name="expires_at",
                    operation=BRACKET_OPERATORS["[ge]"],
                    value=datetime.now(timezone.utc),
                ),
            ],
            sort_by="created_at",
            sort_order="desc",
        )
        return result.items

    async def hard_delete_by_user_id(self, user_id: int) -> int:
        """Hard-delete all refresh tokens for a user."""
        stmt = delete(AuthRefreshToken).where(AuthRefreshToken.user_id == user_id)
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount  # type: ignore[attr-defined, no-any-return]
