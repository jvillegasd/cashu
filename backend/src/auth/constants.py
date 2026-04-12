from enum import Enum


class BaseIncome(str, Enum):
    EXPECTED = "expected"
    CURRENT = "current"
    LARGER = "larger"


class BudgetPeriodType(str, Enum):
    MONTHLY = "monthly"
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    CUSTOM_DAYS = "custom_days"


VALID_THEMES = ("light", "dark", "system")


class ErrorCode:
    AUTHENTICATION_REQUIRED = "Se requiere autenticación."
    INVALID_TOKEN = "Token inválido o expirado."  # nosec: B105
    INVALID_CREDENTIALS = "Credenciales inválidas."
    EMAIL_TAKEN = "El correo electrónico ya está en uso."
    REFRESH_TOKEN_NOT_VALID = "El token de refresco no es válido o ha expirado."  # nosec: B105
    REFRESH_TOKEN_REQUIRED = (
        "Se requiere el token de refresco en el cuerpo o en la cookie."  # nosec: B105
    )
    RATE_LIMIT_EXCEEDED = "Demasiadas solicitudes. Intente nuevamente más tarde."
    ACCOUNT_LOCKED = (
        "Cuenta temporalmente bloqueada debido a múltiples intentos fallidos."
    )
    EMAIL_NOT_VERIFIED = (
        "Tu correo electrónico no ha sido verificado. Por favor verifica tu email."
    )
    VERIFICATION_TOKEN_INVALID = "El token de verificación es inválido o ha expirado."  # nosec: B105


HOUR_IN_SECONDS: int = 60 * 60

DAY_IN_SECONDS: int = 60 * 60 * 24

ACCESS_TOKEN_EXP_TIME_IN_SECONDS: int = DAY_IN_SECONDS * 1

RESET_PASSWORD_TOKEN_EXP_TIME_IN_SECONDS: int = HOUR_IN_SECONDS * 1

DEFAULT_USER_ROLE: str = "user"

TENANT_OWNER_ROLE: str = "tenant_owner"

VERIFICATION_TOKEN_EXP_TIME_IN_SECONDS: int = DAY_IN_SECONDS * 1
