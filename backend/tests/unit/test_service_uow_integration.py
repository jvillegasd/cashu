"""
Tests to verify service functions work with UnitOfWork dependency injection.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from src.auth.schemas import UserCreateIn, UserLoginIn, UserUpdateIn
from src.auth.service import (
    authenticate_user,
    create_refresh_token,
    create_user,
    expire_all_refresh_token_of_user,
    expire_refresh_token,
    get_refresh_token,
    get_user_by_email,
    get_user_by_id,
    update_password,
    update_user,
)
from src.dependencies import get_unit_of_work
from src.security.service import get_role_by_id, get_role_by_name
from src.unit_of_work import UnitOfWork


class TestServiceUnitOfWorkIntegration:
    """Test cases for service functions with UnitOfWork integration."""

    @pytest.mark.asyncio
    async def test_create_user_with_uow(self):
        """Test that create_user works with UnitOfWork dependency."""
        # Mock UnitOfWork
        mock_uow = AsyncMock(spec=UnitOfWork)

        # Mock repository attributes that are now initialized directly
        mock_uow.security_roles = AsyncMock()
        mock_uow.auth_users = AsyncMock()

        mock_role = MagicMock()
        mock_role.id = 1
        mock_role.name = "user"
        mock_role.detailed_name = "Regular User"
        mock_role.description = "Regular user role"
        mock_uow.security_roles.get_by_name = AsyncMock(return_value=mock_role)
        mock_uow.auth_users.email_exists = AsyncMock(return_value=False)

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.fullname = "John Doe"
        mock_user.email = "john@example.com"
        mock_user.role = mock_role
        mock_uow.auth_users.create = AsyncMock(return_value=mock_user)

        # Mock user_settings for settings creation at registration
        mock_uow.user_settings = AsyncMock()
        mock_uow.user_settings.create = AsyncMock(return_value=MagicMock())
        mock_uow.budget_books = AsyncMock()
        mock_uow.budget_books.get_active_by_user_id = AsyncMock(return_value=None)
        mock_uow.budget_books.create_default_for_user_id = AsyncMock(
            return_value=MagicMock()
        )

        # Test function
        user_data = UserCreateIn(
            fullname="John Doe", email="john@example.com", password="Password123!"
        )

        result = await create_user(user_data, 1, mock_uow)

        # Verify calls
        mock_uow.security_roles.get_by_name.assert_called_once_with(role_name="user")
        mock_uow.auth_users.email_exists.assert_called_once_with("john@example.com")
        mock_uow.auth_users.create.assert_called_once()
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_user_by_id_with_uow(self):
        """Test that get_user_by_id works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_users = AsyncMock()
        mock_uow.security_role_permissions = AsyncMock()
        mock_uow.security_role_permissions.get_permission_names_for_role = AsyncMock(
            return_value=["read_account"]
        )

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.fullname = "John Doe"
        mock_user.email = "john@example.com"
        mock_user.role_id = 2
        # Create a mock role with required attributes
        mock_role = MagicMock()
        mock_role.name = "user"
        mock_role.detailed_name = "Regular User"
        mock_role.description = "Regular user role"
        mock_user.role = mock_role
        mock_uow.auth_users.get_by_id = AsyncMock(return_value=mock_user)

        result = await get_user_by_id(1, mock_uow)

        mock_uow.auth_users.get_by_id.assert_called_once_with(1)
        mock_uow.security_role_permissions.get_permission_names_for_role.assert_called_once_with(
            2
        )
        assert result is not None
        assert result.permissions == ["read_account"]

    @pytest.mark.asyncio
    async def test_authenticate_user_with_uow(self):
        """Test that authenticate_user works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_users = AsyncMock()

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.fullname = "John Doe"
        mock_user.email = "john@example.com"
        mock_user.check_password.return_value = True
        # Create a mock role with required attributes
        mock_role = MagicMock()
        mock_role.name = "user"
        mock_role.detailed_name = "Regular User"
        mock_role.description = "Regular user role"
        mock_user.role = mock_role
        mock_uow.auth_users.get_by_email = AsyncMock(return_value=mock_user)

        auth_data = UserLoginIn(email="john@example.com", password="password123")
        result = await authenticate_user(auth_data, mock_uow)

        mock_uow.auth_users.get_by_email.assert_called_once_with("john@example.com")
        assert result is not None

    @pytest.mark.asyncio
    async def test_create_refresh_token_with_uow(self):
        """Test that create_refresh_token works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_refresh_tokens = AsyncMock()
        mock_uow.auth_refresh_tokens.get_valid_tokens_for_user = AsyncMock(
            return_value=[]
        )
        mock_uow.auth_refresh_tokens.create = AsyncMock(return_value=MagicMock())

        result = await create_refresh_token(user_id=1, uow=mock_uow)

        mock_uow.auth_refresh_tokens.get_valid_tokens_for_user.assert_called_once_with(
            1
        )
        mock_uow.auth_refresh_tokens.create.assert_called_once()
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_role_by_id_with_uow(self):
        """Test that get_role_by_id works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.security_roles = AsyncMock()

        mock_role = MagicMock()
        mock_role.id = 1
        mock_role.name = "admin"
        mock_role.detailed_name = "Administrator"
        mock_role.description = "Administrator role"
        mock_uow.security_roles.get_by_id = AsyncMock(return_value=mock_role)

        result = await get_role_by_id(1, mock_uow)

        mock_uow.security_roles.get_by_id.assert_called_once_with(1)
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_role_by_name_with_uow(self):
        """Test that get_role_by_name works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.security_roles = AsyncMock()

        mock_role = MagicMock()
        mock_role.id = 1
        mock_role.name = "admin"
        mock_role.detailed_name = "Administrator"
        mock_role.description = "Administrator role"
        mock_uow.security_roles.get_by_name = AsyncMock(return_value=mock_role)

        result = await get_role_by_name("admin", mock_uow)

        mock_uow.security_roles.get_by_name.assert_called_once_with("admin")
        assert result is not None

    @pytest.mark.asyncio
    async def test_update_user_with_uow(self):
        """Test that update_user works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_users = AsyncMock()

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.fullname = "Jane Doe"
        mock_user.email = "jane@example.com"
        # Create a mock role with required attributes
        mock_role = MagicMock()
        mock_role.name = "user"
        mock_role.detailed_name = "Regular User"
        mock_role.description = "Regular user role"
        mock_user.role = mock_role
        mock_uow.auth_users.update_by_id = AsyncMock(return_value=mock_user)

        user_data = UserUpdateIn(fullname="Jane Doe")
        result = await update_user(1, user_data, mock_uow)

        mock_uow.auth_users.update_by_id.assert_called_once_with(1, fullname="Jane Doe")
        assert result is not None

    @pytest.mark.asyncio
    async def test_update_password_with_uow(self):
        """Test that update_password works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_users = AsyncMock()
        mock_uow.auth_refresh_tokens = AsyncMock()

        mock_uow.auth_users.update_password = AsyncMock(return_value=None)
        mock_uow.auth_refresh_tokens.expire_all_user_tokens = AsyncMock(
            return_value=None
        )

        await update_password(1, "newpassword123", mock_uow)

        mock_uow.auth_users.update_password.assert_called_once()
        mock_uow.auth_refresh_tokens.expire_all_user_tokens.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_expire_refresh_token_with_uow(self):
        """Test that expire_refresh_token works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_refresh_tokens = AsyncMock()
        mock_uow.auth_refresh_tokens.expire_token = AsyncMock(return_value=None)

        await expire_refresh_token("token-uuid", mock_uow)

        mock_uow.auth_refresh_tokens.expire_token.assert_called_once_with("token-uuid")

    @pytest.mark.asyncio
    async def test_expire_all_refresh_tokens_with_uow(self):
        """Test that expire_all_refresh_token_of_user works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_refresh_tokens = AsyncMock()
        mock_uow.auth_refresh_tokens.expire_all_user_tokens = AsyncMock(
            return_value=None
        )

        await expire_all_refresh_token_of_user(1, mock_uow)

        mock_uow.auth_refresh_tokens.expire_all_user_tokens.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_get_refresh_token_with_uow(self):
        """Test that get_refresh_token works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_refresh_tokens = AsyncMock()

        mock_token = MagicMock()
        mock_token.uuid = uuid4()
        mock_token.refresh_token = "refresh-token"
        mock_token.expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        mock_token.user_id = 1
        mock_uow.auth_refresh_tokens.get_by_token = AsyncMock(return_value=mock_token)

        result = await get_refresh_token("refresh-token", mock_uow)

        mock_uow.auth_refresh_tokens.get_by_token.assert_called_once_with(
            "refresh-token"
        )
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_user_by_email_with_uow(self):
        """Test that get_user_by_email works with UnitOfWork dependency."""
        mock_uow = AsyncMock(spec=UnitOfWork)
        mock_uow.auth_users = AsyncMock()

        mock_user = MagicMock()
        mock_user.id = 1
        mock_user.fullname = "John Doe"
        mock_user.email = "john@example.com"
        # Create a mock role with required attributes
        mock_role = MagicMock()
        mock_role.name = "user"
        mock_role.detailed_name = "Regular User"
        mock_role.description = "Regular user role"
        mock_user.role = mock_role
        mock_uow.auth_users.get_by_email = AsyncMock(return_value=mock_user)

        result = await get_user_by_email("john@example.com", mock_uow)

        mock_uow.auth_users.get_by_email.assert_called_once_with("john@example.com")
        assert result is not None


class TestUnitOfWorkDependency:
    """Test cases for UnitOfWork dependency injection."""

    @pytest.mark.asyncio
    async def test_get_unit_of_work_dependency(self):
        """Test that get_unit_of_work dependency works correctly."""
        # get_unit_of_work no longer uses tenant context (it's for non-tenantable endpoints)
        # This test verifies the dependency function can be called
        # In a real scenario, this would be called by FastAPI
        async for uow in get_unit_of_work():
            assert isinstance(uow, UnitOfWork)
            assert uow.session is not None
            break  # We only need to test the first yield
