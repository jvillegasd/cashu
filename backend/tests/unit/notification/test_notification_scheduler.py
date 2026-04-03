"""Unit tests for notification scheduler — payment reminders and budget alerts."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from src.notification.constants import NotificationType
from src.notification.scheduler import _check_budget_alerts, _check_payment_reminders


class TestCheckPaymentReminders:
    """Tests for _check_payment_reminders scheduled job."""

    async def test_creates_upcoming_notification_tomorrow(self, mock_uow):
        today = date(2026, 4, 14)
        rec = MagicMock(
            id=1,
            merchant="Netflix",
            cadence="monthly",
            anchor_date=date(2026, 4, 15),
            status="active",
            end_date=None,
            expected_amount=-15.99,
        )
        mock_uow.recurrent_transactions.find_all.return_value = MagicMock(items=[rec])
        mock_uow.user_settings.get_by_user_id.return_value = MagicMock(
            notify_payment_reminders=True
        )
        mock_uow.notifications.find_by_dedup_key.return_value = None
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        with patch("src.notification.scheduler.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            await _check_payment_reminders(mock_uow, 1)

        mock_uow.notifications.create.assert_called_once()
        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert "tomorrow" in call_kwargs["title"]
        assert call_kwargs["dedup_key"] == "payment_upcoming:1:2026-04-15"

    async def test_creates_upcoming_notification_in_3_days(self, mock_uow):
        today = date(2026, 4, 12)
        rec = MagicMock(
            id=2,
            merchant="Spotify",
            cadence="monthly",
            anchor_date=date(2026, 4, 15),
            status="active",
            end_date=None,
            expected_amount=-10.99,
        )
        mock_uow.recurrent_transactions.find_all.return_value = MagicMock(items=[rec])
        mock_uow.user_settings.get_by_user_id.return_value = MagicMock(
            notify_payment_reminders=True
        )
        mock_uow.notifications.find_by_dedup_key.return_value = None
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        with patch("src.notification.scheduler.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            await _check_payment_reminders(mock_uow, 1)

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert "in 3 days" in call_kwargs["title"]

    async def test_creates_overdue_notification_when_unpaid(self, mock_uow):
        today = date(2026, 4, 17)
        rec = MagicMock(
            id=3,
            merchant="Rent",
            cadence="monthly",
            anchor_date=date(2026, 4, 15),
            status="active",
            end_date=None,
            expected_amount=-1500.0,
        )
        mock_uow.recurrent_transactions.find_all.return_value = MagicMock(items=[rec])
        mock_uow.recurrent_payments.find_one_by_cycle.return_value = None
        mock_uow.user_settings.get_by_user_id.return_value = MagicMock(
            notify_payment_reminders=True
        )
        mock_uow.notifications.find_by_dedup_key.return_value = None
        mock_uow.notifications.create.return_value = MagicMock(id=1)

        with patch("src.notification.scheduler.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            await _check_payment_reminders(mock_uow, 1)

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert "overdue" in call_kwargs["title"]
        assert call_kwargs["type"] == NotificationType.PAYMENT_OVERDUE

    async def test_skips_overdue_when_already_paid(self, mock_uow):
        today = date(2026, 4, 17)
        rec = MagicMock(
            id=4,
            merchant="Netflix",
            cadence="monthly",
            anchor_date=date(2026, 4, 15),
            status="active",
            end_date=None,
            expected_amount=-15.99,
        )
        mock_uow.recurrent_transactions.find_all.return_value = MagicMock(items=[rec])
        mock_uow.recurrent_payments.find_one_by_cycle.return_value = MagicMock(id=99)

        with patch("src.notification.scheduler.date") as mock_date:
            mock_date.today.return_value = today
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            await _check_payment_reminders(mock_uow, 1)

        mock_uow.notifications.create.assert_not_called()

    async def test_skips_inactive_recurrent(self, mock_uow):
        """Inactive recurrents are filtered at query level (status=active filter)."""
        mock_uow.recurrent_transactions.find_all.return_value = MagicMock(items=[])

        with patch("src.notification.scheduler.date") as mock_date:
            mock_date.today.return_value = date(2026, 4, 14)
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            await _check_payment_reminders(mock_uow, 1)

        mock_uow.notifications.create.assert_not_called()
        # Verify the query used status=active filter
        call_kwargs = mock_uow.recurrent_transactions.find_all.call_args.kwargs
        filters = call_kwargs.get("filters", [])
        assert any(f.value == "active" for f in filters)

    async def test_skips_expired_recurrent(self, mock_uow):
        rec = MagicMock(
            status="active",
            end_date=date(2026, 3, 31),
            cadence="monthly",
            anchor_date=date(2026, 3, 15),
        )
        mock_uow.recurrent_transactions.find_all.return_value = MagicMock(items=[rec])

        with patch("src.notification.scheduler.date") as mock_date:
            mock_date.today.return_value = date(2026, 4, 14)
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            await _check_payment_reminders(mock_uow, 1)

        mock_uow.notifications.create.assert_not_called()

    async def test_empty_recurrents_list(self, mock_uow):
        mock_uow.recurrent_transactions.find_all.return_value = MagicMock(items=[])

        with patch("src.notification.scheduler.date") as mock_date:
            mock_date.today.return_value = date(2026, 4, 14)
            mock_date.side_effect = lambda *a, **kw: date(*a, **kw)
            await _check_payment_reminders(mock_uow, 1)

        mock_uow.notifications.create.assert_not_called()


def _make_budget_category(
    cat_id: int,
    name: str,
    is_income: bool,
    budgeted: float,
    activity: float,
    budget_id: int | None = 1,
) -> SimpleNamespace:
    available = budgeted + activity
    return SimpleNamespace(
        category=SimpleNamespace(id=cat_id, name=name, is_income=is_income),
        totals=SimpleNamespace(
            budget_id=budget_id,
            budgeted=budgeted,
            activity=activity,
            available=available,
            recurring_activity=0,
            other_activity=activity,
        ),
    )


class TestCheckBudgetAlerts:
    """Tests for _check_budget_alerts scheduled job."""

    async def _run_with_categories(
        self, mock_uow, categories, *, warning_pct=80, critical_pct=100
    ):
        summary = SimpleNamespace(categories=categories)
        with patch(
            "src.budget_allocation.service.get_budget_summary",
            new_callable=AsyncMock,
            return_value=summary,
        ):
            mock_uow.user_settings.get_by_user_id.return_value = MagicMock(
                notify_budget_alerts=True,
                budget_alert_threshold_warning=warning_pct,
                budget_alert_threshold_critical=critical_pct,
            )
            mock_uow.notifications.find_by_dedup_key.return_value = None
            mock_uow.notifications.create.return_value = MagicMock(id=1)
            await _check_budget_alerts(mock_uow, 1)

    async def test_creates_overspent_notification(self, mock_uow):
        cat = _make_budget_category(5, "Dining", False, budgeted=200, activity=-250)
        await self._run_with_categories(mock_uow, [cat])

        mock_uow.notifications.create.assert_called_once()
        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert "Dining" in call_kwargs["title"]
        assert "overspent" in call_kwargs["title"]
        assert call_kwargs["type"] == NotificationType.CATEGORY_OVERSPENT

    async def test_skips_income_categories(self, mock_uow):
        cat = _make_budget_category(1, "Salary", True, budgeted=5000, activity=-6000)
        await self._run_with_categories(mock_uow, [cat])

        mock_uow.notifications.create.assert_not_called()

    async def test_creates_utilization_100_notification(self, mock_uow):
        cat = _make_budget_category(6, "Groceries", False, budgeted=500, activity=-500)
        await self._run_with_categories(mock_uow, [cat])

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.UTILIZATION_CRITICAL
        assert "fully used" in call_kwargs["title"]

    async def test_creates_utilization_80_notification(self, mock_uow):
        cat = _make_budget_category(
            7, "Entertainment", False, budgeted=100, activity=-85
        )
        await self._run_with_categories(mock_uow, [cat])

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.UTILIZATION_WARNING
        assert "85%" in call_kwargs["title"]

    async def test_skips_below_80_utilization(self, mock_uow):
        cat = _make_budget_category(8, "Gas", False, budgeted=200, activity=-100)
        await self._run_with_categories(mock_uow, [cat])

        mock_uow.notifications.create.assert_not_called()

    async def test_handles_zero_budgeted_amount(self, mock_uow):
        """Zero budgeted → no division by zero, no notification."""
        cat = _make_budget_category(9, "Misc", False, budgeted=0, activity=-50)
        await self._run_with_categories(mock_uow, [cat])

        mock_uow.notifications.create.assert_not_called()

    async def test_empty_budget_summary(self, mock_uow):
        await self._run_with_categories(mock_uow, [])

        mock_uow.notifications.create.assert_not_called()

    async def test_utilization_100_takes_precedence_over_80(self, mock_uow):
        """At exactly 100%, should fire utilization_100, not 80."""
        cat = _make_budget_category(10, "Housing", False, budgeted=1500, activity=-1500)
        await self._run_with_categories(mock_uow, [cat])

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.UTILIZATION_CRITICAL

    async def test_overspent_takes_precedence_over_utilization(self, mock_uow):
        """When available < 0, should fire overspent, not utilization."""
        cat = _make_budget_category(11, "Transport", False, budgeted=100, activity=-150)
        await self._run_with_categories(mock_uow, [cat])

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.CATEGORY_OVERSPENT

    async def test_custom_warning_threshold(self, mock_uow):
        """Custom warning at 50% — 60% utilization should trigger warning."""
        cat = _make_budget_category(12, "Food", False, budgeted=200, activity=-120)
        await self._run_with_categories(
            mock_uow, [cat], warning_pct=50, critical_pct=90
        )

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.UTILIZATION_WARNING
        assert "60%" in call_kwargs["title"]

    async def test_custom_critical_threshold(self, mock_uow):
        """Custom critical at 90% — 95% utilization should trigger critical."""
        cat = _make_budget_category(13, "Transport", False, budgeted=100, activity=-95)
        await self._run_with_categories(
            mock_uow, [cat], warning_pct=50, critical_pct=90
        )

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.UTILIZATION_CRITICAL

    async def test_custom_thresholds_below_warning_no_notification(self, mock_uow):
        """At 40% with warning set to 50%, should not trigger."""
        cat = _make_budget_category(14, "Misc", False, budgeted=100, activity=-40)
        await self._run_with_categories(
            mock_uow, [cat], warning_pct=50, critical_pct=90
        )

        mock_uow.notifications.create.assert_not_called()

    async def test_defaults_when_no_settings(self, mock_uow):
        """When user has no settings, use defaults (80/100)."""
        cat = _make_budget_category(15, "Groceries", False, budgeted=500, activity=-425)
        summary = SimpleNamespace(categories=[cat])
        with patch(
            "src.budget_allocation.service.get_budget_summary",
            new_callable=AsyncMock,
            return_value=summary,
        ):
            mock_uow.user_settings.get_by_user_id.return_value = None
            mock_uow.notifications.find_by_dedup_key.return_value = None
            mock_uow.notifications.create.return_value = MagicMock(id=1)
            await _check_budget_alerts(mock_uow, 1)

        call_kwargs = mock_uow.notifications.create.call_args.kwargs
        assert call_kwargs["type"] == NotificationType.UTILIZATION_WARNING
        assert "85%" in call_kwargs["title"]
