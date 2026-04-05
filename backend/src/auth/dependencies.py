from datetime import datetime, timezone

from fastapi import Cookie, Depends
from src.auth import jwt_utils, service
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
from src.auth.settings import auth_settings
from src.tenant.exceptions import TenantNameTaken
from src.tenant.schemas import TenantWithUserCreateIn
from src.unit_of_work import UnitOfWorkDependency


async def valid_tenant_with_user_create(
    tenant_user_data: TenantWithUserCreateIn, uow: UnitOfWorkDependency
) -> TenantWithUserCreateIn:
    """
    Validate tenant and user creation data.

    Checks if the user email already exists and validates the tenant name.
    """
    # Check if user email already exists
    if await service.get_user_by_email(tenant_user_data.user_email, uow):
        raise EmailTaken()

    # Check if tenant name already exists
    if await uow.tenants.get_by_name(tenant_user_data.tenant.name):
        raise TenantNameTaken()

    return tenant_user_data


async def valid_user_create(
    user: UserCreateIn, uow: UnitOfWorkDependency
) -> UserCreateIn:
    if await service.get_user_by_email(user.email, uow):
        raise EmailTaken()

    return user


async def valid_user_request_password_reset(
    user_reset_password: PasswordResetRequestIn,
    uow: UnitOfWorkDependency,
) -> UserOut | None:
    user = await service.get_user_by_email(user_reset_password.email, uow)
    if user:
        return UserOut.model_validate(user)
    return None


async def valid_user_reset_password_confirmation(
    user_reset_password: PasswordResetConfirmIn,
    uow: UnitOfWorkDependency,
) -> JWTDataWithPassword:
    jwt_data = jwt_utils.decode_access_token(user_reset_password.token)
    user = await service.get_user_by_id(jwt_data.user_id, uow)
    if not user:
        raise InvalidCredentials()

    return JWTDataWithPassword(
        sub=jwt_data.user_id,
        password=user_reset_password.password,
    )


async def valid_refresh_token(
    uow: UnitOfWorkDependency,
    refresh_token: str = Cookie(..., alias="refresh_token"),
) -> RefreshTokenOut:
    db_refresh_token = await service.get_refresh_token(refresh_token, uow)
    if not db_refresh_token:
        raise RefreshTokenNotValid()

    if not _is_valid_refresh_token(db_refresh_token):
        raise RefreshTokenNotValid()

    return db_refresh_token


async def valid_refresh_token_user(
    uow: UnitOfWorkDependency,
    refresh_token: RefreshTokenOut = Depends(valid_refresh_token),
) -> UserOut:
    user = await service.get_user_by_id(refresh_token.user_id, uow)
    if not user:
        raise RefreshTokenNotValid()

    return user


def _is_valid_refresh_token(db_refresh_token: RefreshTokenOut) -> bool:
    return datetime.now(timezone.utc) <= db_refresh_token.expires_at


async def valid_user(
    uow: UnitOfWorkDependency,
    jwt_data: JWTData = Depends(jwt_utils.parse_jwt_user_data),
) -> UserOut:
    user = await service.get_user_by_id(jwt_data.user_id, uow)
    if not user:
        raise InvalidCredentials()

    return UserOut.model_validate(user)


async def verified_user(
    user: UserOut = Depends(valid_user),
) -> UserOut:
    """Ensure the user's email is verified (when feature flag is enabled)."""
    if auth_settings.FEATURE_FLAG_EMAIL_VERIFICATION and user.email_verified_at is None:
        raise EmailNotVerified()
    return user
