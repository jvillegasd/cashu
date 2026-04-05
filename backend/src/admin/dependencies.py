
from fastapi import Depends
from src.admin.constants import (
    CREATE_USER_PERMISSION,
    DELETE_USER_PERMISSION,
    MANAGE_ROLES_PERMISSION,
    READ_USER_PERMISSION,
    UPDATE_USER_PERMISSION,
    VIEW_METRICS_PERMISSION,
)
from src.security.dependencies import RBACAuthorizer

require_admin = Depends(RBACAuthorizer("admin_panel_access"))
require_view_metrics = Depends(RBACAuthorizer(VIEW_METRICS_PERMISSION))
require_read_user = Depends(RBACAuthorizer(READ_USER_PERMISSION))
require_create_user = Depends(RBACAuthorizer(CREATE_USER_PERMISSION))
require_update_user = Depends(RBACAuthorizer(UPDATE_USER_PERMISSION))
require_delete_user = Depends(RBACAuthorizer(DELETE_USER_PERMISSION))
require_manage_roles = Depends(RBACAuthorizer(MANAGE_ROLES_PERMISSION))
