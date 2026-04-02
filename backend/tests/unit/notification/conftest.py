from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest
from src.notification.constants import NotificationCategory, NotificationType


@pytest.fixture
def mock_uow():
    uow = AsyncMock()
    uow.notifications = AsyncMock()
    uow.user_settings = AsyncMock()
    uow.recurrent_transactions = AsyncMock()
    uow.recurrent_payments = AsyncMock()
    uow._tenant_id = 1
    return uow


@pytest.fixture
def settings_all_enabled():
    return MagicMock(
        notify_payment_reminders=True,
        notify_transaction_events=True,
        notify_budget_alerts=True,
        notify_account_events=True,
    )


@pytest.fixture
def settings_all_disabled():
    return MagicMock(
        notify_payment_reminders=False,
        notify_transaction_events=False,
        notify_budget_alerts=False,
        notify_account_events=False,
    )


@pytest.fixture
def mock_recurrent():
    """Active monthly recurrent transaction."""
    return MagicMock(
        id=1,
        merchant="Netflix",
        cadence="monthly",
        anchor_date=date(2026, 4, 15),
        expected_amount=-15.99,
        status="active",
        start_date=date(2024, 1, 1),
        end_date=None,
        category_id=10,
        account_id=1,
        tenant_id=1,
    )


@pytest.fixture
def mock_transaction_income():
    """Income transaction with income category."""
    cat_group = MagicMock(treat_as_income=True)
    cat = MagicMock(treat_as_income=False, category_group=cat_group)
    return MagicMock(
        id=1,
        amount=5500.0,
        payee="Employer Inc.",
        category=cat,
        recurrent_id=None,
        tenant_id=1,
    )


@pytest.fixture
def mock_transaction_large_expense():
    """Large expense transaction."""
    cat = MagicMock(treat_as_income=False, category_group=MagicMock(treat_as_income=False))
    return MagicMock(
        id=2,
        amount=-750.0,
        payee="Expensive Store",
        category=cat,
        recurrent_id=None,
        tenant_id=1,
    )


@pytest.fixture
def mock_transaction_recurrent():
    """Transaction linked to a recurrent item."""
    cat = MagicMock(treat_as_income=False, category_group=MagicMock(treat_as_income=False))
    return MagicMock(
        id=3,
        amount=-15.99,
        payee="Netflix",
        category=cat,
        recurrent_id=42,
        tenant_id=1,
    )
