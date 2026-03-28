"""Unit tests for dashboard router helpers."""

from datetime import date
from unittest.mock import patch

from src.dashboard.router import _parse_month


class TestParseMonth:
    def test_valid_month_string(self):
        assert _parse_month("2024-03") == date(2024, 3, 1)

    def test_december(self):
        assert _parse_month("2024-12") == date(2024, 12, 1)

    def test_january(self):
        assert _parse_month("2025-01") == date(2025, 1, 1)

    def test_none_returns_current_month(self):
        fake_today = date(2024, 7, 20)
        with patch("src.dashboard.router.date") as mock_date:
            mock_date.today.return_value = fake_today
            mock_date.side_effect = lambda *a, **k: date(*a, **k)
            result = _parse_month(None)
        assert result == date(2024, 7, 1)
