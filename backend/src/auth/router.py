import logging
from datetime import timedelta

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Cookie,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from src.audit.constants import AuditAction, AuditResource
from src.audit.context import (
    AnonymousAuditContextDependency,
    get_anonymous_audit_context,
)
from src.audit.schemas import AuditEventIn
from src.audit.service import log_audit_event
from src.auth import jwt_utils, service, utils
from src.auth.dependencies import (
    valid_refresh_token,
    valid_refresh_token_user,
    valid_tenant_with_user_create,
    valid_user,
    valid_user_request_password_reset,
    valid_user_reset_password_confirmation,
)
from src.auth.schemas import (
    AccessTokenOut,
    JWTDataWithPassword,
    RefreshTokenOut,
    UserCreateInvitationIn,
    UserLoginIn,
    UserOut,
    UserSettingOut,
    UserSettingUpdateIn,
)
from src.auth.settings import auth_settings
from src.dependencies import UnitOfWorkDependency
from src.rate_limit import limiter
from src.schemas import GenericResponse
from src.tenant.schemas import TenantWithUserCreateIn, TenantWithUserOut

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    response_model=TenantWithUserOut,
    description="""Registro de nuevos usuarios con inquilino.
    Se crea primero el inquilino y luego el usuario que será el propietario
    con el rol 'Tenant Owner'. Se envía un correo de bienvenida.""",
)
@limiter.limit(auth_settings.REGISTRATION_RATE_LIMIT)
async def register_user(
    request: Request,
    worker: BackgroundTasks,
    uow: UnitOfWorkDependency,
    audit: AnonymousAuditContextDependency,
    tenant_user_data: TenantWithUserCreateIn = Depends(valid_tenant_with_user_create),
) -> TenantWithUserOut:
    """
    Register a new user with tenant.

    This is the main registration endpoint that creates a tenant first,
    then creates a user who becomes the owner of that tenant with the "Tenant Owner" role.
    """
    if not auth_settings.FEATURE_FLAG_REGISTRATION:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration is currently disabled",
        )

    if not tenant_user_data.accept_privacy_policy or not tenant_user_data.accept_terms:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes aceptar la política de privacidad y los términos de servicio.",
        )

    result = await service.create_tenant_with_owner(tenant_user_data, uow)

    await log_audit_event(
        uow,
        audit.event(
            action=AuditAction.REGISTRATION,
            resource_type=AuditResource.AUTH,
            resource_id=result.user_id,
            details={
                "email": tenant_user_data.user_email,
                "tenant_id": result.tenant.id,
            },
        ),
    )

    if auth_settings.FEATURE_FLAG_WELCOME_EMAIL:
        # Send welcome email with only necessary fields
        worker.add_task(
            service.send_welcome_email,
            tenant_user_data.user_fullname,
            tenant_user_data.user_email,
        )

    if auth_settings.FEATURE_FLAG_EMAIL_VERIFICATION:
        user_out = UserOut(
            id=result.user_id,
            fullname=tenant_user_data.user_fullname,
            email=tenant_user_data.user_email,
            tenant_id=result.tenant.id,
        )
        verification_token = jwt_utils.create_access_token(
            user=user_out,
            expires_delta=timedelta(seconds=auth_settings.VERIFICATION_TOKEN_EXP),
        )
        worker.add_task(service.send_verification_email, user_out, verification_token)

    return result


@router.post(
    "/register-invitation",
    status_code=status.HTTP_201_CREATED,
    response_model=UserOut,
    description="""Registro de usuario mediante invitación.
    Permite a usuarios invitados registrarse usando un token de invitación válido.""",
)
async def register_user_with_invitation(
    worker: BackgroundTasks,
    user_data: UserCreateInvitationIn,
    uow: UnitOfWorkDependency,
) -> UserOut:
    """
    Register a new user with an invitation token.

    This endpoint allows users to register when they have been invited
    to join a tenant. The invitation token contains the tenant information
    and email validation.
    """
    result = await service.create_user_from_invitation(user_data, uow)

    if auth_settings.FEATURE_FLAG_WELCOME_EMAIL:
        # Send welcome email with only necessary fields
        worker.add_task(
            service.send_welcome_email,
            user_data.fullname,
            result.email,  # Use email from the created user
        )

    if auth_settings.FEATURE_FLAG_EMAIL_VERIFICATION:
        verification_token = jwt_utils.create_access_token(
            user=result,
            expires_delta=timedelta(seconds=auth_settings.VERIFICATION_TOKEN_EXP),
        )
        worker.add_task(service.send_verification_email, result, verification_token)

    return result


