"""Unit tests for transaction domain schemas."""

from datetime import date

import pytest
from pydantic import ValidationError
from src.transaction.schemas import TransactionCreateIn, TransactionUpdateIn


class TestTransactionCreateIn:
    def test_valid_transaction(self):
        data = TransactionCreateIn(
            date=date(2024, 3, 15), payee="Landlord", amount=-1500.00, account_id=1
        )
        assert data.payee == "Landlord"
        assert data.amount == -1500.00
        assert data.currency == "USD"
        assert data.is_income is False
        assert data.category_id is None
        assert data.recurrent_id is None

    def test_income_transaction(self):
        data = TransactionCreateIn(
            date=date(2024, 3, 1),
            payee="ACME Corp",
            amount=5000.00,
            account_id=1,
            is_income=True,
            category_id=10,
        )
        assert data.is_income is True
        assert data.category_id == 10

    def test_empty_payee_rejected(self):
        with pytest.raises(ValidationError):
            TransactionCreateIn(
                date=date(2024, 1, 1), payee="", amount=100, account_id=1
            )

    def test_payee_too_long_rejected(self):
        with pytest.raises(ValidationError):
            TransactionCreateIn(
                date=date(2024, 1, 1), payee="x" * 256, amount=100, account_id=1
            )

    def test_notes_too_long_rejected(self):
        with pytest.raises(ValidationError):
            TransactionCreateIn(
                date=date(2024, 1, 1),
                payee="Test",
                amount=100,
                account_id=1,
                notes="x" * 1001,
            )


class TestTransactionUpdateIn:
    def test_all_none_by_default(self):
        data = TransactionUpdateIn()
        assert data.date is None
        assert data.payee is None
        assert data.amount is None

    def test_partial_update(self):
        data = TransactionUpdateIn(amount=200.0, notes="Updated")
        assert data.amount == 200.0
        assert data.notes == "Updated"
        assert data.payee is None
