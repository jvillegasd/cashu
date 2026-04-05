"""Data privacy domain API endpoints (GDPR compliance)."""

import io

from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import StreamingResponse
from src.auth.dependencies import valid_user
from src.auth.schemas import UserOut
from src.data_privacy import service
from src.data_privacy.schemas import ConsentOut, ConsentUpdateIn, DataErasureConfirmIn
from src.dependencies import TenantableUnitOfWorkDependency, UnitOfWorkDependency
from src.rate_limit import limiter
from src.schemas import GenericResponse

router = APIRouter(prefix="/privacy", tags=["Data Privacy"])


@router.delete(
    "/data",
    status_code=status.HTTP_200_OK,
    response_model=GenericResponse,
    description="Eliminar permanentemente todos los datos personales del usuario (GDPR Art. 17).",
)
@limiter.limit("2/hour")
async def erase_my_data(
    request: Request,
    data: DataErasureConfirmIn,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(valid_user),
) -> GenericResponse:
    """Permanently delete all personal data (GDPR Right to Erasure)."""
    await service.erase_user_data(
        user_id=user.id,
        password=data.password,
        uow=uow,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return GenericResponse(
        message="Todos tus datos personales han sido eliminados permanentemente."
    )


@router.get(
    "/data/export",
    description="Exportar todos los datos personales del usuario en formato ZIP (GDPR Art. 20).",
)
@limiter.limit("2/hour")
async def export_my_data(
    request: Request,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(valid_user),
) -> StreamingResponse:
    """Export all personal data as a ZIP archive (GDPR Data Portability)."""
    zip_bytes = await service.export_user_data(
        user_id=user.id,
        uow=uow,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    return StreamingResponse(
        io.BytesIO(zip_bytes),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="my-data-export.zip"'},
    )


@router.get(
    "/consent",
    response_model=ConsentOut,
    description="Obtener el estado actual de consentimiento del usuario.",
)
async def get_consent(
    uow: UnitOfWorkDependency,
    user: UserOut = Depends(valid_user),
) -> ConsentOut:
    """Get user's consent status."""
    db_user = await uow.auth_users.get_by_id(user.id)
    return ConsentOut(
        privacy_policy_accepted_at=db_user.privacy_policy_accepted_at,
        terms_accepted_at=db_user.terms_accepted_at,
        privacy_policy_version=db_user.privacy_policy_version,
    )


@router.put(
    "/consent",
    response_model=ConsentOut,
    description="Actualizar el consentimiento del usuario.",
)
async def update_consent(
    data: ConsentUpdateIn,
    uow: UnitOfWorkDependency,
    user: UserOut = Depends(valid_user),
) -> ConsentOut:
    """Update user's consent (e.g., when privacy policy version changes)."""
    from datetime import UTC, datetime

    update_data: dict = {}
    if data.accept_privacy_policy:
        update_data["privacy_policy_accepted_at"] = datetime.now(UTC)
    if data.accept_terms:
        update_data["terms_accepted_at"] = datetime.now(UTC)
    if data.privacy_policy_version:
        update_data["privacy_policy_version"] = data.privacy_policy_version

    if update_data:
        await uow.auth_users.update_by_id(user.id, **update_data)

    db_user = await uow.auth_users.get_by_id(user.id)
    return ConsentOut(
        privacy_policy_accepted_at=db_user.privacy_policy_accepted_at,
        terms_accepted_at=db_user.terms_accepted_at,
        privacy_policy_version=db_user.privacy_policy_version,
    )
