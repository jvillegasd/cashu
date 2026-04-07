"""
Unit tests for auth service functions.
"""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from src.auth.exceptions import EmailTaken, InvalidCredentials
from src.auth.schemas import RefreshTokenOut, UserLoginIn, UserOut, UserUpdateIn
from src.auth.service import (
    authenticate_user,
    create_refresh_token,
    create_tenant_with_owner,
    create_user,
    expire_all_refresh_token_of_user,
    expire_refresh_token,
    get_refresh_token,
    get_user_by_email,
    get_user_by_id,
    send_request_password_reset_email,
    send_verification_email,
    send_welcome_email,
    update_password,
    update_user,
    verify_email,
)
from src.tenant.schemas import TenantWithUserCreateIn


class TestAuthService:
    """Test cases for auth service functions."""

    @pytest.mark.asyncio
    async def test_create_user_success(
        self,
        mock_uow,
        sample_user_create_in,
        sample_user_out,
    ):
        """Test successful user creation."""
        # Mock role
        mock_role = MagicMock()
        mock_role.id = 1
        mock_uow.security_roles.get_by_name.return_value = mock_role

        # Mock that email doesn't exist
        mock_uow.auth_users.email_exists.return_value = False

        # Mock user creation
        mock_uow.auth_users.create.return_value = sample_user_out

        with patch("src.auth.service.hash_password", return_value=b"hashed_password"):
            result = await create_user(sample_user_create_in, 1, mock_uow)

            assert result == sample_user_out
            mock_uow.auth_users.create.assert_called_once_with(
                fullname=sample_user_create_in.fullname,
                email=sample_user_create_in.email,
                password=b"hashed_password",
                role_id=1,
                tenant_id=1,
            )

    @pytest.mark.asyncio
    async def test_create_user_email_taken(
        self,
        mock_uow,
        sample_user_create_in,
    ):
        """Test user creation with existing email."""
        mock_uow.auth_users.email_exists.return_value = True

        with pytest.raises(EmailTaken):
            await create_user(sample_user_create_in, 1, mock_uow)

    @pytest.mark.asyncio
    async def test_create_user_integrity_error(
        self,
        mock_uow,
        sample_user_create_in,
    ):
        """Test user creation with database integrity error."""
        mock_uow.auth_users.email_exists.return_value = False
        mock_uow.auth_users.create.side_effect = IntegrityError("", "", "")

        with pytest.raises(IntegrityError):
            await create_user(sample_user_create_in, 1, mock_uow)

    @pytest.mark.asyncio
    async def test_create_user_integrity_error_unique_constraint(
        self,
        mock_uow,
        sample_user_create_in,
    ):
        """Test user creation with unique constraint violation."""
        mock_uow.auth_users.email_exists.return_value = False

        # Mock IntegrityError with unique constraint message
        integrity_error = IntegrityError("", "", "")
        integrity_error.orig = MagicMock()
        integrity_error.orig.__str__ = MagicMock(return_value="unique constraint")
        mock_uow.auth_users.create.side_effect = integrity_error

        with pytest.raises(EmailTaken):
            await create_user(sample_user_create_in, 1, mock_uow)

    @pytest.mark.asyncio
    async def test_get_user_by_id_success(
        self,
        mock_uow,
        sample_user_out,
    ):
        """Test successful get user by ID."""
        mock_user = MagicMock()
        mock_user.role_id = 1
        mock_uow.auth_users.get_by_id.return_value = mock_user
        mock_uow.security_role_permissions.get_permission_names_for_role.return_value = [
            "read_account",
            "create_account",
        ]

        with patch(
            "src.auth.service.UserOut.model_validate", return_value=sample_user_out
        ):
            result = await get_user_by_id(1, mock_uow)

            assert result == sample_user_out
            assert sample_user_out.permissions == ["read_account", "create_account"]
            mock_uow.auth_users.get_by_id.assert_called_once_with(1)
            mock_uow.security_role_permissions.get_permission_names_for_role.assert_called_once_with(
                1
            )

    @pytest.mark.asyncio
    async def test_get_user_by_email_exists(
        self,
        mock_uow,
        sample_user_out,
    ):
        """Test get user by email when user exists."""
        mock_user = MagicMock()
        mock_uow.auth_users.get_by_email.return_value = mock_user

        with patch(
            "src.auth.service.UserOut.model_validate", return_value=sample_user_out
        ):
            result = await get_user_by_email("test@example.com", mock_uow)

            assert result == sample_user_out
            mock_uow.auth_users.get_by_email.assert_called_once_with("test@example.com")

    @pytest.mark.asyncio
    async def test_get_user_by_email_not_exists(
        self,
        mock_uow,
    ):
        """Test get user by email when user doesn't exist."""
        mock_uow.auth_users.get_by_email.return_value = None

        result = await get_user_by_email("nonexistent@example.com", mock_uow)

        assert result is None

    @pytest.mark.asyncio
    async def test_create_refresh_token_success(
        self,
        mock_uow,
    ):
        """Test successful refresh token creation."""
        user_id = 1
        mock_tokens = []
        mock_uow.auth_refresh_tokens.get_valid_tokens_for_user.return_value = (
            mock_tokens
        )

        with (
            patch(
                "src.auth.service.secrets.token_urlsafe",
                return_value="new_token",
            ),
            patch("src.auth.service.uuid.uuid4", return_value=uuid4()),
            patch("src.auth.service.auth_settings.REFRESH_TOKEN_EXP", 3600),
        ):
            result = await create_refresh_token(user_id=user_id, uow=mock_uow)

            assert result == "new_token"
            mock_uow.auth_refresh_tokens.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_refresh_token_with_existing_token(
        self,
        mock_uow,
    ):
        """Test refresh token creation with existing token."""
        user_id = 1
        existing_token = "existing_token"
        mock_tokens = []
        mock_uow.auth_refresh_tokens.get_valid_tokens_for_user.return_value = (
            mock_tokens
        )

        with (
            patch("src.auth.service.uuid.uuid4", return_value=uuid4()),
            patch("src.auth.service.auth_settings.REFRESH_TOKEN_EXP", 3600),
        ):
            result = await create_refresh_token(
                user_id=user_id, refresh_token=existing_token, uow=mock_uow
            )

            assert result == existing_token
            mock_uow.auth_refresh_tokens.create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_refresh_token_max_sessions_limit(
        self,
        mock_uow,
    ):
        """Test refresh token creation with max sessions limit."""
        user_id = 1

        # Mock max active sessions
        mock_tokens = [MagicMock() for _ in range(5)]  # Assume max is 5
        mock_uow.auth_refresh_tokens.get_valid_tokens_for_user.return_value = (
            mock_tokens
        )

        with (
            patch(
                "src.auth.service.secrets.token_urlsafe",
                return_value="new_token",
            ),
            patch("src.auth.service.uuid.uuid4", return_value=uuid4()),
            patch("src.auth.service.auth_settings.REFRESH_TOKEN_EXP", 3600),
            patch("src.auth.service.auth_settings.MAX_ACTIVE_SESSIONS_PER_USER", 5),
        ):
            result = await create_refresh_token(user_id=user_id, uow=mock_uow)

            assert result == "new_token"
            # Should expire the oldest token
            mock_uow.auth_refresh_tokens.expire_token.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_refresh_token_success(
        self,
        mock_uow,
        sample_auth_refresh_token,
    ):
        """Test successful get refresh token."""
        mock_uow.auth_refresh_tokens.get_by_token.return_value = (
            sample_auth_refresh_token
        )

        with patch(
            "src.auth.service.RefreshTokenOut.model_validate",
            return_value=RefreshTokenOut(
                uuid=sample_auth_refresh_token.uuid,
                refresh_token=sample_auth_refresh_token.refresh_token,
                expires_at=sample_auth_refresh_token.expires_at,
                user_id=sample_auth_refresh_token.user_id,
            ),
        ):
            result = await get_refresh_token("valid_token", mock_uow)

            assert isinstance(result, RefreshTokenOut)
            mock_uow.auth_refresh_tokens.get_by_token.assert_called_once_with(
                "valid_token"
            )

    @pytest.mark.asyncio
    async def test_get_refresh_token_not_found(
        self,
        mock_uow,
    ):
        """Test get refresh token when token doesn't exist."""
        mock_uow.auth_refresh_tokens.get_by_token.return_value = None

        with pytest.raises(InvalidCredentials):
            await get_refresh_token("invalid_token", mock_uow)

    @pytest.mark.asyncio
    async def test_expire_refresh_token(
        self,
        mock_uow,
    ):
        """Test expire refresh token."""
        token_uuid = uuid4()

        await expire_refresh_token(token_uuid, mock_uow)

        mock_uow.auth_refresh_tokens.expire_token.assert_called_once_with(
            str(token_uuid)
        )

    @pytest.mark.asyncio
    async def test_expire_all_refresh_token_of_user(
        self,
        mock_uow,
    ):
        """Test expire all refresh tokens of user."""
        user_id = 1

        await expire_all_refresh_token_of_user(user_id, mock_uow)

        mock_uow.auth_refresh_tokens.expire_all_user_tokens.assert_called_once_with(
            user_id
        )

    @pytest.mark.asyncio
    async def test_authenticate_user_success(
        self,
        mock_uow,
        sample_user_out,
        sample_auth_user,
    ):
        """Test successful user authentication."""
        mock_uow.auth_users.get_by_email.return_value = sample_auth_user

        login_data = UserLoginIn(email="test@example.com", password="SecurePass123!")

        with patch(
            "src.auth.service.UserOut.model_validate", return_value=sample_user_out
        ):
            result = await authenticate_user(login_data, mock_uow)

            assert result == sample_user_out
            mock_uow.auth_users.get_by_email.assert_called_once_with("test@example.com")
            sample_auth_user.check_password.assert_called_once_with("SecurePass123!")

    @pytest.mark.asyncio
    async def test_authenticate_user_not_found(
        self,
        mock_uow,
    ):
        """Test user authentication with non-existing user."""
        mock_uow.auth_users.get_by_email.return_value = None

        login_data = UserLoginIn(
            email="nonexistent@example.com", password="SecurePass123!"
        )

        with pytest.raises(InvalidCredentials):
            await authenticate_user(login_data, mock_uow)

    @pytest.mark.asyncio
    async def test_authenticate_user_invalid_password(
        self,
        mock_uow,
        sample_auth_user,
    ):
        """Test user authentication with invalid password."""
        mock_uow.auth_users.get_by_email.return_value = sample_auth_user
        sample_auth_user.check_password.return_value = False

        login_data = UserLoginIn(email="test@example.com", password="WrongPassword123!")

        with pytest.raises(InvalidCredentials):
            await authenticate_user(login_data, mock_uow)

    @pytest.mark.asyncio
    async def test_update_user_success(
        self,
        mock_uow,
        sample_user_out,
    ):
        """Test successful user update."""
        user_id = 1
        update_data = UserUpdateIn(fullname="Updated Name")
        mock_updated_user = MagicMock()
        mock_uow.auth_users.update_by_id.return_value = mock_updated_user

        with patch(
            "src.auth.service.UserOut.model_validate", return_value=sample_user_out
        ):
            result = await update_user(user_id, update_data, mock_uow)

            assert result == sample_user_out
            mock_uow.auth_users.update_by_id.assert_called_once_with(
                user_id, fullname="Updated Name"
            )

    @pytest.mark.asyncio
    async def test_update_password_success(
        self,
        mock_uow,
    ):
        """Test successful password update."""
        user_id = 1
        new_password = "NewSecurePass123!"

        with (
            patch(
                "src.auth.service.hash_password", return_value=b"new_hashed_password"
            ),
            patch("src.auth.service.expire_all_refresh_token_of_user"),
        ):
            await update_password(user_id, new_password, mock_uow)

            mock_uow.auth_users.update_password.assert_called_once_with(
                user_id, b"new_hashed_password"
            )


