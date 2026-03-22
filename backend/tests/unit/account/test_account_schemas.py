"""Unit tests for account domain schemas."""

import pytest
from pydantic import ValidationError
from src.account.schemas import AccountCreateIn, AccountUpdateIn


class TestAccountCreateIn:
    def test_valid_account(self):
        data = AccountCreateIn(name="Main Checking", type="cash")
        assert data.name == "Main Checking"
        assert data.type == "cash"
        assert data.balance == 0
        assert data.currency == "USD"
        assert data.status == "active"

    def test_all_fields(self):
        data = AccountCreateIn(
            name="Visa", type="credit", balance=-500.50, currency="EUR", status="closed"
        )
        assert data.balance == -500.50
        assert data.currency == "EUR"
        assert data.status == "closed"

    def test_invalid_type_rejected(self):
        with pytest.raises(ValidationError):
            AccountCreateIn(name="Bad", type="checking")

    def test_invalid_status_rejected(self):
        with pytest.raises(ValidationError):
            AccountCreateIn(name="Bad", type="cash", status="frozen")

    def test_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            AccountCreateIn(name="", type="cash")

    def test_name_too_long_rejected(self):
        with pytest.raises(ValidationError):
            AccountCreateIn(name="x" * 256, type="cash")

    def test_each_valid_type(self):
        for t in ("cash", "credit", "investment", "loan"):
            data = AccountCreateIn(name="Test", type=t)
            assert data.type == t


class TestAccountUpdateIn:
    def test_all_none_by_default(self):
        data = AccountUpdateIn()
        assert data.name is None
        assert data.type is None
        assert data.balance is None

    def test_partial_update(self):
        data = AccountUpdateIn(name="Renamed", balance=100.0)
        assert data.name == "Renamed"
        assert data.balance == 100.0
        assert data.type is None

    def test_invalid_type_rejected(self):
        with pytest.raises(ValidationError):
            AccountUpdateIn(type="savings")
