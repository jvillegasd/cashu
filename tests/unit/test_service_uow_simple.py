"""
Simple tests to verify service functions work with UnitOfWork dependency injection.
"""

import pytest
from src.dependencies import get_unit_of_work
from src.unit_of_work import UnitOfWork


class TestServiceUnitOfWorkSimple:
    """Simple test cases for service functions with UnitOfWork integration."""

    def test_unit_of_work_dependency_function_exists(self):
        """Test that get_unit_of_work dependency function exists."""
        from src.dependencies import get_unit_of_work

        assert get_unit_of_work is not None
        assert callable(get_unit_of_work)

    def test_unit_of_work_dependency_type_alias_exists(self):
        """Test that UnitOfWorkDependency type alias exists."""
        from src.dependencies import UnitOfWorkDependency

        assert UnitOfWorkDependency is not None

    @pytest.mark.asyncio
    async def test_get_unit_of_work_dependency_yields_uow(self):
        """Test that get_unit_of_work dependency yields UnitOfWork."""
        # get_unit_of_work no longer uses tenant context (it's for non-tenantable endpoints)
        async for uow in get_unit_of_work():
            assert isinstance(uow, UnitOfWork)
            assert hasattr(uow, "session")
            assert hasattr(uow, "auth_users")
            assert hasattr(uow, "security_roles")
            assert hasattr(uow, "auth_refresh_tokens")
            break  # We only need to test the first yield

    def test_service_functions_accept_uow_parameter(self):
        """Test that service functions accept UnitOfWork parameter."""
        # Check function signatures
        import inspect

        from src.auth.service import authenticate_user, create_user, get_user_by_id
        from src.security.service import get_role_by_id, get_role_by_name

        # Auth service functions
        create_user_sig = inspect.signature(create_user)
        assert "uow" in create_user_sig.parameters

        get_user_by_id_sig = inspect.signature(get_user_by_id)
        assert "uow" in get_user_by_id_sig.parameters

        authenticate_user_sig = inspect.signature(authenticate_user)
        assert "uow" in authenticate_user_sig.parameters

        # Security service functions
        get_role_by_id_sig = inspect.signature(get_role_by_id)
        assert "uow" in get_role_by_id_sig.parameters

        get_role_by_name_sig = inspect.signature(get_role_by_name)
        assert "uow" in get_role_by_name_sig.parameters

    @pytest.mark.asyncio
    async def test_unit_of_work_has_repository_properties(self):
        """Test that UnitOfWork has the expected repository properties."""
        # UnitOfWork can be instantiated directly with tenant_id
        async with UnitOfWork(tenant_id=1) as uow:
            # Check that properties exist and return repository instances
            auth_users = uow.auth_users
            auth_refresh_tokens = uow.auth_refresh_tokens
            security_roles = uow.security_roles
            security_permissions = uow.security_permissions
            security_role_permissions = uow.security_role_permissions

            assert auth_users is not None
            assert auth_refresh_tokens is not None
            assert security_roles is not None
            assert security_permissions is not None
            assert security_role_permissions is not None

    @pytest.mark.asyncio
    async def test_unit_of_work_properties_return_repositories(self):
        """Test that UnitOfWork repository properties return repository instances."""
        # UnitOfWork can be instantiated directly with tenant_id
        async with UnitOfWork(tenant_id=1) as uow:
            # These should be properties that return repository instances
            from src.auth.repositories import (
                AuthRefreshTokenRepository,
                AuthUserRepository,
            )
            from src.security.repositories import (
                SecurityPermissionRepository,
                SecurityRolePermissionRepository,
                SecurityRoleRepository,
            )

            assert isinstance(uow.auth_users, AuthUserRepository)
            assert isinstance(uow.auth_refresh_tokens, AuthRefreshTokenRepository)
            assert isinstance(uow.security_roles, SecurityRoleRepository)
            assert isinstance(uow.security_permissions, SecurityPermissionRepository)
            assert isinstance(
                uow.security_role_permissions, SecurityRolePermissionRepository
            )


class TestDependencyInjection:
    """Test cases for dependency injection setup."""

    def test_dependencies_module_imports_correctly(self):
        """Test that dependencies module imports correctly."""
        from src.dependencies import (
            PaginationDependency,
            UnitOfWorkDependency,
            get_filters,
            get_filters_with_filter_set,
            get_unit_of_work,
        )

        assert get_filters is not None
        assert get_filters_with_filter_set is not None
        assert get_unit_of_work is not None
        assert UnitOfWorkDependency is not None
        assert PaginationDependency is not None

    def test_unit_of_work_imports_correctly(self):
        """Test that UnitOfWork imports correctly."""
        from src.unit_of_work import AsyncSessionLocal, UnitOfWork, engine

        assert UnitOfWork is not None
        assert engine is not None
        assert AsyncSessionLocal is not None
