"""Tenant-related API endpoints."""

from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, status
from src.auth import service as auth_service
from src.auth.dependencies import valid_user_create
from src.auth.schemas import UserCreateIn, UserOut
from src.auth.settings import auth_settings
from src.dependencies import (
    TenantableTenantDependency,
    TenantableUnitOfWorkDependency,
    UnitOfWorkDependency,
)
from src.schemas import GenericResponse
from src.tenant import service as tenant_service
from src.tenant.schemas import (
    TenantInvitationAcceptIn,
    TenantInvitationCreateIn,
    TenantInvitationOut,
    TenantSettingsOut,
    TenantSettingsUpdateIn,
)
from src.tenant.settings import tenant_settings

router = APIRouter(
    prefix="/tenants",
    tags=["Tenants"],
)


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    response_model=UserOut,
    description="""Agregar un nuevo usuario a un inquilino existente.
    Este endpoint es para agregar usuarios adicionales a inquilinos ya existentes.""",
)
async def add_user_to_tenant(
    worker: BackgroundTasks,
    uow: TenantableUnitOfWorkDependency,
    tenant_id: TenantableTenantDependency,
    auth_data: UserCreateIn = Depends(valid_user_create),
) -> UserOut:
    """
    Add a new user to an existing tenant.

    This endpoint is for adding additional users to existing tenants.
    It uses the default user role instead of tenant owner.
    Tenant ID is automatically extracted from the authenticated user (secure).
    """
    result = await auth_service.create_user(auth_data, tenant_id, uow)

    if auth_settings.FEATURE_FLAG_WELCOME_EMAIL:
        worker.add_task(
            auth_service.send_welcome_email,
            auth_data.fullname,
            auth_data.email,
        )
    return result


@router.post(
    "/invitations",
    status_code=status.HTTP_201_CREATED,
    response_model=TenantInvitationOut,
    description="""Crear una invitación para agregar un usuario a un inquilino.
    Genera un token único que será enviado por email al usuario invitado.""",
)
async def create_invitation(
    worker: BackgroundTasks,
    invitation_data: TenantInvitationCreateIn,
    uow: TenantableUnitOfWorkDependency,
    tenant_id: TenantableTenantDependency,
) -> TenantInvitationOut:
    """
    Create a tenant invitation.

    This endpoint creates an invitation for a user to join a tenant.
    The invitation contains a unique token that will be used for registration.
    An email is sent to the invited user with the invitation link (if feature flag is enabled).
    Tenant ID is automatically extracted from the authenticated user (secure).
    """
    # Get tenant information
    tenant = await uow.tenants.get_by_id(tenant_id)
    if not tenant:
        from src.tenant.exceptions import TenantNotFound

        raise TenantNotFound()

    # Create the invitation (tenant context is automatically injected by UnitOfWork)
    invitation = await tenant_service.create_current_tenant_invitation(
        invitation_data, uow
    )

    # Send invitation email in background if feature flag is enabled
    if tenant_settings.FEATURE_FLAG_TENANT_INVITATION_EMAIL:
        worker.add_task(
            tenant_service.send_tenant_invitation_email,
            invitation_data.email,
            tenant.name,
            invitation.token,
        )

    return invitation


@router.get(
    "/invitations",
    status_code=status.HTTP_200_OK,
    response_model=List[TenantInvitationOut],
    description="""Obtener todas las invitaciones pendientes de un inquilino.""",
)
async def get_pending_invitations(
    uow: TenantableUnitOfWorkDependency,
) -> List[TenantInvitationOut]:
    """
    Get all pending invitations for a tenant.

    This endpoint returns all invitations that have not been used yet.
    Tenant ID is automatically extracted from the authenticated user (secure).
    """
    return await tenant_service.get_current_tenant_pending_invitations(uow)


@router.post(
    "/invitations/accept",
    status_code=status.HTTP_200_OK,
    response_model=GenericResponse,
    description="""Aceptar una invitación de inquilino.
    Asocia un usuario existente con el inquilino correspondiente.""",
)
async def accept_invitation(
    accept_data: TenantInvitationAcceptIn,
    uow: UnitOfWorkDependency,
) -> GenericResponse:
    """
    Accept a tenant invitation.

    This endpoint allows existing users to accept invitations and join a tenant.
    The user must not already be associated with another tenant.

    Note: This endpoint uses regular UnitOfWorkDependency because the user might
    not have a tenant_id yet. The accept_invitation service uses global_tenant_invitations
    which doesn't require tenant context.
    """
    # Validate invitation token (uses global_tenant_invitations, doesn't need tenant_id)
    invitation_token_data = await tenant_service.validate_invitation_token(
        accept_data.token, uow
    )

    # Accept the invitation (uses global_tenant_invitations, no tenant context needed)
    await tenant_service.accept_invitation(invitation_token_data, uow)

    return GenericResponse(
        message="Invitación aceptada exitosamente. Ahora tienes acceso al inquilino."
    )


@router.get(
    "/invitations/validate/{token}",
    status_code=status.HTTP_200_OK,
    response_model=GenericResponse,
    description="""Validar un token de invitación.
    Verifica si el token es válido y no ha sido usado.""",
)
async def validate_invitation_token(
    token: str,
    uow: UnitOfWorkDependency,
) -> GenericResponse:
    """
    Validate an invitation token.

    This endpoint checks if an invitation token is valid and has not been used.
    Useful for frontend validation before showing registration forms.
    """
    # Validate invitation token (doesn't expose email to prevent information disclosure)
    await tenant_service.validate_invitation_token(token, uow)

    return GenericResponse(message="Token válido")


@router.get(
    "/settings",
    response_model=TenantSettingsOut,
    description="Return the current tenant's budget configuration.",
)
async def get_tenant_settings_endpoint(
    uow: TenantableUnitOfWorkDependency,
    tenant_id: TenantableTenantDependency,
) -> TenantSettingsOut:
    """Return the current tenant's budget configuration."""
    return await tenant_service.get_tenant_settings(tenant_id, uow)


@router.patch(
    "/settings",
    response_model=TenantSettingsOut,
    description=(
        "Update the tenant's budget configuration. Changing the period grid "
        "clears all carryover and pool snapshots so they get rebuilt against "
        "the new boundaries on the next read."
    ),
)
async def update_tenant_settings_endpoint(
    data: TenantSettingsUpdateIn,
    uow: TenantableUnitOfWorkDependency,
    tenant_id: TenantableTenantDependency,
) -> TenantSettingsOut:
    """Update the tenant's budget configuration."""
    return await tenant_service.update_tenant_settings(tenant_id, data, uow)
