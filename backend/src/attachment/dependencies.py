"""Attachment domain FastAPI dependencies."""

from typing import Annotated

from fastapi import Depends
from src.attachment.clients.r2 import R2Client
from src.attachment.clients.scanner import MalwareScannerClient
from src.attachment.constants import (
    CREATE_ATTACHMENT_PERMISSION,
    DELETE_ATTACHMENT_PERMISSION,
    READ_ATTACHMENT_PERMISSION,
)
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


R2ClientDependency = Annotated[R2Client, Depends(get_r2_client)]
MalwareScannerDependency = Annotated[
    MalwareScannerClient, Depends(get_malware_scanner_client)
]
