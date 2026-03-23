"""
Unit tests for auth schemas validation.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError
from src.auth.schemas import (
    AccessTokenOut,
    JWTData,
    JWTDataWithPassword,
    PasswordResetConfirmIn,
    PasswordResetRequestIn,
    PasswordUpdateIn,
    RefreshTokenCreateIn,
    RefreshTokenOut,
    UserCreateIn,
    UserLoginIn,
    UserOut,
    UserUpdateIn,
    sanitize_input,
)


@pytest.fixture
def valid_user_data() -> dict[str, str]:
    """Fixture providing valid user data for testing."""
    return {
        "fullname": "John Doe",
        "email": "john.doe@example.com",
        "password": "SecurePass123!",
    }


@pytest.fixture
def valid_refresh_token_data() -> dict:
    """Fixture providing valid refresh token data for testing."""
    return {
        "user_id": 1,
        "uuid": uuid4(),
        "refresh_token": "token_123",
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
    }


class TestAuthSchemas:
    """Test cases for auth schemas."""

    def test_user_create_in_valid(self, valid_user_data: dict[str, str]):
        """Test valid user creation input."""
        user = UserCreateIn(**valid_user_data)

        assert user.fullname == valid_user_data["fullname"]
        assert user.email == valid_user_data["email"]
        assert user.password == valid_user_data["password"]

    def test_user_create_in_invalid_email(self):
        """Test user creation with invalid email."""
        data = {
            "fullname": "John Doe",
            "email": "invalid-email",
            "password": "SecurePass123!",
        }

        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    def test_user_create_in_weak_password(self):
        """Test user creation with weak password."""
        data = {
            "fullname": "John Doe",
            "email": "john.doe@example.com",
            "password": "weak",
        }

        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    @pytest.mark.parametrize(
        "password,expected_error",
        [
            ("securepass123!", "missing uppercase"),
            ("SECUREPASS123!", "missing lowercase"),
            ("SecurePass!", "missing digit"),
            ("SecurePass123", "missing special character"),
        ],
    )
    def test_user_create_in_invalid_passwords(self, password: str, expected_error: str):
        """Test user creation with various invalid passwords."""
        data = {
            "fullname": "John Doe",
            "email": "john.doe@example.com",
            "password": password,
        }

        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    def test_user_create_in_password_too_short(self):
        """Test user creation with password too short."""
        data = {
            "fullname": "John Doe",
            "email": "john.doe@example.com",
            "password": "Sec1!",
        }

        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    def test_user_create_in_password_too_long(self):
        """Test user creation with password too long."""
        data = {
            "fullname": "John Doe",
            "email": "john.doe@example.com",
            "password": "A" * 129 + "a1!",
        }

        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    def test_user_login_in_valid(self):
        """Test valid user login input."""
        data = {"email": "john.doe@example.com", "password": "SecurePass123!"}

        user = UserLoginIn(**data)

        assert user.email == "john.doe@example.com"
        assert user.password == "SecurePass123!"

    def test_user_login_in_invalid_email(self):
        """Test user login with invalid email."""
        data = {"email": "invalid-email", "password": "SecurePass123!"}

        with pytest.raises(ValidationError):
            UserLoginIn(**data)

    def test_user_out_valid(self):
        """Test valid user output."""
        data = {
            "id": 1,
            "fullname": "John Doe",
            "email": "john.doe@example.com",
            "tenant_id": 1,
        }

        user = UserOut(**data)

        assert user.id == 1
        assert user.fullname == "John Doe"
        assert user.email == "john.doe@example.com"
        assert user.email_verified_at is None

    def test_user_update_in_valid(self):
        """Test valid user update input."""
        data = {
            "fullname": "Updated Name",
            "email": "updated@example.com",
            "role_id": 2,
        }

        user = UserUpdateIn(**data)

        assert user.fullname == "Updated Name"
        assert user.email == "updated@example.com"
        assert user.role_id == 2

    def test_user_update_in_partial(self):
        """Test user update input with partial data."""
        data = {"fullname": "Updated Name"}

        user = UserUpdateIn(**data)

        assert user.fullname == "Updated Name"
        assert user.email is None
        assert user.role_id is None

    def test_password_update_in_valid(self):
        """Test valid password update input."""
        data = {"new_password": "NewSecurePass123!"}

        password_update = PasswordUpdateIn(**data)

        assert password_update.new_password == "NewSecurePass123!"

    def test_password_update_in_weak_password(self):
        """Test password update with weak password."""
        data = {"new_password": "weak"}

        with pytest.raises(ValidationError):
            PasswordUpdateIn(**data)

    def test_password_reset_request_in_valid(self):
        """Test valid password reset request input."""
        data = {"email": "john.doe@example.com"}

        reset_request = PasswordResetRequestIn(**data)

        assert reset_request.email == "john.doe@example.com"

    def test_password_reset_request_in_invalid_email(self):
        """Test password reset request with invalid email."""
        data = {"email": "invalid-email"}

        with pytest.raises(ValidationError):
            PasswordResetRequestIn(**data)

    def test_password_reset_confirm_in_valid(self):
        """Test valid password reset confirmation input."""
        data = {
            "token": "reset_token_123",
            "password": "NewSecurePass123!",
            "confirm_password": "NewSecurePass123!",
        }

        reset_confirm = PasswordResetConfirmIn(**data)

        assert reset_confirm.token == "reset_token_123"
        assert reset_confirm.password == "NewSecurePass123!"
        assert reset_confirm.confirm_password == "NewSecurePass123!"

    def test_password_reset_confirm_in_passwords_mismatch(self):
        """Test password reset confirmation with mismatched passwords."""
        data = {
            "token": "reset_token_123",
            "password": "NewSecurePass123!",
            "confirm_password": "DifferentPass123!",
        }

        with pytest.raises(ValidationError):
            PasswordResetConfirmIn(**data)

    def test_password_reset_confirm_in_weak_password(self):
        """Test password reset confirmation with weak password."""
        data = {
            "token": "reset_token_123",
            "password": "weak",
            "confirm_password": "weak",
        }

        with pytest.raises(ValidationError):
            PasswordResetConfirmIn(**data)

    def test_refresh_token_create_in_valid(self):
        """Test valid refresh token creation input."""
        token_uuid = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        data = {
            "user_id": 1,
            "uuid": token_uuid,
            "refresh_token": "token_123",
            "expires_at": expires_at,
        }

        refresh_token = RefreshTokenCreateIn(**data)

        assert refresh_token.user_id == 1
        assert refresh_token.uuid == token_uuid
        assert refresh_token.refresh_token == "token_123"
        assert refresh_token.expires_at == expires_at

    def test_refresh_token_out_valid(self):
        """Test valid refresh token output."""
        token_uuid = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        data = {
            "uuid": token_uuid,
            "user_id": 1,
            "refresh_token": "token_123",
            "expires_at": expires_at,
        }

        refresh_token = RefreshTokenOut(**data)

        assert refresh_token.uuid == token_uuid
        assert refresh_token.user_id == 1
        assert refresh_token.refresh_token == "token_123"
        assert refresh_token.expires_at == expires_at

    def test_access_token_out_valid(self):
        """Test valid access token output."""
        data = {
            "access_token": "access_token_123",
            "refresh_token": "refresh_token_123",
        }

        access_token = AccessTokenOut(**data)

        assert access_token.access_token == "access_token_123"
        assert access_token.refresh_token == "refresh_token_123"

    def test_jwt_data_valid(self):
        """Test valid JWT data."""
        data = {"sub": 1}

        jwt_data = JWTData(**data)

        assert jwt_data.user_id == 1

    def test_jwt_data_with_password_valid(self):
        """Test valid JWT data with password."""
        data = {"sub": 1, "password": "NewSecurePass123!"}

        jwt_data = JWTDataWithPassword(**data)

        assert jwt_data.user_id == 1
        assert jwt_data.password == "NewSecurePass123!"


class TestAuthSchemaSanitization:
    """Test cases for auth schema input sanitization."""

    def test_sanitize_input_normal_string(self):
        """Test sanitize input with normal string."""
        result = sanitize_input("John Doe")
        assert result == "John Doe"

    def test_sanitize_input_xss_script(self):
        """Test sanitize input with XSS script."""
        result = sanitize_input("<script>alert('xss')</script>John Doe")
        assert result == "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;John Doe"

    def test_sanitize_input_html_tags(self):
        """Test sanitize input with HTML tags."""
        result = sanitize_input("<h1>Title</h1><p>Content</p>")
        assert result == "&lt;h1&gt;Title&lt;/h1&gt;&lt;p&gt;Content&lt;/p&gt;"

    def test_sanitize_input_special_characters(self):
        """Test sanitize input with special characters."""
        result = sanitize_input("José María O'Connor-Smith")
        assert result == "José María O&#x27;Connor-Smith"

    def test_sanitize_input_whitespace(self):
        """Test sanitize input with whitespace."""
        result = sanitize_input("  John Doe  ")
        assert result == "John Doe"

    def test_sanitize_input_non_string(self):
        """Test sanitize input with non-string input."""
        result = sanitize_input(123)
        assert result == 123

    def test_sanitize_input_none(self):
        """Test sanitize input with None."""
        result = sanitize_input(None)
        assert result is None

    def test_user_create_in_sanitizes_fullname(self):
        """Test that user creation sanitizes fullname."""
        data = {
            "fullname": "<script>alert('xss')</script>John Doe",
            "email": "john.doe@example.com",
            "password": "SecurePass123!",
        }

        user = UserCreateIn(**data)

        assert (
            user.fullname
            == "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;John Doe"
        )

    def test_user_update_in_sanitizes_fullname(self):
        """Test that user update sanitizes fullname."""
        data = {"fullname": "<h1>Title</h1>John Doe"}

        user = UserUpdateIn(**data)

        assert user.fullname == "&lt;h1&gt;Title&lt;/h1&gt;John Doe"


class TestAuthSchemaEdgeCases:
    """Test cases for auth schema edge cases."""

    def test_user_create_in_empty_fullname(self):
        """Test user creation with empty fullname."""
        data = {
            "fullname": "",
            "email": "john.doe@example.com",
            "password": "SecurePass123!",
        }

        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    def test_user_create_in_very_long_fullname(self):
        """Test user creation with very long fullname."""
        data = {
            "fullname": "A" * 256,  # Exceeds max length
            "email": "john.doe@example.com",
            "password": "SecurePass123!",
        }

        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    def test_password_with_all_special_characters(self):
        """Test password with all special characters."""
        data = {
            "fullname": "John Doe",
            "email": "john.doe@example.com",
            "password": "SecurePass123!@#$%^&*()_+-=[]{}|;':\",./<>?",
        }

        user = UserCreateIn(**data)
        assert user.password == "SecurePass123!@#$%^&*()_+-=[]{}|;':\",./<>?"

    def test_password_with_unicode_characters(self):
        """Test password with unicode characters."""
        data = {
            "fullname": "John Doe",
            "email": "john.doe@example.com",
            "password": "SecurePass123!ñáéíóú",
        }

        # This should fail because unicode characters are not considered special characters
        # in the password validation regex
        with pytest.raises(ValidationError):
            UserCreateIn(**data)

    def test_email_with_plus_sign(self):
        """Test email with plus sign (valid email format)."""
        data = {
            "fullname": "John Doe",
            "email": "john+test@example.com",
            "password": "SecurePass123!",
        }

        user = UserCreateIn(**data)
        assert user.email == "john+test@example.com"

    def test_email_with_dots(self):
        """Test email with dots (valid email format)."""
        data = {
            "fullname": "John Doe",
            "email": "john.doe@sub.example.com",
            "password": "SecurePass123!",
        }

        user = UserCreateIn(**data)
        assert user.email == "john.doe@sub.example.com"

    def test_refresh_token_with_minimal_length(self):
        """Test refresh token with minimal length."""
        token_uuid = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        data = {
            "uuid": token_uuid,
            "user_id": 1,
            "refresh_token": "a",  # Minimal length
            "expires_at": expires_at,
        }

        refresh_token = RefreshTokenOut(**data)
        assert refresh_token.refresh_token == "a"

    def test_refresh_token_with_maximal_length(self):
        """Test refresh token with maximal length."""
        token_uuid = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        data = {
            "uuid": token_uuid,
            "user_id": 1,
            "refresh_token": "a" * 255,  # Maximal length
            "expires_at": expires_at,
        }

        refresh_token = RefreshTokenOut(**data)
        assert len(refresh_token.refresh_token) == 255

    def test_refresh_token_too_long(self):
        """Test refresh token that's too long."""
        token_uuid = uuid4()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        data = {
            "uuid": token_uuid,
            "user_id": 1,
            "refresh_token": "a" * 256,  # Too long
            "expires_at": expires_at,
        }

        with pytest.raises(ValidationError):
            RefreshTokenOut(**data)