class TestAuthServiceEmailFunctions:
    """Test cases for auth service email functions."""

    @pytest.mark.asyncio
    async def test_send_welcome_email(
        self,
        sample_user_create_in,
    ):
        """Test send welcome email."""
        with (
            patch("src.auth.service.templates.get_template") as mock_template,
            patch("src.auth.service.settings.TITLE", "Test App"),
            patch("src.auth.service.settings.RESEND_SENDER_EMAIL", "noreply@test.com"),
            patch("src.auth.service.send_email") as mock_send_email,
        ):
            mock_template_instance = MagicMock()
            mock_template_instance.render.return_value = "<html>Welcome!</html>"
            mock_template.return_value = mock_template_instance

            await send_welcome_email(
                sample_user_create_in.fullname, sample_user_create_in.email
            )

            mock_template.assert_called_once_with("welcome_email.html")
            mock_template_instance.render.assert_called_once_with(
                user_fullname=sample_user_create_in.fullname,
                site_name="Test App",
            )
            mock_send_email.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_request_password_reset_email(
        self,
        sample_user_out,
    ):
        """Test send password reset request email."""
        reset_token = "reset_token_123"

        with (
            patch("src.auth.service.templates.get_template") as mock_template,
            patch("src.auth.service.settings.TITLE", "Test App"),
            patch("src.auth.service.settings.SITE_DOMAIN", "https://test.com"),
            patch("src.auth.service.settings.RESEND_SENDER_EMAIL", "noreply@test.com"),
            patch("src.auth.service.send_email") as mock_send_email,
        ):
            mock_template_instance = MagicMock()
            mock_template_instance.render.return_value = "<html>Reset password!</html>"
            mock_template.return_value = mock_template_instance

            await send_request_password_reset_email(sample_user_out, reset_token)

            mock_template.assert_called_once_with("request_password_reset.html")
            mock_template_instance.render.assert_called_once_with(
                user_fullname=sample_user_out.fullname,
                reset_link="https://test.com/users/password-reset/confirm?token=reset_token_123",
                site_name="Test App",
            )
            mock_send_email.assert_called_once()


