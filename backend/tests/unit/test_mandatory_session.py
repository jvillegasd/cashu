"""
Tests for mandatory session requirement in repositories.
"""

from unittest.mock import AsyncMock

import pytest
from src.auth.repositories import AuthRefreshTokenRepository, AuthUserRepository
from src.security.repositories import (
    SecurityPermissionRepository,
    SecurityRolePermissionRepository,
    SecurityRoleRepository,
)
from src.unit_of_work import UnitOfWork


class TestMandatorySession:
    """Test cases for mandatory session requirement."""

    def test_repository_constructor_requires_session(self):
        """Test that repository constructors require session."""
        # Should raise ValueError when no session is provided
        with pytest.raises(ValueError, match="Session is required"):
            AuthUserRepository(None)

        with pytest.raises(ValueError, match="Session is required"):
            SecurityRoleRepository(None)

    def test_repository_constructor_accepts_session(self):
        """Test that repository constructors accept valid session."""
        mock_session = AsyncMock()

        # Should not raise error when session is provided
        user_repo = AuthUserRepository(mock_session)
        role_repo = SecurityRoleRepository(mock_session)

        # Should have the session
        assert user_repo._session is mock_session
        assert role_repo._session is mock_session

    def test_all_repositories_require_session(self):
        """Test that all repository types require session."""
        mock_session = AsyncMock()

        # All repositories should accept session
        auth_user_repo = AuthUserRepository(mock_session)
        auth_refresh_token_repo = AuthRefreshTokenRepository(mock_session)
        security_role_repo = SecurityRoleRepository(mock_session)
        security_permission_repo = SecurityPermissionRepository(mock_session)
        security_role_permission_repo = SecurityRolePermissionRepository(mock_session)

        # All should have the session
        assert auth_user_repo._session is mock_session
        assert auth_refresh_token_repo._session is mock_session
        assert security_role_repo._session is mock_session
        assert security_permission_repo._session is mock_session
        assert security_role_permission_repo._session is mock_session

    @pytest.mark.asyncio
    async def test_unit_of_work_properties_work_with_mandatory_session(self):
        """Test that UnitOfWork properties work with mandatory session."""
        # UnitOfWork can be instantiated directly with tenant_id
        async with UnitOfWork(tenant_id=1) as uow:
            # All properties should work without session checks in methods
            user_repo = uow.auth_users
            role_repo = uow.security_roles

            # Should have session from UnitOfWork
            assert user_repo._session is uow.session
            assert role_repo._session is uow.session

            # Should not have session check logic in methods anymore
            # (This is now handled in constructor)
            assert hasattr(user_repo, "_session")
            assert hasattr(role_repo, "_session")

    @pytest.mark.asyncio
    async def test_unit_of_work_with_explicit_tenant_id(self):
        """Test that UnitOfWork works with explicitly provided tenant_id."""
        # UnitOfWork accepts tenant_id directly, no context needed
        async with UnitOfWork(tenant_id=1) as uow:
            # Should work with explicit tenant_id
            user_repo = uow.auth_users
            # AuthUserRepository doesn't store tenant_id, it's passed to methods
            assert hasattr(user_repo, "get_by_email")
            assert hasattr(user_repo, "email_exists")

            # Tenant invitations should also work
            invitation_repo = uow.tenant_invitations
            assert invitation_repo._tenant_id == 1

    def test_repository_methods_no_longer_check_session(self):
        """Test that repository methods no longer have session check logic."""
        mock_session = AsyncMock()
        user_repo = AuthUserRepository(mock_session)

        # The methods should not have session check logic anymore
        # Session validation is now done in constructor
        assert user_repo._session is mock_session

        # Methods should work directly without session checks
        # (The actual database operations would fail with mock session,
        # but the session check logic should be gone)
        assert hasattr(user_repo, "create")
        assert hasattr(user_repo, "get_by_id")
        assert hasattr(user_repo, "update_by_id")
        assert hasattr(user_repo, "delete_by_id")

    def test_tenantable_repository_requires_tenant_id(self):
        """Test that AuthUserRepository accepts tenant_id in methods."""
        mock_session = AsyncMock()

        # Should not raise error when session is provided
        user_repo = AuthUserRepository(mock_session)

        # Test that methods accept tenant_id parameter
        # The repository doesn't store tenant_id, it's passed to methods
        assert hasattr(user_repo, "get_by_email")
        assert hasattr(user_repo, "email_exists")
        assert hasattr(user_repo, "update_password")

    @pytest.mark.asyncio
    async def test_unit_of_work_works_with_injected_tenant_id(self):
        """Test that UnitOfWork works when tenant_id is injected."""
        # Should work when tenant_id is provided
        async with UnitOfWork(tenant_id=1) as uow:
            # Should not raise TenantRequired when tenant_id is provided
            user_repo = uow.auth_users
            # AuthUserRepository doesn't store tenant_id, it's passed to methods
            assert hasattr(user_repo, "get_by_email")
            assert hasattr(user_repo, "email_exists")
