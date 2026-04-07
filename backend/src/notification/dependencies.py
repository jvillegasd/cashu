"""Notification domain RBAC dependencies."""

from fastapi import Depends
from src.notification.constants import MANAGE_NOTIFICATIONS_PERMISSION
from src.security.dependencies import RBACAuthorizer

require_manage_notifications = Depends(RBACAuthorizer(MANAGE_NOTIFICATIONS_PERMISSION))
