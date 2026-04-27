"""Tenant-related service functions for business logic."""

import os
import uuid
from typing import Optional

import resend
from fastapi.templating import Jinja2Templates
from src.constants import ROOT_PATH
from src.interfaces import IUnitOfWork
from src.settings import settings
from src.tenant.exceptions import (
    InvitationAlreadyUsed,
    InvitationExpired,
    InvitationNotFound,
    UserAlreadyInTenant,
)
from src.tenant.models import TenantInvitation
from src.tenant.schemas import (
    InvitationTokenData,
    TenantInvitationCreateIn,
    TenantInvitationOut,
    TenantSettingsOut,
    TenantSettingsUpdateIn,
)
from src.utils import send_email

templates = Jinja2Templates(directory=os.path.join(ROOT_PATH, "src", "templates"))


async def create_current_tenant_invitation(
    invitation_data: TenantInvitationCreateIn,
    uow: IUnitOfWork,
) -> TenantInvitationOut:
    """
    Create a new tenant invitation for the current tenant from UnitOfWork context.

    Args:
        invitation_data: Invitation creation data
        uow: Unit of work instance (with tenant context)

    Returns:
        Created invitation data

    Raises:
        UserAlreadyInTenant: If the user is already associated with a tenant
    """
    # Check if user exists and has no tenant association
    existing_user = await uow.auth_users.get_by_email(invitation_data.email)
    if existing_user and existing_user.tenant_id is not None:
        raise UserAlreadyInTenant()

    # Check if there's already a pending invitation for this email and current tenant
    existing_invitation = await uow.tenant_invitations.get_pending_by_email(
        invitation_data.email
    )
    if existing_invitation:
        # Return existing invitation if not used
        return TenantInvitationOut.model_validate(existing_invitation)

    # Generate unique token
    invitation_token = str(uuid.uuid4())

    # Create the invitation (tenant_id is automatically injected by TenantableRepository)
    invitation = await uow.tenant_invitations.create(
        email=invitation_data.email,
        token=invitation_token,
        is_used=False,
    )

    return TenantInvitationOut.model_validate(invitation)


async def get_invitation_by_token(
    token: str, uow: IUnitOfWork
) -> Optional[TenantInvitation]:
    """
    Get invitation by token.

    Args:
        token: Invitation token
        uow: Unit of work instance

    Returns:
        TenantInvitation instance or None if not found
    """
    return await uow.global_tenant_invitations.get_by_token(token)


async def validate_invitation_token(
    token: str, uow: IUnitOfWork
) -> InvitationTokenData:
    """
    Validate an invitation token and return invitation data.

    Args:
        token: Invitation token
        uow: Unit of work instance

    Returns:
        InvitationTokenData with invitation details

    Raises:
        InvitationNotFound: If invitation doesn't exist
        InvitationAlreadyUsed: If invitation has been used
        InvitationExpired: If invitation has expired
        InvalidInvitationToken: If token is invalid
    """
    # Get invitation by token
    invitation = await get_invitation_by_token(token, uow)
    if not invitation:
        raise InvitationNotFound()

    # Check if already used
    if invitation.is_used:
        raise InvitationAlreadyUsed()

    # Check if expired
    if invitation.is_expired:
        raise InvitationExpired()

    # Create invitation token data
    return InvitationTokenData(
        invitation_id=invitation.id,
        tenant_id=invitation.tenant_id,
        email=invitation.email,
    )


async def accept_invitation(
    invitation_token_data: InvitationTokenData,
    uow: IUnitOfWork,
) -> TenantInvitation:
    """
    Accept an invitation and associate user with tenant.

    Uses global_tenant_invitations to work with invitations without requiring
    tenant context, since users accepting invitations may not yet have a tenant.
    This function uses atomic database operations to prevent race conditions.

    Args:
        invitation_token_data: Validated invitation token data
        uow: Unit of work instance

    Returns:
        Updated invitation instance

    Raises:
        InvitationNotFound: If invitation doesn't exist
        InvitationAlreadyUsed: If invitation has been used
        InvitationExpired: If invitation has expired
        UserAlreadyInTenant: If user is already in a tenant
    """
    # Check if user exists
    user = await uow.auth_users.get_by_email(invitation_token_data.email)
    if user:
        # User exists, check if they already have a tenant
        if user.tenant_id is not None:
            raise UserAlreadyInTenant()

    # Atomically mark invitation as used (prevents race conditions)
    # This operation will only succeed if invitation is not already used and not expired
    updated_invitation = await uow.global_tenant_invitations.mark_as_used(
        invitation_token_data.invitation_id
    )

    if not updated_invitation:
        # Invitation was already used or expired (handled atomically by database)
        # Check which case it is for better error message
        invitation = await uow.global_tenant_invitations.get_by_id(
            invitation_token_data.invitation_id
        )
        if invitation.is_used:
            raise InvitationAlreadyUsed()
        if invitation.is_expired:
            raise InvitationExpired()
        # Fallback (shouldn't reach here, but safety check)
        raise InvitationAlreadyUsed()

    # Note: tenant association is handled by auth service (auto-creates personal tenant)
    return updated_invitation


async def get_current_tenant_pending_invitations(
    uow: IUnitOfWork,
) -> list[TenantInvitationOut]:
    """
    Get all pending invitations for the current tenant from UnitOfWork context.

    Args:
        uow: Unit of work instance (with tenant context)

    Returns:
        List of pending invitations
    """
    invitations = await uow.tenant_invitations.get_pending_invitations()
    return [
        TenantInvitationOut.model_validate(invitation) for invitation in invitations
    ]


async def send_tenant_invitation_email(
    email: str, tenant_name: str, invitation_token: str
):
    """
    Send a tenant invitation email to the invited user.

    Args:
        email: Email address of the invited user
        tenant_name: Name of the tenant extending the invitation
        invitation_token: Unique token for the invitation
    """
    # Create invitation link
    invitation_link = (
        f"{settings.SITE_DOMAIN}/tenant/accept-invitation?token={invitation_token}"
    )

    # Render email template
    html_content = templates.get_template("tenant_invitation.html").render(
        tenant_name=tenant_name,
        invitation_link=invitation_link,
        site_name=settings.TITLE,
    )

    # Prepare email parameters
    params: resend.Emails.SendParams = {
        "from": settings.RESEND_SENDER_EMAIL,
        "to": [email],
        "subject": f"Invitation to join {tenant_name} - {settings.TITLE}",
        "html": html_content,
    }

    return await send_email(params)


async def get_tenant_settings(tenant_id: int, uow: IUnitOfWork) -> TenantSettingsOut:
    """Return the tenant's budget configuration."""
    from src.budget.service import get_budget_settings

    tenant = await uow.tenants.get_by_id(tenant_id)
    budget = await get_budget_settings(uow)
    return TenantSettingsOut(
        id=tenant.id,
        name=tenant.name,
        budget_period_type=budget.period_type,
        budget_period_anchor=budget.period_anchor,
        budget_period_interval=budget.period_interval,
    )


async def update_tenant_settings(
    tenant_id: int,
    data: TenantSettingsUpdateIn,
    uow: IUnitOfWork,
) -> TenantSettingsOut:
    """Compatibility wrapper for budget period settings."""
    from src.budget.schemas import BudgetSettingsUpdateIn
    from src.budget.service import update_budget_settings

    update_data = data.model_dump(exclude_none=True, exclude_unset=True)
    if update_data:
        mapped = {
            key.replace("budget_", "", 1): value for key, value in update_data.items()
        }
        await update_budget_settings(BudgetSettingsUpdateIn(**mapped), uow)
    return await get_tenant_settings(tenant_id, uow)
