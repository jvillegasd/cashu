"""Audit logging domain repository."""

from sqlalchemy.ext.asyncio import AsyncSession
from src.audit.models import AuditLog
from src.repository import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, session: AsyncSession):
        super().__init__(AuditLog, session)
