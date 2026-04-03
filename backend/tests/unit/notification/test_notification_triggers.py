"""Unit tests for on-action notification triggers in transaction and account routers."""

from unittest.mock import MagicMock

from src.notification.constants import (
    LARGE_EXPENSE_THRESHOLD,
    NotificationCategory,
    NotificationType,
)


class TestNotifyTransaction:
    """Tests for _notify_transaction in transaction router."""

    async def _call(self, transaction, mock_uow):
        from src.notification.service import notify_transaction

        await notify_transaction(transaction, mock_uow)

    async def test_creates_income_received_via_category(
        self, mock_uow, settings_all_enabled, mock_transaction_income
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(mock_transaction_income, mock_uow)

        # Should have created an income notification
        calls = [
            c
            for c in mock_uow.notifications.create.call_args_list
            if c.kwargs.get("type") == NotificationType.INCOME_RECEIVED
        ]
        assert len(calls) == 1
        assert "$5,500.00" in calls[0].kwargs["title"]

    async def test_creates_income_received_via_category_group(
        self, mock_uow, settings_all_enabled
    ):
        """Income detected via category_group.treat_as_income (not category.treat_as_income)."""
        cat_group = MagicMock(treat_as_income=True)
        cat = MagicMock(treat_as_income=False, category_group=cat_group)
        txn = MagicMock(
            id=10, amount=3000, payee="Client", category=cat, recurrent_id=None
        )
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(txn, mock_uow)

        calls = [
            c
            for c in mock_uow.notifications.create.call_args_list
            if c.kwargs.get("type") == NotificationType.INCOME_RECEIVED
        ]
        assert len(calls) == 1

    async def test_skips_income_when_no_category(self, mock_uow, settings_all_enabled):
        txn = MagicMock(
            id=5, amount=1000, payee="Unknown", category=None, recurrent_id=None
        )
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled

        await self._call(txn, mock_uow)

        mock_uow.notifications.create.assert_not_called()

    async def test_skips_income_when_category_not_income(
        self, mock_uow, settings_all_enabled
    ):
        cat = MagicMock(
            treat_as_income=False, category_group=MagicMock(treat_as_income=False)
        )
        txn = MagicMock(
            id=6, amount=100, payee="Refund", category=cat, recurrent_id=None
        )
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled

        await self._call(txn, mock_uow)

        mock_uow.notifications.create.assert_not_called()

    async def test_creates_recurrent_fulfilled_notification(
        self, mock_uow, settings_all_enabled, mock_transaction_recurrent
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.recurrent_transactions.get_by_id.return_value = MagicMock(
            merchant="Netflix"
        )
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(mock_transaction_recurrent, mock_uow)

        calls = [
            c
            for c in mock_uow.notifications.create.call_args_list
            if c.kwargs.get("type") == NotificationType.RECURRENT_FULFILLED
        ]
        assert len(calls) == 1
        assert "Netflix" in calls[0].kwargs["title"]

    async def test_handles_recurrent_fetch_exception_silently(
        self, mock_uow, settings_all_enabled, mock_transaction_recurrent
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.recurrent_transactions.get_by_id.side_effect = Exception("Not found")

        # Should not raise
        await self._call(mock_transaction_recurrent, mock_uow)

    async def test_creates_large_expense_notification(
        self, mock_uow, settings_all_enabled, mock_transaction_large_expense
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(mock_transaction_large_expense, mock_uow)

        calls = [
            c
            for c in mock_uow.notifications.create.call_args_list
            if c.kwargs.get("type") == NotificationType.LARGE_EXPENSE
        ]
        assert len(calls) == 1
        assert "$750.00" in calls[0].kwargs["title"]
        assert "Expensive Store" in calls[0].kwargs["title"]

    async def test_large_expense_exactly_at_threshold_not_triggered(
        self, mock_uow, settings_all_enabled
    ):
        """Amount == -500 uses strict less-than, should NOT trigger."""
        cat = MagicMock(
            treat_as_income=False, category_group=MagicMock(treat_as_income=False)
        )
        txn = MagicMock(
            id=7,
            amount=-LARGE_EXPENSE_THRESHOLD,
            payee="Border",
            category=cat,
            recurrent_id=None,
        )
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled

        await self._call(txn, mock_uow)

        mock_uow.notifications.create.assert_not_called()

    async def test_large_expense_just_above_threshold_triggered(
        self, mock_uow, settings_all_enabled
    ):
        cat = MagicMock(
            treat_as_income=False, category_group=MagicMock(treat_as_income=False)
        )
        txn = MagicMock(
            id=8, amount=-500.01, payee="Store", category=cat, recurrent_id=None
        )
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(txn, mock_uow)

        calls = [
            c
            for c in mock_uow.notifications.create.call_args_list
            if c.kwargs.get("type") == NotificationType.LARGE_EXPENSE
        ]
        assert len(calls) == 1

    async def test_small_expense_not_triggered(self, mock_uow, settings_all_enabled):
        cat = MagicMock(
            treat_as_income=False, category_group=MagicMock(treat_as_income=False)
        )
        txn = MagicMock(
            id=9, amount=-50, payee="Coffee", category=cat, recurrent_id=None
        )
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled

        await self._call(txn, mock_uow)

        mock_uow.notifications.create.assert_not_called()

    async def test_income_and_recurrent_both_fire(self, mock_uow, settings_all_enabled):
        """A recurrent income transaction should fire both income_received and recurrent_fulfilled."""
        cat_group = MagicMock(treat_as_income=True)
        cat = MagicMock(treat_as_income=False, category_group=cat_group)
        txn = MagicMock(
            id=11, amount=5000, payee="Employer", category=cat, recurrent_id=99
        )
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.recurrent_transactions.get_by_id.return_value = MagicMock(
            merchant="Paycheck"
        )
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(txn, mock_uow)

        types_created = [
            c.kwargs["type"] for c in mock_uow.notifications.create.call_args_list
        ]
        assert NotificationType.INCOME_RECEIVED in types_created
        assert NotificationType.RECURRENT_FULFILLED in types_created


class TestNotifyAccount:
    """Tests for _notify_account in account router."""

    async def _call(self, mock_uow, account_id, account_name, notification_type):
        from src.account.router import _notify_account

        await _notify_account(mock_uow, account_id, account_name, notification_type)

    async def test_creates_account_created_notification(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(mock_uow, 1, "Main Checking", NotificationType.ACCOUNT_CREATED)

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.ACCOUNT_CREATED
        assert "Main Checking" in call_kwargs["title"]
        assert "created" in call_kwargs["title"]
        assert call_kwargs["reference_type"] == "account"
        assert call_kwargs["reference_id"] == 1

    async def test_creates_account_closed_notification(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(mock_uow, 2, "Old Savings", NotificationType.ACCOUNT_CLOSED)

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.ACCOUNT_CLOSED
        assert "closed" in call_kwargs["title"]

    async def test_creates_account_reopened_notification(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(
            mock_uow, 3, "Restored Account", NotificationType.ACCOUNT_REOPENED
        )

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.ACCOUNT_REOPENED
        assert "reopened" in call_kwargs["title"]

    async def test_special_characters_in_account_name(
        self, mock_uow, settings_all_enabled
    ):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(
            mock_uow, 4, "John's Account & Co.", NotificationType.ACCOUNT_CREATED
        )

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert "John's Account & Co." in call_kwargs["title"]

    async def test_category_is_account_event(self, mock_uow, settings_all_enabled):
        mock_uow.user_settings.get_by_user_id.return_value = settings_all_enabled
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        await self._call(mock_uow, 5, "Test", NotificationType.ACCOUNT_CREATED)

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["category"] == NotificationCategory.ACCOUNT_EVENT