@router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=UserOut,
    description="Información basica del usuario.",
)
async def get_my_account(
    user: UserOut = Depends(valid_user),
) -> UserOut:
    return user


@router.post(
    "/tokens",
    status_code=status.HTTP_200_OK,
    response_model=AccessTokenOut,
    description="Autenticación del usuario, inicio de sesión.",
)
@limiter.limit(auth_settings.LOGIN_RATE_LIMIT)
async def auth_user(
    request: Request,
    auth_data: UserLoginIn,
    response: Response,
    uow: UnitOfWorkDependency,
) -> AccessTokenOut:
    user = await service.authenticate_user(auth_data, uow)
    refresh_token_value = await service.create_refresh_token(user_id=user.id, uow=uow)

    response.set_cookie(**utils.get_refresh_token_cookie_settings(refresh_token_value))

    anonymous_ctx = get_anonymous_audit_context(request)
    await log_audit_event(
        uow,
        AuditEventIn(
            action=AuditAction.LOGIN,
            resource_type=AuditResource.AUTH,
            user_id=user.id,
            tenant_id=user.tenant_id,
            ip_address=anonymous_ctx.ip_address,
            user_agent=anonymous_ctx.user_agent,
        ),
    )

    return AccessTokenOut(
        access_token=jwt_utils.create_access_token(user=user),
        refresh_token=refresh_token_value,
    )


@router.put(
    "/tokens",
    status_code=status.HTTP_201_CREATED,
    response_model=AccessTokenOut,
    description="Refrescar el token para mantener la sesión del usuario activa.",
)
async def refresh_tokens(
    worker: BackgroundTasks,
    response: Response,
    uow: UnitOfWorkDependency,
    refresh_token: RefreshTokenOut = Depends(valid_refresh_token),
    user: UserOut = Depends(valid_refresh_token_user),
) -> AccessTokenOut:
    refresh_token_value = await service.create_refresh_token(
        user_id=refresh_token.user_id, uow=uow
    )
    response.set_cookie(**utils.get_refresh_token_cookie_settings(refresh_token_value))

    worker.add_task(service.expire_refresh_token_background, refresh_token.uuid)
    return AccessTokenOut(
        access_token=jwt_utils.create_access_token(user=user),
        refresh_token=refresh_token_value,
    )


@router.delete(
    "/tokens",
    status_code=status.HTTP_204_NO_CONTENT,
    description="Cierre de sesión del usuario, el token se expira.",
)
async def logout_user(
    request: Request,
    response: Response,
    uow: UnitOfWorkDependency,
    refresh_token: str = Cookie(None, alias="refresh_token"),
) -> None:
    logout_user_id: int | None = None
    if refresh_token:
        try:
            db_token = await service.get_refresh_token(refresh_token, uow)
            if db_token:
                logout_user_id = db_token.user_id
                await service.expire_refresh_token(db_token.uuid, uow)
        except Exception:  # nosec B110
            logger.warning(
                "Failed to expire refresh token during logout", exc_info=True
            )

    response.delete_cookie(**utils.get_refresh_token_cookie_settings("", expired=True))

    anonymous_ctx = get_anonymous_audit_context(request)
    await log_audit_event(
        uow,
        AuditEventIn(
            action=AuditAction.LOGOUT,
            resource_type=AuditResource.AUTH,
            user_id=logout_user_id,
            ip_address=anonymous_ctx.ip_address,
            user_agent=anonymous_ctx.user_agent,
        ),
    )


