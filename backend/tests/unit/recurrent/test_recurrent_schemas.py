"""Unit tests for recurrent transaction domain schemas."""

from datetime import date

import pytest
from pydantic import ValidationError
from src.recurrent.schemas import (
    RecurrentTransactionCreateIn,
    RecurrentTransactionUpdateIn,
)


class TestRecurrentTransactionCreateIn:
    def test_valid_monthly(self):
        data = RecurrentTransactionCreateIn(
            merchant="Netflix",
            cadence="monthly",
            anchor_date=date(2024, 4, 15),
            expected_amount=15.99,
            category_id=1,
            account_id=1,
            start_date=date(2024, 4, 1),
        )
        assert data.merchant == "Netflix"
        assert data.cadence == "monthly"
        assert data.status == "active"

    def test_all_cadences(self):
        for c in ("weekly", "monthly", "quarterly", "yearly"):
            data = RecurrentTransactionCreateIn(
                merchant="Test",
                cadence=c,
                anchor_date=date(2024, 1, 1),
                expected_amount=10,
                category_id=1,
                account_id=1,
                start_date=date(2024, 1, 1),
            )
            assert data.cadence == c

    def test_invalid_cadence_rejected(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="Test",
                cadence="daily",
                anchor_date=date(2024, 1, 1),
                expected_amount=10,
                category_id=1,
                account_id=1,
                start_date=date(2024, 1, 1),
            )

    def test_invalid_status_rejected(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="Test",
                cadence="monthly",
                anchor_date=date(2024, 1, 1),
                expected_amount=10,
                category_id=1,
                account_id=1,
                start_date=date(2024, 1, 1),
                status="cancelled",
            )

    def test_empty_merchant_rejected(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="",
                cadence="monthly",
                anchor_date=date(2024, 1, 1),
                expected_amount=10,
                category_id=1,
                account_id=1,
                start_date=date(2024, 1, 1),
            )

    def test_start_date_required(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="Test",
                cadence="monthly",
                anchor_date=date(2024, 1, 1),
                expected_amount=10,
                category_id=1,
                account_id=1,
            )

    def test_category_and_account_required(self):
        with pytest.raises(ValidationError):
            RecurrentTransactionCreateIn(
                merchant="Test",
                cadence="monthly",
                anchor_date=date(2024, 1, 1),
                expected_amount=10,
                start_date=date(2024, 1, 1),
            )

    def test_optional_fields(self):
        data = RecurrentTransactionCreateIn(
            merchant="Rent",
            cadence="monthly",
            anchor_date=date(2024, 4, 1),
            expected_amount=1500,
            category_id=5,
            account_id=1,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 12, 1),
        )
        assert data.category_id == 5
        assert data.start_date == date(2024, 1, 1)
        assert data.end_date == date(2024, 12, 1)


class TestRecurrentTransactionUpdateIn:
    def test_all_none_by_default(self):
        data = RecurrentTransactionUpdateIn()
        assert data.merchant is None
        assert data.cadence is None

    def test_partial_update(self):
        data = RecurrentTransactionUpdateIn(expected_amount=20.0, status="pending")
        assert data.expected_amount == 20.0
        assert data.status == "pending"
