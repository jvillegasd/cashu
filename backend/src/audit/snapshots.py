"""Column snapshot helpers for the auto-audit hook in BaseRepository.

The repository layer captures a JSON-safe dump of every column on a model so
the audit row stores a complete before/after view of the change. This module
contains the small bits of reflection and JSON coercion that make that work
without each domain having to repeat itself.

Why a dedicated module: ``BaseRepository`` does not (and should not) know how
to coerce ``Decimal`` / ``Enum`` / ``datetime`` / ``UUID`` to JSON-safe values,
and the audit service does not (and should not) know about SQLAlchemy
reflection. This sits between the two.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import inspect
from src.models import Base


def snapshot_columns(instance: Base) -> dict[str, Any]:
    """Dump every mapped column on ``instance`` to a JSON-safe dict.

    Relationships, hybrid properties, and other non-column attributes are
    intentionally skipped — the audit row should be a faithful record of the
    persisted row, not a denormalized projection. Anything that doesn't have
    a column descriptor on the mapper isn't part of the row.
    """

    mapper = inspect(type(instance))
    return {
        column.key: _json_safe(getattr(instance, column.key))
        for column in mapper.columns
    }


def diff_snapshots(
    before: dict[str, Any] | None,
    after: dict[str, Any] | None,
) -> list[str]:
    """Return the column names whose values differ between two snapshots.

    Used by the update path to (a) skip emitting audit rows for no-op writes
    and (b) include a ``changed`` field on the audit ``details`` payload so a
    log viewer can highlight the touched columns without diffing JSON itself.
    """

    if before is None and after is None:
        return []
    if before is None:
        return sorted((after or {}).keys())
    if after is None:
        return sorted(before.keys())

    keys = set(before.keys()) | set(after.keys())
    return sorted(key for key in keys if before.get(key) != after.get(key))


def _json_safe(value: Any) -> Any:
    """Coerce a single column value into something JSONB can store.

    SQLAlchemy will hand us native Python objects (``Decimal``, ``datetime``,
    ``Enum``, ``UUID``, ``bytes``) that the JSONB serializer cannot handle on
    its own. The repository's audit hook calls us with raw column values; we
    return values that ``json.dumps`` accepts so the audit row can be written
    without bespoke per-domain encoders.
    """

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
        # Audit logs should never embed credentials or token bodies; redact.
        return f"<bytes len={len(value)}>"
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    return str(value)