class TestAuthServiceEdgeCases:
    """Test cases for auth service edge cases."""

    @pytest.mark.asyncio
    async def test_create_user_without_role(
        self,
        mock_uow,
        sample_user_create_in,
        sample_user_out,
    ):
        """Test user creation when no default role exists."""
        # Mock no role found
        mock_uow.security_roles.get_by_name.return_value = None

        # Mock that email doesn't exist
        mock_uow.auth_users.email_exists.return_value = False

        # Mock user creation
        mock_uow.auth_users.create.return_value = sample_user_out

        with patch("src.auth.service.hash_password", return_value=b"hashed_password"):
            result = await create_user(sample_user_create_in, 1, mock_uow)

            assert result == sample_user_out
            mock_uow.auth_users.create.assert_called_once_with(
                fullname=sample_user_create_in.fullname,
                email=sample_user_create_in.email,
                password=b"hashed_password",
                role_id=None,  # Should be None when no role found
                tenant_id=1,
            )

    @pytest.mark.asyncio
    async def test_update_user_with_no_changes(
        self,
        mock_uow,
        sample_user_out,
    ):
        """Test user update with no changes."""
        user_id = 1
        update_data = UserUpdateIn()  # No fields set
        mock_updated_user = MagicMock()
        mock_uow.auth_users.update_by_id.return_value = mock_updated_user

        with patch(
            "src.auth.service.UserOut.model_validate", return_value=sample_user_out
        ):
            result = await update_user(user_id, update_data, mock_uow)

            assert result == sample_user_out
            # Should call update with empty dict since no fields are set
            mock_uow.auth_users.update_by_id.assert_called_once_with(user_id)

    @pytest.mark.asyncio
    async def test_create_refresh_token_with_custom_expiration(
        self,
        mock_uow,
    ):
        """Test refresh token creation with custom expiration."""
        user_id = 1
        mock_tokens = []
        mock_uow.auth_refresh_tokens.get_valid_tokens_for_user.return_value = (
            mock_tokens
        )

        with (
            patch(
                "src.auth.service.secrets.token_urlsafe",
                return_value="new_token",
            ),
            patch("src.auth.service.uuid.uuid4", return_value=uuid4()),
            patch("src.auth.service.auth_settings.REFRESH_TOKEN_EXP", 7200),
        ):  # 2 hours
            result = await create_refresh_token(user_id=user_id, uow=mock_uow)

            assert result == "new_token"
            # Verify the expiration time is set correctly
            call_args = mock_uow.auth_refresh_tokens.create.call_args
            expires_at = call_args[1]["expires_at"]
            assert isinstance(expires_at, datetime)
            assert expires_at > datetime.now(timezone.utc)

    @pytest.mark.asyncio
    async def test_create_tenant_with_owner_success(self, mock_uow):
        """Test successful tenant and user creation."""
        tenant_user_data = TenantWithUserCreateIn(
            tenant={"name": "Test Tenant"},
            user_fullname="John Doe",
            user_email="john@test.com",
            user_password="SecurePass123!",
        )

        # Mock that email doesn't exist
        mock_uow.auth_users.email_exists.return_value = False
        with patch("src.auth.service.hash_password", return_value=b"hashed_password"):
            # Mock the tenant owner role
            mock_role = MagicMock()
            mock_role.id = 3  # tenant_owner role
            mock_role.name = "Tenant Owner"
            mock_role.detailed_name = "Tenant Owner"
            mock_uow.security_roles.get_by_name.return_value = mock_role

            # Mock tenant name_exists check (no existing tenant)
            mock_uow.tenants.name_exists.return_value = False

            # Mock tenant creation
            mock_tenant = MagicMock()
            mock_tenant.id = 1
            mock_tenant.name = "Test Tenant"
            mock_tenant.created_at = "2024-01-01T00:00:00Z"
            mock_tenant.updated_at = None
            mock_uow.tenants.create = AsyncMock(return_value=mock_tenant)

            # Mock user creation
            mock_user = MagicMock()
            mock_user.id = 1
            mock_user.email = "john@test.com"
            mock_user.fullname = "John Doe"
            mock_user.role = mock_role
            mock_uow.auth_users.create = AsyncMock(return_value=mock_user)

            result = await create_tenant_with_owner(tenant_user_data, mock_uow)

            assert result.tenant.name == "Test Tenant"
            assert result.user_id == 1
            assert result.user_email == "john@test.com"

            # Verify tenant was created first
            mock_uow.tenants.create.assert_called_once_with(name="Test Tenant")

            # Verify user was created with tenant owner role
            mock_uow.auth_users.create.assert_called_once_with(
                fullname="John Doe",
                email="john@test.com",
                password=b"hashed_password",
                role_id=3,
                tenant_id=1,
            )

    @pytest.mark.asyncio
    async def test_create_tenant_with_owner_email_taken(self, mock_uow):
        """Test tenant creation with existing user email."""
        tenant_user_data = TenantWithUserCreateIn(
            tenant={"name": "Test Tenant"},
            user_fullname="John Doe",
            user_email="existing@test.com",
            user_password="SecurePass123!",
        )

        # Mock that tenant name doesn't exist
        mock_uow.tenants.name_exists.return_value = False

        with patch(
            "src.auth.service.get_user_by_email",
            return_value=UserOut(
                id=1, fullname="test", email="existing@test.com", tenant_id=1
            ),
        ):
            with pytest.raises(EmailTaken):
                await create_tenant_with_owner(tenant_user_data, mock_uow)

    @pytest.mark.asyncio
    async def test_create_tenant_with_owner_name_taken(self, mock_uow):
        """Test tenant creation with existing tenant name."""
        from src.tenant.exceptions import TenantNameTaken

        tenant_user_data = TenantWithUserCreateIn(
            tenant={"name": "Existing Tenant"},
            user_fullname="John Doe",
            user_email="john@test.com",
            user_password="SecurePass123!",
        )

        # Mock that email doesn't exist
        mock_uow.auth_users.email_exists.return_value = False

        # Mock that tenant name exists
        mock_uow.tenants.name_exists.return_value = True

        with pytest.raises(TenantNameTaken):
            await create_tenant_with_owner(tenant_user_data, mock_uow)


