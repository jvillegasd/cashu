from enum import Enum


class NotificationCategory(str, Enum):
    PAYMENT_REMINDER = "payment_reminder"
    TRANSACTION_EVENT = "transaction_event"
    BUDGET_ALERT = "budget_alert"
    ACCOUNT_EVENT = "account_event"


class NotificationType(str, Enum):
    PAYMENT_UPCOMING = "payment_upcoming"
    PAYMENT_OVERDUE = "payment_overdue"
    INCOME_RECEIVED = "income_received"
    RECURRENT_FULFILLED = "recurrent_fulfilled"
    LARGE_EXPENSE = "large_expense"
    CATEGORY_OVERSPENT = "category_overspent"
    UTILIZATION_WARNING = "utilization_warning"
    UTILIZATION_CRITICAL = "utilization_critical"
    ACCOUNT_CREATED = "account_created"
    ACCOUNT_CLOSED = "account_closed"
    ACCOUNT_REOPENED = "account_reopened"


class ReferenceType:
    RECURRENT_TRANSACTION = "recurrent_transaction"
    BUDGET = "budget"
    TRANSACTION = "transaction"
    ACCOUNT = "account"


# Map category enum to user_setting column name
CATEGORY_PREF_MAP: dict[str, str] = {
    NotificationCategory.PAYMENT_REMINDER: "notify_payment_reminders",
    NotificationCategory.TRANSACTION_EVENT: "notify_transaction_events",
    NotificationCategory.BUDGET_ALERT: "notify_budget_alerts",
    NotificationCategory.ACCOUNT_EVENT: "notify_account_events",
}

# Default icon when notification type is not mapped
DEFAULT_NOTIFICATION_ICON: tuple[str, str] = ("info", "text-on-surface-variant")

# Type → (icon, icon_color)
NOTIFICATION_ICONS: dict[str, tuple[str, str]] = {
    NotificationType.PAYMENT_UPCOMING: ("schedule", "text-primary-container"),
    NotificationType.PAYMENT_OVERDUE: ("warning", "text-error"),
    NotificationType.INCOME_RECEIVED: (
        "check_circle",
        "text-on-tertiary-fixed-variant",
    ),
    NotificationType.RECURRENT_FULFILLED: ("autorenew", "text-primary-container"),
    NotificationType.LARGE_EXPENSE: ("trending_down", "text-error"),
    NotificationType.CATEGORY_OVERSPENT: ("error", "text-error"),
    NotificationType.UTILIZATION_WARNING: (
        "trending_up",
        "text-on-tertiary-fixed-variant",
    ),
    NotificationType.UTILIZATION_CRITICAL: ("warning", "text-error"),
    NotificationType.ACCOUNT_CREATED: (
        "account_balance",
        "text-primary-container",
    ),
    NotificationType.ACCOUNT_CLOSED: ("lock", "text-on-surface-variant"),
    NotificationType.ACCOUNT_REOPENED: (
        "lock_open",
        "text-on-tertiary-fixed-variant",
    ),
}

LARGE_EXPENSE_THRESHOLD: float = 500.0

NOTIFICATION_RETENTION_DAYS: int = 90

DEFAULT_BUDGET_ALERT_WARNING_PCT: int = 80
DEFAULT_BUDGET_ALERT_CRITICAL_PCT: int = 100

PAYMENT_REMINDER_DAYS_AHEAD: int = 3
TOMORROW_THRESHOLD: int = 1

SCHEDULER_USER_BATCH_SIZE: int = 1000
SCHEDULER_RECURRENT_BATCH_SIZE: int = 100

MANAGE_NOTIFICATIONS_PERMISSION = "manage_notifications"
