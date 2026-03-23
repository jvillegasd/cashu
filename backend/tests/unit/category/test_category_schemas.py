"""Unit tests for category domain schemas."""

import pytest
from pydantic import ValidationError
from src.category.schemas import (
    CategoryCreateIn,
    CategoryGroupCreateIn,
    CategoryGroupUpdateIn,
    CategoryUpdateIn,
)


class TestCategoryGroupCreateIn:
    def test_minimal(self):
        data = CategoryGroupCreateIn(name="Housing")
        assert data.name == "Housing"
        assert data.description == ""
        assert data.treat_as_income is False
        assert data.hidden is False

    def test_all_fields(self):
        data = CategoryGroupCreateIn(
            name="Income",
            description="All income sources",
            treat_as_income=True,
            hidden=False,
        )
        assert data.treat_as_income is True

    def test_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            CategoryGroupCreateIn(name="")

    def test_description_too_long_rejected(self):
        with pytest.raises(ValidationError):
            CategoryGroupCreateIn(name="Test", description="x" * 501)


class TestCategoryCreateIn:
    def test_minimal(self):
        data = CategoryCreateIn(name="Rent")
        assert data.category_group_id is None
        assert data.treat_as_income is False

    def test_with_group(self):
        data = CategoryCreateIn(name="Rent", category_group_id=1)
        assert data.category_group_id == 1

    def test_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            CategoryCreateIn(name="")


class TestCategoryGroupUpdateIn:
    def test_all_none_by_default(self):
        data = CategoryGroupUpdateIn()
        assert data.name is None
        assert data.treat_as_income is None

    def test_partial_update(self):
        data = CategoryGroupUpdateIn(hidden=True)
        assert data.hidden is True
        assert data.name is None


class TestCategoryUpdateIn:
    def test_partial_update(self):
        data = CategoryUpdateIn(name="Groceries", category_group_id=2)
        assert data.name == "Groceries"
        assert data.category_group_id == 2
        assert data.hidden is None
