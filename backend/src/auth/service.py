import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import resend
from fastapi.templating import Jinja2Templates
from pydantic import UUID4
from sqlalchemy.exc import IntegrityError
from src.auth.constants import DEFAULT_USER_ROLE, TENANT_OWNER_ROLE
from src.auth.exceptions import EmailTaken, InvalidCredentials
from src.auth.schemas import (
    RefreshTokenOut,
    UserCreateIn,
    UserCreateInvitationIn,
    UserLoginIn,
    UserOut,
    UserSettingOut,
    UserSettingUpdateIn,
    UserUpdateIn,
)
from src.auth.security import hash_password
from src.auth.settings import auth_settings
from src.budget_allocation.repositories import BudgetCarryoverRepository
from src.constants import ROOT_PATH
from src.interfaces import IUnitOfWork
from src.settings import settings
from src.tenant import service as tenant_service
from src.tenant.exceptions import TenantNameTaken
from src.tenant.schemas import (
    TenantOut,
    TenantWithUserCreateIn,
    TenantWithUserOut,
)
from src.utils import send_email

templates = Jinja2Templates(directory=os.path.join(ROOT_PATH, "src", "templates"))


async def create_tenant_with_owner(
    tenant_user_data: TenantWithUserCreateIn, uow: IUnitOfWork
) -> TenantWithUserOut:
    """
    Create a new tenant with an owner user.

    Args:
        tenant_user_data: Data containing tenant and user information
        uow: Unit of work instance

    Returns:
        TenantWithUserOut containing created tenant and user information

    Raises:
        EmailTaken: If the user email already exists
    """
    # Check if tenant name already exists
    if await uow.tenants.name_exists(tenant_user_data.tenant.name):
        raise TenantNameTaken()

    try:
        # Create tenant
        tenant_data = tenant_user_data.tenant
        tenant = await uow.tenants.create(
            name=tenant_data.name,
        )

    except IntegrityError as e:
        if "unique constraint" in str(e.orig):
            raise TenantNameTaken() from e
        raise e

    # Create user with tenant association using internal function
    user = await _create_user_internal(
        fullname=tenant_user_data.user_fullname,
        email=tenant_user_data.user_email,
        password=tenant_user_data.user_password,
        role_name=TENANT_OWNER_ROLE,
        tenant_id=tenant.id,
        uow=uow,
    )

    return TenantWithUserOut(
        tenant=TenantOut.model_validate(tenant),
        user_id=user.id,
        user_email=user.email,
    )


async def _create_user_internal(
    fullname: str,
    email: str,
    password: str,
    role_name: str,
    tenant_id: int,
    uow: IUnitOfWork,
) -> UserOut:
    """
    Internal function to create a user with specified role and tenant.

    Args:
        fullname: User's full name
        email: User's email
        password: User's password
        role_name: Role name to assign
        tenant_id: Optional tenant ID to associate with
        uow: Unit of work instance

    Returns:
        Created user data

    Raises:
        EmailTaken: If the email already exists
    """
    role = await uow.security_roles.get_by_name(role_name=role_name)

    # Check if email already exists
    if await uow.auth_users.email_exists(email):
        raise EmailTaken()

    try:
        # Create user using repository
        new_user = await uow.auth_users.create(
            fullname=fullname,
            email=email,
            password=hash_password(password),
            role_id=role.id if role else None,
            tenant_id=tenant_id,
        )

        # Create default user settings (ensures primary_currency is always present)
        await uow.user_settings.create(user_id=new_user.id)

        return UserOut.model_validate(new_user)

    except IntegrityError as e:
        if "unique constraint" in str(e.orig):
            raise EmailTaken() from e
        raise e


async def create_user(user: UserCreateIn, tenant_id: int, uow: IUnitOfWork) -> UserOut:
    """
    Create a new user in the specified tenant.

    Args:
        user: User creation data
        uow: Unit of work instance
        tenant_id: Tenant ID to associate with the user

    Returns:
        Created user data

    Raises:
        EmailTaken: If the email already exists
    """
    return await _create_user_internal(
        fullname=user.fullname,
        email=user.email,
        password=user.password,
        role_name=DEFAULT_USER_ROLE,
        tenant_id=tenant_id,
        uow=uow,
    )


