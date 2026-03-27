"""Unit tests for dashboard service helper functions."""

from datetime import date
from types import SimpleNamespace

from src.dashboard.service import _is_income_category, _is_trackable, _month_range


def _make_transaction(category=None):
    return SimpleNamespace(category=category)


def _make_category(treat_as_income=False, hidden=False, category_group=None):
    return SimpleNamespace(
        treat_as_income=treat_as_income,
        hidden=hidden,
        category_group=category_group,
    )


def _make_group(treat_as_income=False, hidden=False):
    return SimpleNamespace(treat_as_income=treat_as_income, hidden=hidden)


# ---------------------------------------------------------------------------
# _month_range
# ---------------------------------------------------------------------------


class TestMonthRange:
    def test_january(self):
        assert _month_range(date(2024, 1, 15)) == (date(2024, 1, 1), date(2024, 1, 31))

    def test_february_non_leap(self):
        assert _month_range(date(2025, 2, 10)) == (date(2025, 2, 1), date(2025, 2, 28))

    def test_february_leap(self):
        assert _month_range(date(2024, 2, 10)) == (date(2024, 2, 1), date(2024, 2, 29))

    def test_april_30_days(self):
        assert _month_range(date(2024, 4, 20)) == (date(2024, 4, 1), date(2024, 4, 30))

    def test_december(self):
        assert _month_range(date(2024, 12, 5)) == (
            date(2024, 12, 1),
            date(2024, 12, 31),
        )

    def test_first_day_input(self):
        assert _month_range(date(2024, 6, 1)) == (date(2024, 6, 1), date(2024, 6, 30))


# ---------------------------------------------------------------------------
# _is_income_category
# ---------------------------------------------------------------------------


class TestIsIncomeCategory:
    def test_no_category_returns_false(self):
        txn = _make_transaction(category=None)
        assert _is_income_category(txn) is False

    def test_hidden_category_returns_false(self):
        cat = _make_category(treat_as_income=True, hidden=True)
        txn = _make_transaction(category=cat)
        assert _is_income_category(txn) is False

    def test_hidden_group_returns_false(self):
        group = _make_group(treat_as_income=True, hidden=True)
        cat = _make_category(treat_as_income=True, hidden=False, category_group=group)
        txn = _make_transaction(category=cat)
        assert _is_income_category(txn) is False

    def test_category_treat_as_income_true(self):
        group = _make_group(treat_as_income=False, hidden=False)
        cat = _make_category(treat_as_income=True, hidden=False, category_group=group)
        txn = _make_transaction(category=cat)
        assert _is_income_category(txn) is True

    def test_group_treat_as_income_true(self):
        group = _make_group(treat_as_income=True, hidden=False)
        cat = _make_category(treat_as_income=False, hidden=False, category_group=group)
        txn = _make_transaction(category=cat)
        assert _is_income_category(txn) is True

    def test_neither_income_returns_false(self):
        group = _make_group(treat_as_income=False, hidden=False)
        cat = _make_category(treat_as_income=False, hidden=False, category_group=group)
        txn = _make_transaction(category=cat)
        assert _is_income_category(txn) is False

    def test_no_group_category_income(self):
        cat = _make_category(treat_as_income=True, hidden=False, category_group=None)
        txn = _make_transaction(category=cat)
        assert _is_income_category(txn) is True

    def test_no_group_not_income(self):
        cat = _make_category(treat_as_income=False, hidden=False, category_group=None)
        txn = _make_transaction(category=cat)
        assert _is_income_category(txn) is False


# ---------------------------------------------------------------------------
# _is_trackable
# ---------------------------------------------------------------------------


class TestIsTrackable:
    def test_no_category_returns_true(self):
        txn = _make_transaction(category=None)
        assert _is_trackable(txn) is True

    def test_hidden_category_returns_false(self):
        cat = _make_category(hidden=True)
        txn = _make_transaction(category=cat)
        assert _is_trackable(txn) is False

    def test_hidden_group_returns_false(self):
        group = _make_group(hidden=True)
        cat = _make_category(hidden=False, category_group=group)
        txn = _make_transaction(category=cat)
        assert _is_trackable(txn) is False

    def test_visible_category_returns_true(self):
        group = _make_group(hidden=False)
        cat = _make_category(hidden=False, category_group=group)
        txn = _make_transaction(category=cat)
        assert _is_trackable(txn) is True

    def test_no_group_visible_category(self):
        cat = _make_category(hidden=False, category_group=None)
        txn = _make_transaction(category=cat)
        assert _is_trackable(txn) is True
