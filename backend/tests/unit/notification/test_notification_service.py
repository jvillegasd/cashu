"""Unit tests for notification service — create_notification function."""

from unittest.mock import MagicMock

import pytest
from src.notification.constants import (
    NOTIFICATION_ICONS,
    NotificationCategory,
    NotificationType,
)
from src.notification.service import create_notification


class TestCreateNotificationSuccess:
    """Tests for successful notification creation."""

    async def test_creates_notification_with_all_fields(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_tenant_id.return_value = settings_all_enabled
        mock_uow.notifications.find_by_dedup_key.return_value = None
        created = MagicMock(id=1)
        mock_uow.notifications.create.return_value = created

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=NotificationCategory.PAYMENT_REMINDER,
            type=NotificationType.PAYMENT_UPCOMING,
            title="Rent due tomorrow",
            message="Your rent is due on April 15",
            reference_type="recurrent_transaction",
            reference_id=42,
            dedup_key="payment_upcoming:42:2026-04-15",
        )

        assert result == created
        mock_uow.notifications.create.assert_called_once()
        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["title"] == "Rent due tomorrow"
        assert call_kwargs["message"] == "Your rent is due on April 15"
        assert call_kwargs["reference_type"] == "recurrent_transaction"
        assert call_kwargs["reference_id"] == 42
        assert call_kwargs["dedup_key"] == "payment_upcoming:42:2026-04-15"

    async def test_creates_notification_with_minimal_fields(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_tenant_id.return_value = settings_all_enabled
        created = MagicMock(id=2)
        mock_uow.notifications.create.return_value = created

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=NotificationCategory.ACCOUNT_EVENT,
            type=NotificationType.ACCOUNT_CREATED,
            title="Account created",
        )

        assert result == created
        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["message"] is None
        assert call_kwargs["reference_type"] is None
        assert call_kwargs["dedup_key"] is None

    async def test_allowed_when_no_user_settings(self, mock_uow):
        """No settings record → default allow (notification created)."""
        mock_uow.user_settings.get_by_tenant_id.return_value = None
        mock_uow.notifications.create.return_value = MagicMock(id=3)

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=NotificationCategory.TRANSACTION_EVENT,
            type=NotificationType.INCOME_RECEIVED,
            title="Income received",
        )

        assert result is not None
        mock_uow.notifications.create.assert_called_once()


class TestCreateNotificationPreferences:
    """Tests for user preference filtering."""

    @pytest.mark.parametrize(
        "category,pref_field",
        [
            (NotificationCategory.PAYMENT_REMINDER, "notify_payment_reminders"),
            (NotificationCategory.TRANSACTION_EVENT, "notify_transaction_events"),
            (NotificationCategory.BUDGET_ALERT, "notify_budget_alerts"),
            (NotificationCategory.ACCOUNT_EVENT, "notify_account_events"),
        ],
    )
    async def test_suppressed_when_preference_disabled(
        self, mock_uow, category, pref_field
    ):
        settings = MagicMock(**{pref_field: False})
        mock_uow.user_settings.get_by_tenant_id.return_value = settings

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=category,
            type=NotificationType.PAYMENT_UPCOMING,
            title="Test",
        )

        assert result is None
        mock_uow.notifications.create.assert_not_called()

    @pytest.mark.parametrize(
        "category,pref_field",
        [
            (NotificationCategory.PAYMENT_REMINDER, "notify_payment_reminders"),
            (NotificationCategory.TRANSACTION_EVENT, "notify_transaction_events"),
            (NotificationCategory.BUDGET_ALERT, "notify_budget_alerts"),
            (NotificationCategory.ACCOUNT_EVENT, "notify_account_events"),
        ],
    )
    async def test_allowed_when_preference_enabled(
        self, mock_uow, category, pref_field
    ):
        settings = MagicMock(**{pref_field: True})
        mock_uow.user_settings.get_by_tenant_id.return_value = settings
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=category,
            type=NotificationType.PAYMENT_UPCOMING,
            title="Test",
        )

        assert result is not None


