"""Unit tests for dashboard service helper functions."""

from datetime import date

from src.dashboard.service import _month_range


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
