"""Dashboard domain RBAC dependencies."""

from fastapi import Depends
from src.dashboard.constants import READ_DASHBOARD_PERMISSION
from src.security.dependencies import RBACAuthorizer

require_read_dashboard = Depends(RBACAuthorizer(READ_DASHBOARD_PERMISSION))