async def create_user_from_invitation(
    user_data: UserCreateInvitationIn, uow: IUnitOfWork
) -> UserOut:
    """
    Create a new user from an invitation token.

    Args:
        user_data: User creation data with invitation token
        uow: Unit of work instance

    Returns:
        Created user data

    Raises:
        EmailTaken: If the email already exists
        InvitationNotFound: If invitation doesn't exist
        InvitationAlreadyUsed: If invitation has been used
    """
    # Validate invitation token
    invitation_token_data = await tenant_service.validate_invitation_token(
        user_data.invitation_token, uow
    )

    # Get default user role
    role = await uow.security_roles.get_by_name(role_name=DEFAULT_USER_ROLE)

    try:
        # Check if email already exists (should match invitation email)
        existing_user = await uow.auth_users.get_by_email(invitation_token_data.email)
        if existing_user:
            if existing_user.tenant_id is not None:
                raise EmailTaken()

            # Auto-create a personal tenant for the invited user
            personal_tenant = await uow.tenants.create(
                name=f"{existing_user.fullname}'s Budget",
            )

            # Update existing user with their own tenant
            updated_user = await uow.auth_users.update_by_id(
                existing_user.id,
                tenant_id=personal_tenant.id,
            )

            # Ensure the user has a settings row (required for primary_currency).
            await uow.user_settings.get_or_create_by_user_id(existing_user.id)

            # Mark invitation as used
            await tenant_service.accept_invitation(invitation_token_data, uow)

            return UserOut.model_validate(updated_user)
        else:
            # Auto-create a personal tenant for the new user
            personal_tenant = await uow.tenants.create(
                name=f"{user_data.fullname}'s Budget",
            )

            # Create new user with their own tenant
            new_user = await uow.auth_users.create(
                fullname=user_data.fullname,
                email=invitation_token_data.email,
                password=hash_password(user_data.password),
                role_id=role.id if role else None,
                tenant_id=personal_tenant.id,
            )

            # Create default user settings (required for primary_currency).
            await uow.user_settings.create(user_id=new_user.id)

            # Mark invitation as used
            await tenant_service.accept_invitation(invitation_token_data, uow)

            return UserOut.model_validate(new_user)

    except IntegrityError as e:
        if "unique constraint" in str(e.orig):
            raise EmailTaken() from e
        raise e


async def get_user_by_id(user_id: int, uow: IUnitOfWork) -> UserOut:
    user = await uow.auth_users.get_by_id(user_id)
    user_out = UserOut.model_validate(user)
    if user.role_id:
        user_out.permissions = (
            await uow.security_role_permissions.get_permission_names_for_role(
                user.role_id
            )
        )
    return user_out


async def get_user_by_email(email: str, uow: IUnitOfWork) -> UserOut | None:
    user = await uow.auth_users.get_by_email(email)
    if not user:
        return None

    return UserOut.model_validate(user)


async def create_refresh_token(
    *, user_id: int, refresh_token: str | None = None, uow: IUnitOfWork
) -> str:
    if not refresh_token:
        refresh_token = secrets.token_urlsafe(48)

    active_tokens = await uow.auth_refresh_tokens.get_valid_tokens_for_user(user_id)
    if len(active_tokens) >= auth_settings.MAX_ACTIVE_SESSIONS_PER_USER:
        oldest_token = active_tokens[-1]
        await uow.auth_refresh_tokens.expire_token(str(oldest_token.uuid))

    await uow.auth_refresh_tokens.create(
        uuid=uuid.uuid4(),
        refresh_token=refresh_token,
        expires_at=datetime.now(timezone.utc)
        + timedelta(seconds=auth_settings.REFRESH_TOKEN_EXP),
        user_id=user_id,
    )

    return refresh_token


async def get_refresh_token(
    refresh_token: str, uow: IUnitOfWork
) -> RefreshTokenOut | None:
    token = await uow.auth_refresh_tokens.get_by_token(refresh_token)
    if not token:
        raise InvalidCredentials()

    return RefreshTokenOut.model_validate(token)


async def expire_refresh_token(refresh_token_uuid: UUID4, uow: IUnitOfWork) -> None:
    await uow.auth_refresh_tokens.expire_token(str(refresh_token_uuid))


async def expire_refresh_token_background(refresh_token_uuid: UUID4) -> None:
    """
    Background task helper to expire a refresh token.

    This function creates its own UnitOfWork instance to avoid issues
    with closed sessions in background tasks.

    Args:
        refresh_token_uuid: UUID of the refresh token to expire
    """
    from src.unit_of_work import UnitOfWork

    async with UnitOfWork() as uow:
        await uow.auth_refresh_tokens.expire_token(str(refresh_token_uuid))


async def expire_all_refresh_token_of_user(user_id: int, uow: IUnitOfWork) -> None:
    await uow.auth_refresh_tokens.expire_all_user_tokens(user_id)


