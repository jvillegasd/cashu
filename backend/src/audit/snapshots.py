"""Column snapshot helpers for the auto-audit hook in BaseRepository."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import inspect
from src.models import Base


def snapshot_columns(instance: Base) -> dict[str, Any]:
    """Dump every mapped column on ``instance`` to a JSON-safe dict."""

    mapper = inspect(type(instance))
    return {
        column.key: _json_safe(getattr(instance, column.key))
        for column in mapper.columns
    }


def diff_snapshots(
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
) -> list[str]:
    """Return the column names whose values differ between two snapshots."""

    if before is None and after is None:
        return []
    if before is None:
        return sorted((after or {}).keys())
    if after is None:
        return sorted(before.keys())

    keys = set(before.keys()) | set(after.keys())
    return sorted(key for key in keys if before.get(key) != after.get(key))


def _json_safe(value: Any) -> Any:
    """Coerce a single column value into something JSONB can store."""

    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return f"<bytes len={len(value)}>"
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    return str(value)
