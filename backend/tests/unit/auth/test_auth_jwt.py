"""
Unit tests for JWT functionality.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import pytest
from src.auth.exceptions import InvalidCredentials, InvalidToken
from src.auth.jwt_utils import (
    create_access_token,
    decode_access_token,
    parse_jwt_user_data,
    parse_jwt_user_data_optional,
)
from src.auth.schemas import JWTData, UserOut


class TestJWTFunctions:
    """Test cases for JWT functions."""

    def test_create_access_token_success(self, sample_user_out):
        """Test successful access token creation."""
        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
            patch("src.auth.jwt_utils.auth_settings.JWT_EXP", 3600),
        ):
            token = create_access_token(user=sample_user_out)

            assert isinstance(token, str)
            assert len(token) > 0

    def test_create_access_token_with_custom_expiration(self, sample_user_out):
        """Test access token creation with custom expiration."""
        custom_expiration = timedelta(days=1)

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = create_access_token(
                user=sample_user_out, expires_delta=custom_expiration
            )

            assert isinstance(token, str)
            assert len(token) > 0

    def test_decode_access_token_success(self):
        """Test successful access token decoding."""
        # Create a valid token
        payload = {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = jwt.encode(payload, "test_secret", algorithm="HS256")
            decoded = decode_access_token(token)

            assert isinstance(decoded, JWTData)
            assert decoded.user_id == 1

    def test_decode_access_token_invalid_token(self):
        """Test access token decoding with invalid token."""
        with pytest.raises(InvalidToken):
            decode_access_token("invalid_token")

    def test_decode_access_token_expired_token(self):
        """Test access token decoding with expired token."""
        # Create an expired token
        payload = {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(hours=1)}

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = jwt.encode(payload, "test_secret", algorithm="HS256")

            with pytest.raises(InvalidToken):
                decode_access_token(token)

    def test_decode_access_token_wrong_secret(self):
        """Test access token decoding with wrong secret."""
        # Create a token with one secret
        payload = {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        token = jwt.encode(payload, "wrong_secret", algorithm="HS256")

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "correct_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            with pytest.raises(InvalidToken):
                decode_access_token(token)

    def test_decode_access_token_missing_sub(self):
        """Test access token decoding with missing subject."""
        # Create a token without subject
        payload = {"exp": datetime.now(timezone.utc) + timedelta(hours=1)}

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = jwt.encode(payload, "test_secret", algorithm="HS256")

            with pytest.raises(InvalidCredentials):
                decode_access_token(token)

    @pytest.mark.asyncio
    async def test_parse_jwt_user_data_success(self):
        """Test successful JWT user data parsing."""
        # Mock the dependency injection
        mock_jwt_data = JWTData(sub=1)

        with patch(
            "src.auth.jwt_utils.decode_access_token", return_value=mock_jwt_data
        ):
            result = await parse_jwt_user_data(mock_jwt_data)

            assert result == mock_jwt_data

    @pytest.mark.asyncio
    async def test_parse_jwt_user_data_invalid_token(self):
        """Test JWT user data parsing with invalid token."""
        with patch(
            "src.auth.jwt_utils.decode_access_token", side_effect=InvalidToken()
        ):
            with pytest.raises(InvalidToken):
                await parse_jwt_user_data_optional("invalid_token")


class TestJWTSecurity:
    """Test cases for JWT security features."""

    def test_create_access_token_includes_standard_claims(self, sample_user_out):
        """Test that access token includes standard JWT claims."""
        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
            patch("src.auth.jwt_utils.auth_settings.JWT_EXP", 3600),
        ):
            token = create_access_token(user=sample_user_out)

            # Decode without verification to check payload
            decoded = jwt.decode(token, options={"verify_signature": False})

            assert "sub" in decoded  # Subject (user ID)
            assert "exp" in decoded  # Expiration
            assert "iat" in decoded  # Issued at
            assert decoded["sub"] == str(sample_user_out.id)  # JWT uses string for sub

    def test_create_access_token_uses_secure_algorithm(self, sample_user_out):
        """Test that access token uses secure algorithm."""
        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
            patch("src.auth.jwt_utils.auth_settings.JWT_EXP", 3600),
        ):
            token = create_access_token(user=sample_user_out)

            # Check that the token header uses HS256
            header = jwt.get_unverified_header(token)
            assert header["alg"] == "HS256"

    def test_decode_access_token_verifies_signature(self):
        """Test that access token decoding verifies signature."""
        # Create a token with one secret
        payload = {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        token = jwt.encode(payload, "correct_secret", algorithm="HS256")

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "correct_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            decoded = decode_access_token(token)
            assert decoded.user_id == 1

    def test_decode_access_token_rejects_none_algorithm(self):
        """Test that access token decoding rejects 'none' algorithm."""
        # Create a token with 'none' algorithm (vulnerable)
        payload = {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
        token = jwt.encode(payload, "", algorithm="none")

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            with pytest.raises(InvalidToken):
                decode_access_token(token)


class TestJWTEdgeCases:
    """Test cases for JWT edge cases."""

    def test_create_access_token_with_zero_expiration(self, sample_user_out):
        """Test access token creation with zero expiration."""
        zero_expiration = timedelta(seconds=0)

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = create_access_token(
                user=sample_user_out, expires_delta=zero_expiration
            )

            assert isinstance(token, str)
            # Token should be immediately expired
            with pytest.raises(InvalidToken):
                decode_access_token(token)

    def test_create_access_token_with_negative_expiration(self, sample_user_out):
        """Test access token creation with negative expiration."""
        negative_expiration = timedelta(seconds=-3600)  # 1 hour in the past

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = create_access_token(
                user=sample_user_out, expires_delta=negative_expiration
            )

            assert isinstance(token, str)
            # Token should be expired
            with pytest.raises(InvalidToken):
                decode_access_token(token)

    def test_decode_access_token_with_extra_claims(self):
        """Test access token decoding with extra claims."""
        # Create a token with extra claims
        payload = {
            "sub": "1",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            "extra_claim": "extra_value",
        }

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = jwt.encode(payload, "test_secret", algorithm="HS256")
            decoded = decode_access_token(token)

            assert isinstance(decoded, JWTData)
            assert decoded.user_id == 1
            # Extra claims should be ignored

    def test_decode_access_token_with_malformed_payload(self):
        """Test access token decoding with malformed payload."""
        # Create a token with malformed payload
        malformed_payload = {
            "sub": "not_an_integer",
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        }

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = jwt.encode(malformed_payload, "test_secret", algorithm="HS256")

            with pytest.raises(InvalidCredentials):
                decode_access_token(token)

    def test_create_access_token_with_large_user_id(self, sample_user_out):
        """Test access token creation with large user ID."""
        # Modify user ID to be very large
        sample_user_out.id = 999999999999999999

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
            patch("src.auth.jwt_utils.auth_settings.JWT_EXP", 3600),
        ):
            token = create_access_token(user=sample_user_out)

            assert isinstance(token, str)
            decoded = decode_access_token(token)
            assert decoded.user_id == 999999999999999999

    def test_decode_access_token_with_future_expiration(self):
        """Test access token decoding with future expiration."""
        # Create a token that expires far in the future
        payload = {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(days=365)}

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            token = jwt.encode(payload, "test_secret", algorithm="HS256")
            decoded = decode_access_token(token)

            assert isinstance(decoded, JWTData)
            assert decoded.user_id == 1


class TestJWTIntegration:
    """Test cases for JWT integration scenarios."""

    @pytest.mark.asyncio
    async def test_full_token_lifecycle(self, sample_user_out):
        """Test complete token lifecycle: create, decode, parse."""
        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
            patch("src.auth.jwt_utils.auth_settings.JWT_EXP", 3600),
        ):
            # Create token
            token = create_access_token(user=sample_user_out)
            assert isinstance(token, str)

            # Decode token
            decoded = decode_access_token(token)
            assert isinstance(decoded, JWTData)
            assert decoded.user_id == sample_user_out.id

            # Parse token (simulate dependency injection)
            parsed = await parse_jwt_user_data(decoded)
            assert parsed == decoded

    def test_token_roundtrip_with_different_users(self):
        """Test token creation and decoding with different users."""
        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
            patch("src.auth.jwt_utils.auth_settings.JWT_EXP", 3600),
        ):
            # Create tokens for different users
            user1 = UserOut(
                id=1, fullname="User 1", email="user1@example.com", tenant_id=1
            )
            user2 = UserOut(
                id=2, fullname="User 2", email="user2@example.com", tenant_id=1
            )

            token1 = create_access_token(user=user1)
            token2 = create_access_token(user=user2)

            # Decode tokens
            decoded1 = decode_access_token(token1)
            decoded2 = decode_access_token(token2)

            assert decoded1.user_id == 1
            assert decoded2.user_id == 2
            assert decoded1.user_id != decoded2.user_id

    def test_token_with_custom_expiration_roundtrip(self, sample_user_out):
        """Test token creation and decoding with custom expiration."""
        custom_expiration = timedelta(days=1)

        with (
            patch("src.auth.jwt_utils.auth_settings.JWT_SECRET", "test_secret"),
            patch("src.auth.jwt_utils.auth_settings.JWT_ALG", "HS256"),
        ):
            # Create token with custom expiration
            token = create_access_token(
                user=sample_user_out, expires_delta=custom_expiration
            )

            # Decode token
            decoded = decode_access_token(token)

            assert isinstance(decoded, JWTData)
            assert decoded.user_id == sample_user_out.id
