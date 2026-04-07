"""FastAPI dependency for building audit events with request context.

Endpoints that record audit trails depend on ``AuditContextDependency`` (or
``AnonymousAuditContextDependency`` for unauthenticated endpoints such as
registration). The resolved ``AuditContext`` captures user/tenant identity and
client network metadata, and its ``event()`` helper builds a fully populated
``AuditEventIn`` that can be handed to ``audit.service.log_audit_event``.
"""

from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Request
from src.audit.schemas import AuditEventIn
from src.auth.dependencies import verified_user
from src.auth.schemas import UserOut
from src.settings import settings


@dataclass(frozen=True)
class AuditContext:
    """Immutable snapshot of the actor + client metadata for an audited request."""

    user_id: int | None
    tenant_id: int | None
    ip_address: str | None
    user_agent: str | None

    def event(
        self,
        *,
        action: str,
        resource_type: str,
        resource_id: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> AuditEventIn:
        """Build an ``AuditEventIn`` populated with this context."""

        return AuditEventIn(
            action=action,
            resource_type=resource_type,
            user_id=self.user_id,
            tenant_id=self.tenant_id,
            resource_id=resource_id,
            ip_address=self.ip_address,
            user_agent=self.user_agent,
            details=details,
        )


def _extract_client_ip(request: Request) -> str | None:
    """Resolve the client IP for the audit log.

    ``X-Forwarded-For`` and ``X-Real-IP`` are only consulted when
    ``settings.TRUSTED_PROXY_HEADERS`` is enabled. Without an upstream proxy
    that strips inbound copies, those headers are attacker-controlled and
    would let any client write an arbitrary "source IP" into the audit log,
    making the column actively misleading. Off by default; flip on in
    production deployments that actually run behind a trusted reverse proxy.
    """

    if settings.TRUSTED_PROXY_HEADERS:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
    return request.client.host if request.client else None


def get_audit_context(
    request: Request,
    user: UserOut = Depends(verified_user),
) -> AuditContext:
    """Build an ``AuditContext`` for an authenticated endpoint."""

    return AuditContext(
        user_id=user.id,
        tenant_id=user.tenant_id,
        ip_address=_extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


def get_anonymous_audit_context(request: Request) -> AuditContext:
    """Build an ``AuditContext`` for endpoints without a verified user.

    Used by registration and any other flow where identity cannot be
    resolved before the audited action occurs.
    """

    return AuditContext(
        user_id=None,
        tenant_id=None,
        ip_address=_extract_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


AuditContextDependency = Annotated[AuditContext, Depends(get_audit_context)]
AnonymousAuditContextDependency = Annotated[
    AuditContext, Depends(get_anonymous_audit_context)
]