class TestVerifyEmail:
    """Test cases for email verification service functions."""

    @pytest.mark.asyncio
    async def test_verify_email_success(self, mock_uow):
        """Test successful email verification."""
        mock_user = MagicMock()
        mock_user.email_verified_at = None
        mock_uow.auth_users.get_by_id.return_value = mock_user

        mock_updated_user = MagicMock()
        mock_updated_user.email_verified_at = datetime.now(timezone.utc)
        mock_uow.auth_users.update_by_id.return_value = mock_updated_user

        with patch(
            "src.auth.service.UserOut.model_validate",
            return_value=UserOut(
                id=1,
                fullname="John Doe",
                email="john@test.com",
                tenant_id=1,
                email_verified_at=mock_updated_user.email_verified_at,
            ),
        ):
            result = await verify_email(1, mock_uow)

            assert result.email_verified_at is not None
            mock_uow.auth_users.update_by_id.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_email_already_verified(self, mock_uow):
        """Test that verifying an already-verified user is idempotent."""
        verified_at = datetime.now(timezone.utc)
        mock_user = MagicMock()
        mock_user.email_verified_at = verified_at
        mock_uow.auth_users.get_by_id.return_value = mock_user

        with patch(
            "src.auth.service.UserOut.model_validate",
            return_value=UserOut(
                id=1,
                fullname="John Doe",
                email="john@test.com",
                tenant_id=1,
                email_verified_at=verified_at,
            ),
        ):
            result = await verify_email(1, mock_uow)

            assert result.email_verified_at == verified_at
            mock_uow.auth_users.update_by_id.assert_not_called()

    @pytest.mark.asyncio
    async def test_verify_email_user_not_found(self, mock_uow):
        """Test email verification with non-existing user."""
        mock_uow.auth_users.get_by_id.return_value = None

        with pytest.raises(InvalidCredentials):
            await verify_email(999, mock_uow)

    @pytest.mark.asyncio
    async def test_send_verification_email(self, sample_user_out):
        """Test sending verification email."""
        verification_token = "test_verification_token"

        with (
            patch("src.auth.service.templates.get_template") as mock_template,
            patch("src.auth.service.settings.TITLE", "Test App"),
            patch("src.auth.service.settings.SITE_DOMAIN", "https://test.com"),
            patch("src.auth.service.settings.RESEND_SENDER_EMAIL", "noreply@test.com"),
            patch("src.auth.service.send_email") as mock_send_email,
        ):
            mock_template_instance = MagicMock()
            mock_template_instance.render.return_value = "<html>Verify!</html>"
            mock_template.return_value = mock_template_instance

            await send_verification_email(sample_user_out, verification_token)

            mock_template.assert_called_once_with("verify_email.html")
            mock_template_instance.render.assert_called_once_with(
                user_fullname=sample_user_out.fullname,
                verify_link="https://test.com/verify-email?token=test_verification_token",
                site_name="Test App",
            )
            mock_send_email.assert_called_once()
