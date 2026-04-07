"""Audit logging domain constants."""


class AuditAction:
    # Generic CRUD — emitted automatically by BaseRepository for any model that
    # flows through its create/update/delete/bulk_* methods. Routers should not
    # use these directly; they exist so the auto-audit hook can label rows
    # consistently regardless of which domain produced them.
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    RESTORE = "restore"

    # Authentication & identity
    LOGIN = "login"
    LOGOUT = "logout"
    PASSWORD_CHANGE = "password_change"  # nosec B105
    DATA_EXPORT = "data_export"
    DATA_ERASURE = "data_erasure"
    SETTINGS_UPDATE = "settings_update"
    ROLE_CHANGE = "role_change"
    REGISTRATION = "registration"
    INVITATION_ACCEPTED = "invitation_accepted"

    # Account
    ACCOUNT_CREATED = "account_created"
    ACCOUNT_UPDATED = "account_updated"
    ACCOUNT_CLOSED = "account_closed"
    ACCOUNT_REOPENED = "account_reopened"
    ACCOUNT_DELETED = "account_deleted"

    # Category / category group
    CATEGORY_CREATED = "category_created"
    CATEGORY_UPDATED = "category_updated"
    CATEGORY_DELETED = "category_deleted"
    CATEGORY_GROUP_CREATED = "category_group_created"
    CATEGORY_GROUP_UPDATED = "category_group_updated"
    CATEGORY_GROUP_DELETED = "category_group_deleted"

    # Transaction
    TRANSACTION_CREATED = "transaction_created"
    TRANSACTION_UPDATED = "transaction_updated"
    TRANSACTION_DELETED = "transaction_deleted"
    TRANSACTION_IMPORTED = "transaction_imported"

    # Budget allocation
    BUDGET_CREATED = "budget_created"
    BUDGET_UPDATED = "budget_updated"
    BUDGET_DELETED = "budget_deleted"
    BUDGET_COPIED = "budget_copied"
    BUDGET_CLEARED = "budget_cleared"

    # Recurrent transactions
    RECURRENT_CREATED = "recurrent_created"
    RECURRENT_UPDATED = "recurrent_updated"
    RECURRENT_DELETED = "recurrent_deleted"

    # Admin — users / roles / permissions
    USER_CREATED = "user_created"
    USER_UPDATED = "user_updated"
    USER_DELETED = "user_deleted"
    ROLE_CREATED = "role_created"
    ROLE_UPDATED = "role_updated"
    ROLE_DELETED = "role_deleted"
    PERMISSION_CREATED = "permission_created"
    PERMISSION_UPDATED = "permission_updated"
    PERMISSION_DELETED = "permission_deleted"
    PERMISSION_ASSIGNED = "permission_assigned"
    PERMISSION_REVOKED = "permission_revoked"


class AuditResource:
    ACCOUNT = "account"
    CATEGORY = "category"
    CATEGORY_GROUP = "category_group"
    TRANSACTION = "transaction"
    BUDGET = "budget"
    RECURRENT_TRANSACTION = "recurrent_transaction"
    USER = "user"
    ROLE = "role"
    PERMISSION = "permission"
    ROLE_PERMISSION = "role_permission"
    AUTH = "auth"
