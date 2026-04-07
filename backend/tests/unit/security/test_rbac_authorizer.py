"""Unit tests for the RBACAuthorizer dependency."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from src.auth.schemas import JWTData
from src.security.dependencies import RBACAuthorizer
from src.security.exceptions import AuthorizationFailed


def _make_user(
    *, role_id: int | None, permissions: list[str] | None = None
) -> MagicMock:
    user = MagicMock()
    if role_id is None:
        user.role = None
    else:
        user.role = MagicMock()
        user.role.id = role_id
    user.permissions = permissions or []
    return user


@pytest.mark.asyncio
async def test_authorizer_allows_when_permission_in_loaded_set():
    authorizer = RBACAuthorizer("create_account")
    mock_user = _make_user(
        role_id=3,
        permissions=["read_account", "create_account", "update_account"],
    )
    mock_uow = AsyncMock()

    request = MagicMock()
    jwt_data = JWTData(sub="42")

    with _patched_user_lookup(mock_user):
        result = await authorizer(request=request, uow=mock_uow, current_user=jwt_data)

    assert result is True
    # No second round trip — the permission check is in-memory.
    mock_uow.security_role_permissions.get_by_role_and_permission_name.assert_not_called()


@pytest.mark.asyncio
async def test_authorizer_raises_when_permission_missing_from_loaded_set():
    authorizer = RBACAuthorizer("delete_account")
    mock_user = _make_user(
        role_id=2,
        permissions=["read_account", "create_account"],
    )
    mock_uow = AsyncMock()

    request = MagicMock()
    jwt_data = JWTData(sub="7")

    with _patched_user_lookup(mock_user):
        with pytest.raises(AuthorizationFailed):
            await authorizer(request=request, uow=mock_uow, current_user=jwt_data)

    mock_uow.security_role_permissions.get_by_role_and_permission_name.assert_not_called()


@pytest.mark.asyncio
async def test_authorizer_raises_when_user_not_found():
    authorizer = RBACAuthorizer("read_account")
    mock_uow = AsyncMock()

    request = MagicMock()
    jwt_data = JWTData(sub="999")

    with _patched_user_lookup(None):
        with pytest.raises(AuthorizationFailed):
            await authorizer(request=request, uow=mock_uow, current_user=jwt_data)


@pytest.mark.asyncio
async def test_authorizer_raises_when_user_has_no_role():
    authorizer = RBACAuthorizer("read_account")
    mock_user = _make_user(role_id=None, permissions=[])
    mock_uow = AsyncMock()

    request = MagicMock()
    jwt_data = JWTData(sub="11")

    with _patched_user_lookup(mock_user):
        with pytest.raises(AuthorizationFailed):
            await authorizer(request=request, uow=mock_uow, current_user=jwt_data)


def _patched_user_lookup(return_value):
    """Patch auth_service.get_user_by_id used inside RBACAuthorizer."""
    from unittest.mock import patch

    return patch(
        "src.security.dependencies.auth_service.get_user_by_id",
        new=AsyncMock(return_value=return_value),
    )