class TestCreateNotificationDedup:
    """Tests for deduplication logic."""

    async def test_dedup_returns_none_when_key_exists(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_tenant_id.return_value = settings_all_enabled
        mock_uow.notifications.find_by_dedup_key.return_value = MagicMock(id=99)

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=NotificationCategory.PAYMENT_REMINDER,
            type=NotificationType.PAYMENT_UPCOMING,
            title="Duplicate",
            dedup_key="payment_upcoming:1:2026-04-15",
        )

        assert result is None
        mock_uow.notifications.create.assert_not_called()

    async def test_dedup_skipped_when_key_is_none(self, mock_uow, settings_all_enabled):
        mock_uow.user_settings.get_by_tenant_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=NotificationCategory.TRANSACTION_EVENT,
            type=NotificationType.INCOME_RECEIVED,
            title="Income",
            dedup_key=None,
        )

        assert result is not None
        mock_uow.notifications.find_by_dedup_key.assert_not_called()

    async def test_dedup_allows_when_key_not_found(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_tenant_id.return_value = settings_all_enabled
        mock_uow.notifications.find_by_dedup_key.return_value = None
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        result = await create_notification(
            mock_uow,
            tenant_id=1,
            category=NotificationCategory.BUDGET_ALERT,
            type=NotificationType.CATEGORY_OVERSPENT,
            title="Overspent",
            dedup_key="category_overspent:5:2026-04-01",
        )

        assert result is not None


class TestCreateNotificationIconMapping:
    """Tests for icon/color mapping from notification type."""

    @pytest.mark.parametrize("ntype", list(NotificationType))
    async def test_icon_mapped_for_all_types(
        self, mock_uow, settings_all_enabled, ntype
    ):
        mock_uow.user_settings.get_by_tenant_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        # Map type to its category
        type_category = {
            NotificationType.PAYMENT_UPCOMING: NotificationCategory.PAYMENT_REMINDER,
            NotificationType.PAYMENT_OVERDUE: NotificationCategory.PAYMENT_REMINDER,
            NotificationType.INCOME_RECEIVED: NotificationCategory.TRANSACTION_EVENT,
            NotificationType.RECURRENT_FULFILLED: NotificationCategory.TRANSACTION_EVENT,
            NotificationType.LARGE_EXPENSE: NotificationCategory.TRANSACTION_EVENT,
            NotificationType.CATEGORY_OVERSPENT: NotificationCategory.BUDGET_ALERT,
            NotificationType.UTILIZATION_80: NotificationCategory.BUDGET_ALERT,
            NotificationType.UTILIZATION_100: NotificationCategory.BUDGET_ALERT,
            NotificationType.ACCOUNT_CREATED: NotificationCategory.ACCOUNT_EVENT,
            NotificationType.ACCOUNT_CLOSED: NotificationCategory.ACCOUNT_EVENT,
            NotificationType.ACCOUNT_REOPENED: NotificationCategory.ACCOUNT_EVENT,
        }

        await create_notification(
            mock_uow,
            tenant_id=1,
            category=type_category[ntype],
            type=ntype,
            title="Test",
        )

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        expected_icon, expected_color = NOTIFICATION_ICONS[ntype]
        assert call_kwargs["icon"] == expected_icon
        assert call_kwargs["icon_color"] == expected_color

    async def test_icon_default_when_type_unknown(self, mock_uow, settings_all_enabled):
        mock_uow.user_settings.get_by_tenant_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await create_notification(
            mock_uow,
            tenant_id=1,
            category=NotificationCategory.ACCOUNT_EVENT,
            type="totally_unknown_type",
            title="Test",
        )

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["icon"] == "info"
        assert call_kwargs["icon_color"] == "text-on-surface-variant"
