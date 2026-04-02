from datetime import datetime
from typing import Optional

from pydantic import ConfigDict, Field
from src.schemas import Schema


class NotificationOut(Schema):
    """Schema for notification output."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    category: str
    type: str
    title: str
    message: Optional[str] = None
    icon: str
    icon_color: str
    is_read: bool
    reference_type: Optional[str] = None
    reference_id: Optional[int] = None
    created_at: datetime


class UnreadCountOut(Schema):
    """Schema for unread notification count."""

    count: int = Field(description="Number of unread notifications")


class MarkReadIn(Schema):
    """Schema for batch mark-as-read."""

    ids: list[int] = Field(description="Notification IDs to mark as read")
