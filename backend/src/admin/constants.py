PROTECTED_ROLE_NAMES = {"admin", "user", "tenant_owner"}

ADMIN_PANEL_PERMISSION = "admin_panel_access"
VIEW_METRICS_PERMISSION = "view_sensitive_data"
READ_USER_PERMISSION = "read_user"
CREATE_USER_PERMISSION = "create_user"
UPDATE_USER_PERMISSION = "update_user"
DELETE_USER_PERMISSION = "delete_user"
MANAGE_ROLES_PERMISSION = "manage_roles"


class ErrorCode:
    USER_NOT_FOUND = "El usuario no fue encontrado."
    ROLE_NOT_FOUND = "El rol no fue encontrado."
    TENANT_NOT_FOUND = "El tenant no fue encontrado."
    PERMISSION_NOT_FOUND = "El permiso no fue encontrado."
    CANNOT_DELETE_PROTECTED_ROLE = "No se puede eliminar un rol protegido del sistema."
    PERMISSION_ALREADY_ASSIGNED = "El permiso ya está asignado a este rol."
    CANNOT_DELETE_OWN_ACCOUNT = "No puedes eliminar tu propia cuenta de administrador."
    EMAIL_TAKEN = "El correo electrónico ya está en uso."
    PERMISSION_NAME_TAKEN = "Ya existe un permiso con ese nombre."
    PERMISSION_IN_USE = "No se puede eliminar un permiso que está asignado a roles."
