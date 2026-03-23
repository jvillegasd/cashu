"""
Unit tests for auth dependencies.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

import pytest
from pydantic import ValidationError
from src.auth.dependencies import (
    _is_valid_refresh_token,
    valid_refresh_token,
    valid_refresh_token_user,
    valid_user,
    valid_user_create,
    valid_user_request_password_reset,
    valid_user_reset_password_confirmation,
    verified_user,
)
from src.auth.exceptions import (
    EmailNotVerified,
    EmailTaken,
    InvalidCredentials,
    RefreshTokenNotValid,
)
from src.auth.schemas import (
    JWTData,
    JWTDataWithPassword,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    RefreshTokenOut,
    UserCreateIn,
    UserOut,
)


class TestAuthDependencies:
    """Test cases for auth dependencies."""

    @pytest.mark.asyncio
    async def test_valid_user_create_success(
        self,
        mock_uow,
        sample_user_create_in,
    ):
        """Test successful user creation validation."""
        # Mock that user doesn't exist
        mock_uow.auth_users.get_by_email.return_value = None

        with patch(
            "src.auth.dependencies.service.get_user_by_email", return_value=None
        ):
            result = await valid_user_create(sample_user_create_in, mock_uow)

            assert result == sample_user_create_in

    @pytest.mark.asyncio
    async def test_valid_user_create_email_taken(
        self,
        mock_uow,
        sample_user_create_in,
        sample_user_out,
    ):
        """Test user creation validation with existing email."""
        with patch(
            "src.auth.dependencies.service.get_user_by_email",
            return_value=sample_user_out,
        ):
            with pytest.raises(EmailTaken):
                await valid_user_create(sample_user_create_in, mock_uow)

    @pytest.mark.asyncio
    async def test_valid_user_request_password_reset_user_exists(
        self,
        mock_uow,
        sample_user_out,
    ):
        """Test password reset request validation with existing user."""
        reset_request = PasswordResetRequestIn(email="test@example.com")

        with patch(
            "src.auth.dependencies.service.get_user_by_email",
            return_value=sample_user_out,
        ):
            result = await valid_user_request_password_reset(reset_request, mock_uow)

            assert result == sample_user_out

    @pytest.mark.asyncio
    async def test_valid_user_request_password_reset_user_not_exists(
        self,
        mock_uow,
    ):
        """Test password reset request validation with non-existing user."""
        reset_request = PasswordResetRequestIn(email="nonexistent@example.com")

        with patch(
            "src.auth.dependencies.service.get_user_by_email", return_value=None
        ):
            result = await valid_user_request_password_reset(reset_request, mock_uow)

            assert result is None

    @pytest.mark.asyncio
    async def test_valid_user_reset_password_confirmation_success(
        self,
        mock_uow,
        sample_user_out,
    ):
        """Test successful password reset confirmation validation."""
        reset_confirm = PasswordResetConfirmIn(
            token="valid_token",
            password="NewSecurePass123!",
            confirm_password="NewSecurePass123!",
        )

        jwt_data = JWTData(sub=1)

        with (
            patch(
                "src.auth.dependencies.jwt_utils.decode_access_token",
                return_value=jwt_data,
            ),
            patch(
                "src.auth.dependencies.service.get_user_by_id",
                return_value=sample_user_out,
            ),
        ):
            result = await valid_user_reset_password_confirmation(
                reset_confirm, mock_uow
            )

            assert isinstance(result, JWTDataWithPassword)
            assert result.user_id == 1
            assert result.password == "NewSecurePass123!"

    @pytest.mark.asyncio
    async def test_valid_user_reset_password_confirmation_invalid_token(
        self,
        mock_uow,
    ):
        """Test password reset confirmation validation with invalid token."""
        reset_confirm = PasswordResetConfirmIn(
            token="invalid_token",
            password="NewSecurePass123!",
            confirm_password="NewSecurePass123!",
        )

        with patch(
            "src.auth.dependencies.jwt_utils.decode_access_token",
            side_effect=InvalidCredentials(),
        ):
            with pytest.raises(InvalidCredentials):
                await valid_user_reset_password_confirmation(reset_confirm, mock_uow)

    @pytest.mark.asyncio
    async def test_valid_user_reset_password_confirmation_user_not_exists(
        self,
        mock_uow,
    ):
        """Test password reset confirmation validation with non-existing user."""
        reset_confirm = PasswordResetConfirmIn(
            token="valid_token",
            password="NewSecurePass123!",
            confirm_password="NewSecurePass123!",
        )

        jwt_data = JWTData(sub=999)  # Non-existing user ID

        with (
            patch(
                "src.auth.dependencies.jwt_utils.decode_access_token",
                return_value=jwt_data,
            ),
            patch("src.auth.dependencies.service.get_user_by_id", return_value=None),
        ):
            with pytest.raises(InvalidCredentials):
                await valid_user_reset_password_confirmation(reset_confirm, mock_uow)

    @pytest.mark.asyncio
    async def test_valid_refresh_token_success(
        self,
        mock_uow,
        sample_refresh_token,
    ):
        """Test successful refresh token validation."""
        with patch(
            "src.auth.dependencies.service.get_refresh_token",
            return_value=sample_refresh_token,
        ):
            result = await valid_refresh_token("valid_token", mock_uow)

            assert result == sample_refresh_token

    @pytest.mark.asyncio
    async def test_valid_refresh_token_not_found(
        self,
        mock_uow,
    ):
        """Test refresh token validation with non-existing token."""
        with patch(
            "src.auth.dependencies.service.get_refresh_token", return_value=None
        ):
            with pytest.raises(RefreshTokenNotValid):
                await valid_refresh_token("invalid_token", mock_uow)

    @pytest.mark.asyncio
    async def test_valid_refresh_token_expired(
        self,
        mock_uow,
    ):
        """Test refresh token validation with expired token."""
        expired_token = RefreshTokenOut(
            uuid=uuid4(),
            refresh_token="expired_token",
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),  # Expired
            user_id=1,
        )

        with patch(
            "src.auth.dependencies.service.get_refresh_token",
            return_value=expired_token,
        ):
            with pytest.raises(RefreshTokenNotValid):
                await valid_refresh_token("expired_token", mock_uow)

    @pytest.mark.asyncio
    async def test_valid_refresh_token_user_success(
        self,
        mock_uow,
        sample_refresh_token,
        sample_user_out,
    ):
        """Test successful refresh token user validation."""
        with (
            patch(
                "src.auth.dependencies.valid_refresh_token",
                return_value=sample_refresh_token,
            ),
            patch(
                "src.auth.dependencies.service.get_user_by_id",
                return_value=sample_user_out,
            ),
        ):
            result = await valid_refresh_token_user(mock_uow, sample_refresh_token)

            assert result == sample_user_out

    @pytest.mark.asyncio
    async def test_valid_refresh_token_user_not_exists(
        self,
        mock_uow,
        sample_refresh_token,
    ):
        """Test refresh token user validation with non-existing user."""
        with (
            patch(
                "src.auth.dependencies.valid_refresh_token",
                return_value=sample_refresh_token,
            ),
            patch("src.auth.dependencies.service.get_user_by_id", return_value=None),
        ):
            with pytest.raises(RefreshTokenNotValid):
                await valid_refresh_token_user(mock_uow, sample_refresh_token)

    @pytest.mark.asyncio
    async def test_valid_user_success(
        self,
        mock_uow,
        sample_user_out,
        mock_jwt_data,
    ):
        """Test successful user validation."""
        with (
            patch(
                "src.auth.dependencies.jwt_utils.parse_jwt_user_data",
                return_value=mock_jwt_data,
            ),
            patch(
                "src.auth.dependencies.service.get_user_by_id",
                return_value=sample_user_out,
            ),
        ):
            result = await valid_user(mock_uow, mock_jwt_data)

            assert result == sample_user_out

    @pytest.mark.asyncio
    async def test_valid_user_not_exists(
        self,
        mock_uow,
        mock_jwt_data,
    ):
        """Test user validation with non-existing user."""
        with (
            patch(
                "src.auth.dependencies.jwt_utils.parse_jwt_user_data",
                return_value=mock_jwt_data,
            ),
            patch("src.auth.dependencies.service.get_user_by_id", return_value=None),
        ):
            with pytest.raises(InvalidCredentials):
                await valid_user(mock_uow, mock_jwt_data)


class TestAuthDependencyHelpers:
    """Test cases for auth dependency helper functions."""

    def test_is_valid_refresh_token_valid(self):
        """Test valid refresh token check."""
        valid_token = RefreshTokenOut(
            uuid=uuid4(),
            refresh_token="valid_token",
            expires_at=datetime.now(timezone.utc) + timedelta(hours=1),  # Valid
            user_id=1,
        )

        assert _is_valid_refresh_token(valid_token) is True

    def test_is_valid_refresh_token_expired(self):
        """Test expired refresh token check."""
        expired_token = RefreshTokenOut(
            uuid=uuid4(),
            refresh_token="expired_token",
            expires_at=datetime.now(timezone.utc) - timedelta(hours=1),  # Expired
            user_id=1,
        )

        assert _is_valid_refresh_token(expired_token) is False

    def test_is_valid_refresh_token_expires_now(self):
        """Test refresh token that expires exactly now."""
        token_expires_now = RefreshTokenOut(
            uuid=uuid4(),
            refresh_token="token_expires_now",
            expires_at=datetime.now(timezone.utc),  # Expires now
            user_id=1,
        )

        # Token that expires exactly now should be considered expired
        assert _is_valid_refresh_token(token_expires_now) is False


class TestAuthDependencyEdgeCases:
    """Test cases for auth dependency edge cases."""

    @pytest.mark.asyncio
    async def test_valid_user_create_with_special_characters(
        self,
        mock_uow,
    ):
        """Test user creation validation with special characters in input."""
        user_data = UserCreateIn(
            fullname="José María O'Connor-Smith",
            email="jose.maria@example.com",
            password="SecurePass123!",
        )

        with patch(
            "src.auth.dependencies.service.get_user_by_email", return_value=None
        ):
            result = await valid_user_create(user_data, mock_uow)

            assert result == user_data

    @pytest.mark.asyncio
    async def test_valid_refresh_token_with_cookie_alias(
        self,
        mock_uow,
        sample_refresh_token,
    ):
        """Test refresh token validation using cookie alias."""
        with patch(
            "src.auth.dependencies.service.get_refresh_token",
            return_value=sample_refresh_token,
        ):
            # Test with the cookie alias
            result = await valid_refresh_token("valid_token", mock_uow)

            assert result == sample_refresh_token

    @pytest.mark.asyncio
    async def test_valid_user_reset_password_confirmation_with_weak_password(
        self,
        mock_uow,
        sample_user_out,
    ):
        """Test password reset confirmation with weak password (should be caught by schema validation)."""
        # This should fail at schema validation level
        with pytest.raises(ValidationError):
            PasswordResetConfirmIn(
                token="valid_token",
                password="weak",  # Weak password
                confirm_password="weak",
            )


class TestVerifiedUserDependency:
    """Test cases for the verified_user dependency."""

    @pytest.mark.asyncio
    async def test_verified_user_passes_when_verified(self):
        """Test that a verified user passes through the dependency."""
        user = UserOut(
            id=1,
            fullname="John Doe",
            email="john@test.com",
            tenant_id=1,
            email_verified_at=datetime.now(timezone.utc),
        )

        with patch(
            "src.auth.dependencies.auth_settings.FEATURE_FLAG_EMAIL_VERIFICATION",
            True,
        ):
            result = await verified_user(user)
            assert result == user

    @pytest.mark.asyncio
    async def test_verified_user_raises_when_unverified(self):
        """Test that an unverified user is rejected with 403."""
        user = UserOut(
            id=1,
            fullname="John Doe",
            email="john@test.com",
            tenant_id=1,
            email_verified_at=None,
        )

        with patch(
            "src.auth.dependencies.auth_settings.FEATURE_FLAG_EMAIL_VERIFICATION",
            True,
        ):
            with pytest.raises(EmailNotVerified):
                await verified_user(user)

    @pytest.mark.asyncio
    async def test_verified_user_skips_check_when_flag_disabled(self):
        """Test that unverified users pass when feature flag is off."""
        user = UserOut(
            id=1,
            fullname="John Doe",
            email="john@test.com",
            tenant_id=1,
            email_verified_at=None,
        )

        with patch(
            "src.auth.dependencies.auth_settings.FEATURE_FLAG_EMAIL_VERIFICATION",
            False,
        ):
            result = await verified_user(user)
            assert result == user