@router.post(
    "/password-reset",
    status_code=status.HTTP_202_ACCEPTED,
    description="""Petición para reinicio de contraseña,
    si el usuario existe, se envia enlace para continuar con el proceso.""",
)
@limiter.limit(auth_settings.PASSWORD_RESET_RATE_LIMIT)
async def request_password_reset(
    request: Request,
    worker: BackgroundTasks,
    user: UserOut | None = Depends(valid_user_request_password_reset),
) -> GenericResponse:
    if user:
        reset_token = jwt_utils.create_access_token(
            user=user,
            expires_delta=timedelta(seconds=auth_settings.RESET_PASSWORD_TOKEN_EXP),
        )
        worker.add_task(
            service.send_request_password_reset_email,
            user,
            reset_token,
        )

    return GenericResponse(
        message="Si el correo electrónico existe en nuestra base de datos, "
        "recibirás un enlace para restablecer tu contraseña."
    )


@router.put(
    "/password-reset/confirm",
    status_code=status.HTTP_200_OK,
    description="""Continua el proceso de reinicio de contraseña, si el token es valido
    y la contraseña cumple con los requisitios, se actualiza la contraseña del usuario.""",
)
async def confirm_password_reset(
    request: Request,
    uow: UnitOfWorkDependency,
    jwt_data: JWTDataWithPassword = Depends(valid_user_reset_password_confirmation),
) -> GenericResponse:
    await service.update_password(jwt_data.user_id, jwt_data.password, uow)
    await service.expire_all_refresh_token_of_user(jwt_data.user_id, uow)

    anonymous_ctx = get_anonymous_audit_context(request)
    await log_audit_event(
        uow,
        AuditEventIn(
            action=AuditAction.PASSWORD_CHANGE,
            resource_type=AuditResource.AUTH,
            user_id=jwt_data.user_id,
            ip_address=anonymous_ctx.ip_address,
            user_agent=anonymous_ctx.user_agent,
        ),
    )

    return GenericResponse(message="Contraseña actualizada exitosamente.")


@router.post(
    "/verify-email",
    status_code=status.HTTP_200_OK,
    description="Verificar correo electrónico usando el token enviado al email del usuario.",
)
async def verify_email(
    token: str,
    uow: UnitOfWorkDependency,
) -> GenericResponse:
    """Verify user email with JWT token. No authentication required."""
    jwt_data = jwt_utils.decode_access_token(token)
    await service.verify_email(jwt_data.user_id, uow)
    return GenericResponse(message="Correo electrónico verificado exitosamente.")


@router.get(
    "/settings",
    status_code=status.HTTP_200_OK,
    response_model=UserSettingOut,
    description="Get current user's settings (timezone, language).",
)
async def get_settings(
    uow: UnitOfWorkDependency,
    user: UserOut = Depends(valid_user),
) -> UserSettingOut:
    return await service.get_user_settings(user.id, uow)


@router.patch(
    "/settings",
    status_code=status.HTTP_200_OK,
    response_model=UserSettingOut,
    description="Update current user's settings.",
)
async def update_settings(
    data: UserSettingUpdateIn,
    uow: UnitOfWorkDependency,
    user: UserOut = Depends(valid_user),
) -> UserSettingOut:
    return await service.update_user_settings(user.id, data, uow)


@router.post(
    "/verify-email/resend",
    status_code=status.HTTP_202_ACCEPTED,
    description="Reenviar correo de verificación al usuario autenticado.",
)
@limiter.limit(auth_settings.VERIFICATION_RESEND_RATE_LIMIT)
async def resend_verification_email(
    request: Request,
    worker: BackgroundTasks,
    user: UserOut = Depends(valid_user),
) -> GenericResponse:
    """Resend verification email. Requires auth but NOT email verification."""
    if user.email_verified_at is not None:
        return GenericResponse(message="Tu correo electrónico ya está verificado.")

    verification_token = jwt_utils.create_access_token(
        user=user,
        expires_delta=timedelta(seconds=auth_settings.VERIFICATION_TOKEN_EXP),
    )
    worker.add_task(service.send_verification_email, user, verification_token)

    return GenericResponse(
        message="Se ha enviado un nuevo correo de verificación a tu dirección de email."
    )
