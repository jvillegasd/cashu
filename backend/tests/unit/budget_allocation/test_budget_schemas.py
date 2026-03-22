"""Unit tests for budget allocation domain schemas."""

from datetime import date

import pytest
from pydantic import ValidationError
from src.budget_allocation.schemas import BudgetCreateIn, BudgetUpdateIn, BudgetCopyIn


class TestBudgetCreateIn:
    def test_valid_budget(self):
        data = BudgetCreateIn(month=date(2024, 3, 1), category_id=1)
        assert data.budgeted == 0
        assert data.category_id == 1

    def test_with_budgeted_amount(self):
        data = BudgetCreateIn(month=date(2024, 3, 1), budgeted=500.0, category_id=1)
        assert data.budgeted == 500.0

    def test_missing_category_rejected(self):
        with pytest.raises(ValidationError):
            BudgetCreateIn(month=date(2024, 3, 1))


class TestBudgetUpdateIn:
    def test_all_none_by_default(self):
        data = BudgetUpdateIn()
        assert data.budgeted is None
        assert data.activity is None
        assert data.available is None

    def test_partial_update(self):
        data = BudgetUpdateIn(budgeted=750.0)
        assert data.budgeted == 750.0
        assert data.activity is None


class TestBudgetCopyIn:
    def test_valid_copy(self):
        data = BudgetCopyIn(
            source_month=date(2024, 2, 1),
            target_month=date(2024, 3, 1),
        )
        assert data.overwrite is False

    def test_with_overwrite(self):
        data = BudgetCopyIn(
            source_month=date(2024, 2, 1),
            target_month=date(2024, 3, 1),
            overwrite=True,
        )
        assert data.overwrite is True
