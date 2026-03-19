class ErrorCode:
    TENANT_NOT_FOUND = "Tenant no encontrado."
    TENANT_ACCESS_DENIED = "Acceso al tenant denegado."
    INVITATION_NOT_FOUND = "Invitación no encontrada."
    INVITATION_EXPIRED = "La invitación ha expirado."
    INVITATION_ALREADY_USED = "La invitación ya ha sido utilizada."
    USER_ALREADY_IN_TENANT = (
        "El usuario ya está asociado con un tenant y no puede ser invitado."
    )
    INVALID_INVITATION_TOKEN = "Token de invitación inválido."  # nosec: B105
    TENANT_NAME_TAKEN = "El nombre del tenant ya está en uso."