async def authenticate_user(auth_data: UserLoginIn, uow: IUnitOfWork) -> UserOut:
    user = await uow.auth_users.get_by_email(auth_data.email)
    if not user or not user.check_password(auth_data.password):
        raise InvalidCredentials()

    return UserOut.model_validate(user)


async def update_user(
    user_id: int, user_data: UserUpdateIn, uow: IUnitOfWork
) -> UserOut:
    update_data = user_data.model_dump(exclude_none=True, exclude_unset=True)
    updated_user = await uow.auth_users.update_by_id(user_id, **update_data)
    return UserOut.model_validate(updated_user)


async def update_password(user_id: int, new_password: str, uow: IUnitOfWork) -> None:
    hashed_password = hash_password(new_password)
    await uow.auth_users.update_password(user_id, hashed_password)

    # Expire all refresh tokens for security
    await expire_all_refresh_token_of_user(user_id, uow)


async def send_welcome_email(fullname: str, email: str):
    html_content = templates.get_template("welcome_email.html").render(
        user_fullname=fullname,
        site_name=settings.TITLE,
    )
    params: resend.Emails.SendParams = {
        "from": settings.RESEND_SENDER_EMAIL,
        "to": [email],
        "subject": f"¡Bienvenido(a) a {settings.TITLE}!",
        "html": html_content,
    }

    return await send_email(params)


async def verify_email(user_id: int, uow: IUnitOfWork) -> UserOut:
    """Mark a user's email as verified.

    Idempotent — returns the user unchanged if already verified.

    Args:
        user_id: ID of the user to verify
        uow: Unit of work instance

    Returns:
        Updated user data

    Raises:
        InvalidCredentials: If user not found
    """
    user = await uow.auth_users.get_by_id(user_id)
    if not user:
        raise InvalidCredentials()

    if user.email_verified_at is not None:
        return UserOut.model_validate(user)

    updated_user = await uow.auth_users.update_by_id(
        user_id, email_verified_at=datetime.now(timezone.utc)
    )
    return UserOut.model_validate(updated_user)


async def send_verification_email(user: UserOut, verification_token: str):
    """Send email verification link.

    Args:
        user: User to send the verification email to
        verification_token: JWT token for email verification
    """
    verify_link: str = f"{settings.SITE_DOMAIN}/verify-email?token={verification_token}"
    html_content = templates.get_template("verify_email.html").render(
        user_fullname=user.fullname,
        verify_link=verify_link,
        site_name=settings.TITLE,
    )
    params: resend.Emails.SendParams = {
        "from": settings.RESEND_SENDER_EMAIL,
        "to": [user.email],
        "subject": f"Verifica tu correo electrónico - {settings.TITLE}",
        "html": html_content,
    }

    return await send_email(params)


async def get_user_settings(user_id: int, uow: IUnitOfWork) -> UserSettingOut:
    settings_row = await uow.user_settings.get_or_create_by_user_id(user_id)
    return UserSettingOut.model_validate(settings_row)


async def update_user_settings(
    user_id: int, data: UserSettingUpdateIn, uow: IUnitOfWork
) -> UserSettingOut:
    settings_row = await uow.user_settings.get_or_create_by_user_id(user_id)

    update_data = data.model_dump(exclude_none=True, exclude_unset=True)
    if update_data:
        period_fields = {
            "budget_period_type",
            "budget_period_anchor",
            "budget_period_interval",
        }
        invalidate_carryover = bool(period_fields & update_data.keys())
        settings_row = await uow.user_settings.update_by_id(
            settings_row.id, **update_data
        )
        if invalidate_carryover:
            user = await uow.auth_users.get_by_id(user_id)
            if user.tenant_id is not None:
                carryovers = BudgetCarryoverRepository(uow.session, user.tenant_id)
                await carryovers.delete_all_for_tenant()
    return UserSettingOut.model_validate(settings_row)


async def send_request_password_reset_email(user: UserOut, reset_token: str):
    reset_link: str = (
        f"{settings.SITE_DOMAIN}/users/password-reset/confirm?token={reset_token}"
    )
    html_content = templates.get_template("request_password_reset.html").render(
        user_fullname=user.fullname,
        reset_link=reset_link,
        site_name=settings.TITLE,
    )
    params: resend.Emails.SendParams = {
        "from": settings.RESEND_SENDER_EMAIL,
        "to": [user.email],
        "subject": f"Solicitud de restablecimiento de contraseña - {settings.TITLE}",
        "html": html_content,
    }

    return await send_email(params)
