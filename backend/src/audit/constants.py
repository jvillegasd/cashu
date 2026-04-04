"""Audit logging domain constants."""


class AuditAction:
    LOGIN = "login"
    LOGOUT = "logout"
    PASSWORD_CHANGE = "password_change"  # nosec B105
    DATA_EXPORT = "data_export"
    DATA_ERASURE = "data_erasure"
    SETTINGS_UPDATE = "settings_update"
    ROLE_CHANGE = "role_change"
    REGISTRATION = "registration"
    INVITATION_ACCEPTED = "invitation_accepted"
