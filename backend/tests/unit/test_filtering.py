"""Unit tests for the filtering system (QueryFilter, FilterField, BaseFilterSet)."""

from datetime import date
from typing import ClassVar

import pytest
from src.account.dependencies import AccountFilterSet
from src.constants import BRACKET_OPERATORS
from src.recurrent.dependencies import RecurrentTransactionFilterSet
from src.schemas import BaseFilterSet, FilterField, QueryFilter
from src.transaction.schemas import TransactionFilterSet

# ---------------------------------------------------------------------------
# QueryFilter.parse_value
# ---------------------------------------------------------------------------


class TestQueryFilterParseValue:
    def _parse(self, value):
        """Create a QueryFilter and return the parsed value."""
        qf = QueryFilter(
            field_name="test",
            operation=BRACKET_OPERATORS["[eq]"],
            value=value,
        )
        return qf.value

    def test_integer_string(self):
        assert self._parse("42") == 42

    def test_float_string(self):
        assert self._parse("3.14") == 3.14

    def test_date_string(self):
        assert self._parse("2024-03-15") == date(2024, 3, 15)

    def test_bool_true(self):
        assert self._parse("true") is True

    def test_bool_false(self):
        assert self._parse("false") is False

    def test_list_of_ints(self):
        assert self._parse("[1,2,3]") == [1, 2, 3]

    def test_plain_string_unchanged(self):
        assert self._parse("hello") == "hello"

    def test_non_string_passthrough(self):
        assert self._parse(42) == 42

    def test_quoted_string_stripped(self):
        assert self._parse('"hello"') == "hello"

    def test_negative_number_as_float(self):
        assert self._parse("-100.5") == -100.5


# ---------------------------------------------------------------------------
# FilterField
# ---------------------------------------------------------------------------


class TestFilterField:
    def test_default_operator_not_in_allowed_raises(self):
        with pytest.raises(ValueError, match="must be in allowed_operators"):
            FilterField(
                field_name="x",
                allowed_operators=["[eq]"],
                default_operator="[ne]",
            )

    def test_valid_construction(self):
        ff = FilterField(
            field_name="x",
            allowed_operators=["[eq]", "[ne]"],
            default_operator="[ne]",
        )
        assert ff.field_name == "x"
        assert ff.default_operator == "[ne]"

    def test_defaults(self):
        ff = FilterField(field_name="x")
        assert ff.allowed_operators == ["[eq]"]
        assert ff.default_operator == "[eq]"
        assert ff.relation_table_name is None


# ---------------------------------------------------------------------------
# BaseFilterSet
# ---------------------------------------------------------------------------


class TestBaseFilterSet:
    def test_get_filter_fields(self):
        class TestFS(BaseFilterSet):
            name: ClassVar[FilterField] = FilterField(
                field_name="name", allowed_operators=["[eq]", "[ilike]"]
            )
            status: ClassVar[FilterField] = FilterField(field_name="status")

        fields = TestFS.get_filter_fields()
        assert "name" in fields
        assert "status" in fields
        assert len(fields) == 2

    def test_get_field_by_query_param_exact(self):
        class TestFS(BaseFilterSet):
            name: ClassVar[FilterField] = FilterField(field_name="name")

        result = TestFS.get_field_by_query_param("name")
        assert result is not None
        assert result.field_name == "name"

    def test_get_field_by_query_param_with_operator(self):
        class TestFS(BaseFilterSet):
            name: ClassVar[FilterField] = FilterField(field_name="name")

        result = TestFS.get_field_by_query_param("name[ilike]")
        assert result is not None
        assert result.field_name == "name"

    def test_get_field_by_query_param_unknown(self):
        class TestFS(BaseFilterSet):
            name: ClassVar[FilterField] = FilterField(field_name="name")

        assert TestFS.get_field_by_query_param("nonexistent") is None


# ---------------------------------------------------------------------------
# Domain FilterSet definitions
# ---------------------------------------------------------------------------


class TestTransactionFilterSet:
    def test_fields_defined(self):
        fields = TransactionFilterSet.get_filter_fields()
        expected = {
            "date",
            "payee",
            "account_id",
            "category_id",
            "recurrent_id",
            "amount",
        }
        assert set(fields.keys()) == expected

    def test_recurrent_id_allows_is_null(self):
        fields = TransactionFilterSet.get_filter_fields()
        assert "[is_null]" in fields["recurrent_id"].allowed_operators
        assert "[is_not_null]" in fields["recurrent_id"].allowed_operators

    def test_date_allows_range_operators(self):
        fields = TransactionFilterSet.get_filter_fields()
        for op in ["[ge]", "[le]", "[gt]", "[lt]"]:
            assert op in fields["date"].allowed_operators


class TestRecurrentTransactionFilterSet:
    def test_fields_defined(self):
        fields = RecurrentTransactionFilterSet.get_filter_fields()
        expected = {
            "merchant",
            "cadence",
            "status",
            "category_id",
            "account_id",
            "anchor_date",
        }
        assert set(fields.keys()) == expected

    def test_cadence_allows_in(self):
        fields = RecurrentTransactionFilterSet.get_filter_fields()
        assert "[in]" in fields["cadence"].allowed_operators


class TestAccountFilterSet:
    def test_fields_defined(self):
        fields = AccountFilterSet.get_filter_fields()
        expected = {"name", "type", "status", "currency", "is_default"}
        assert set(fields.keys()) == expected

    def test_type_allows_in(self):
        fields = AccountFilterSet.get_filter_fields()
        assert "[in]" in fields["type"].allowed_operators
