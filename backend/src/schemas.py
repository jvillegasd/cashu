import html
import json
from collections.abc import Callable
from datetime import date, datetime
from typing import Annotated, Any, Optional
from zoneinfo import ZoneInfo

from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, PlainSerializer, field_validator
from src.utils import string_is_date, string_is_float, string_is_list


def convert_datetime_to_utc_str(dt: datetime) -> str:
    if not dt.tzinfo:
        dt = dt.replace(tzinfo=ZoneInfo("UTC"))

    return dt.strftime("%Y-%m-%dT%H:%M:%S%z")


UTCDatetime = Annotated[datetime, PlainSerializer(convert_datetime_to_utc_str)]


class Schema(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )

    def serializable_dict(self, **kwargs):
        """Return a dict which contains only serializable fields."""
        default_dict = self.model_dump()

        return jsonable_encoder(default_dict)


class QueryFilter(BaseModel):
    field_name: str
    operation: Callable[..., Any]
    value: Any
    relation_table_name: str | None = None

    @field_validator("value", mode="before")
    def parse_value(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.replace('"', "")
            if value.isdigit():
                return int(value)
            elif string_is_float(value):
                return float(value)
            elif string_is_list(value):
                return list(json.loads(value))
            elif string_is_date(value):
                return date.fromisoformat(value)
            elif value.lower() in ("true", "false"):
                return value.lower() == "true"

        return value


class GenericResponse(Schema):
    message: str


def sanitize_input(value: str) -> str:
    """Sanitize user input to prevent XSS attacks."""
    if not isinstance(value, str):
        return value
    return html.escape(value.strip())


class FilterField:
    """
    Represents a filterable field with allowed operators.

    This class is used to define which fields can be filtered and what
    operators are allowed for each field in a FilterSet.

    Attributes:
        field_name: Name of the database field or related field (with __)
        allowed_operators: List of allowed bracket operators (e.g., ["[eq]", "[ne]"])
        default_operator: Default operator if none specified (default: "[eq]")
        relation_table_name: Name of related table if this is a relation field
    """

    def __init__(
        self,
        field_name: str,
        allowed_operators: Optional[list[str]] = None,
        default_operator: str = "[eq]",
        relation_table_name: Optional[str] = None,
    ):
        self.field_name = field_name
        self.allowed_operators = allowed_operators or ["[eq]"]
        self.default_operator = default_operator
        self.relation_table_name = relation_table_name

        # Validate default_operator is in allowed_operators
        if self.default_operator not in self.allowed_operators:
            raise ValueError(
                f"Default operator {default_operator} must be in allowed_operators"
            )


class BaseFilterSet(BaseModel):
    """
    Base class for defining allowed filters in a Django-like style.

    Inherit from this class and define FilterField attributes as ClassVar to specify
    which fields can be filtered and what operators are allowed.

    Note: FilterField attributes must be annotated with ClassVar[FilterField] to
    prevent Pydantic from treating them as model fields.

    Example:
        from typing import ClassVar

        class ItemFilterSet(BaseFilterSet):
            name: ClassVar[FilterField] = FilterField(
                field_name="name",
                allowed_operators=["[eq]", "[ne]", "[ilike]"]
            )
            status: ClassVar[FilterField] = FilterField(
                field_name="status",
                allowed_operators=["[eq]", "[in]"]
            )
            tenant__name: ClassVar[FilterField] = FilterField(
                field_name="name",
                allowed_operators=["[eq]", "[ilike]"],
                relation_table_name="tenant"
            )
    """

    model_config = ConfigDict(extra="forbid")

    @classmethod
    def get_filter_fields(cls) -> dict[str, FilterField]:
        """
        Get all FilterField instances defined in this FilterSet.

        Returns:
            Dictionary mapping field names to FilterField instances
        """
        filter_fields = {}
        for attr_name in dir(cls):
            if attr_name.startswith("_"):
                continue
            attr_value = getattr(cls, attr_name)
            if isinstance(attr_value, FilterField):
                # Use the query param name (e.g., "license_plate", "tenant__name")
                filter_fields[attr_name] = attr_value
        return filter_fields

    @classmethod
    def get_field_by_query_param(cls, param_name: str) -> Optional[FilterField]:
        """
        Get FilterField for a query parameter name.

        Args:
            param_name: Query parameter name (may include operator like "license_plate[eq]" or "tenant__name[eq]")

        Returns:
            FilterField if found, None otherwise
        """
        import re

        # Extract base field name by removing operator brackets
        base_field_match = re.search(r"^([^[]+)", param_name)
        if not base_field_match:
            return None

        base_field_name = base_field_match.group(1)
        filter_fields = cls.get_filter_fields()

        # Try exact match first
        if base_field_name in filter_fields:
            return filter_fields[base_field_name]

        return None
