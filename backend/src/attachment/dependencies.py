"""Attachment domain FastAPI dependencies."""

import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from src.attachment.clients.r2 import R2Client
from src.attachment.clients.scanner import MalwareScannerClient
from src.attachment.constants import (
    CREATE_ATTACHMENT_PERMISSION,
    DELETE_ATTACHMENT_PERMISSION,
    READ_ATTACHMENT_PERMISSION,
)
from src.attachment.settings import attachment_settings
from src.security.dependencies import RBACAuthorizer

require_read_attachment = Depends(RBACAuthorizer(READ_ATTACHMENT_PERMISSION))
require_create_attachment = Depends(RBACAuthorizer(CREATE_ATTACHMENT_PERMISSION))
require_delete_attachment = Depends(RBACAuthorizer(DELETE_ATTACHMENT_PERMISSION))


def get_r2_client() -> R2Client:
    """FastAPI dependency returning a fresh :class:`R2Client`.

    aioboto3 sessions are cheap — allocating per request keeps the dep
    tree simple and matches how R2Client opens/closes its underlying
    client internally.
    """
    return R2Client()


def get_malware_scanner_client() -> MalwareScannerClient:
    """FastAPI dependency returning a fresh :class:`MalwareScannerClient`.

    Each request gets its own httpx client so the caller can close it
    deterministically via the router's finally clause. Route handlers
    that need the scanner should do so inside a ``try/finally``.
    """
    return MalwareScannerClient()


def require_internal_scanner_token(
    scanner_token: Annotated[str | None, Header(alias="X-Scanner-Token")] = None,
) -> None:
    """Authenticate scanner-only internal endpoints with a shared token."""
    if scanner_token is None or not hmac.compare_digest(
        scanner_token,
        attachment_settings.MALWARE_SCANNER_INTERNAL_TOKEN,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid scanner token",
        )


R2ClientDependency = Annotated[R2Client, Depends(get_r2_client)]
MalwareScannerDependency = Annotated[
    MalwareScannerClient, Depends(get_malware_scanner_client)
]
