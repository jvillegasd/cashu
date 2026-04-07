"""Unit tests for the column snapshot helpers used by the auto-audit hook."""

from datetime import UTC, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

import pytest
from src.audit.snapshots import _json_safe, diff_snapshots, snapshot_columns
from src.tenant.models import Tenant


class _Color(Enum):
    RED = "red"
    BLUE = "blue"


class TestJsonSafe:
    """``_json_safe`` is the internal coercion routine. We test it directly so
    snapshot regressions show up at the type level instead of as cryptic
    JSON serialization failures inside SQLAlchemy."""

    def test_passes_primitives_through(self):
        assert _json_safe("hello") == "hello"
        assert _json_safe(42) == 42
        assert _json_safe(3.14) == 3.14
        assert _json_safe(True) is True
        assert _json_safe(None) is None

    def test_decimal_becomes_string_to_preserve_precision(self):
        # JSON's float would lose precision; the audit row must round-trip exact.
        assert _json_safe(Decimal("12.3456789")) == "12.3456789"

    def test_datetime_becomes_iso_string(self):
        moment = datetime(2026, 4, 7, 12, 30, 0, tzinfo=UTC)
        assert _json_safe(moment) == "2026-04-07T12:30:00+00:00"

    def test_enum_becomes_value(self):
        assert _json_safe(_Color.RED) == "red"

    def test_uuid_becomes_string(self):
        uid = UUID("12345678-1234-5678-1234-567812345678")
        assert _json_safe(uid) == "12345678-1234-5678-1234-567812345678"

    def test_bytes_are_redacted_to_length_marker(self):
        # Audit logs should never embed token bodies or hashed credentials.
        assert _json_safe(b"secret-bytes") == "<bytes len=12>"

    def test_lists_and_tuples_recurse(self):
        assert _json_safe([Decimal("1.5"), _Color.BLUE]) == ["1.5", "blue"]
        assert _json_safe((1, 2, 3)) == [1, 2, 3]

    def test_dicts_recurse_with_string_keys(self):
        result = _json_safe({1: Decimal("2.5"), "name": _Color.RED})
        assert result == {"1": "2.5", "name": "red"}

    def test_unknown_objects_fall_back_to_str(self):
        class Custom:
            def __str__(self) -> str:
                return "custom-repr"

        assert _json_safe(Custom()) == "custom-repr"


class TestSnapshotColumns:
    """``snapshot_columns`` walks a SQLAlchemy mapper. We use ``Tenant`` because
    it has the smallest column footprint of any production model and lives
    outside any tenant scoping concerns."""

    def test_returns_dict_of_mapped_columns(self):
        tenant = Tenant(id=42, name="Acme")
        snapshot = snapshot_columns(tenant)

        # The base class contributes id/created_at/updated_at/deleted_at; the
        # subclass adds name. We do not assert on auto-managed timestamps.
        assert snapshot["id"] == 42
        assert snapshot["name"] == "Acme"
        assert "deleted_at" in snapshot

    def test_unset_fields_are_none(self):
        tenant = Tenant(name="Just Created")
        snapshot = snapshot_columns(tenant)

        assert snapshot["id"] is None
        assert snapshot["name"] == "Just Created"

    def test_snapshot_is_json_safe(self):
        # Datetimes (deleted_at, etc) must come back as ISO strings, not
        # ``datetime`` objects, so the JSONB column can store them directly.
        deleted = datetime(2026, 4, 7, tzinfo=UTC)
        tenant = Tenant(id=1, name="Gone", deleted_at=deleted)
        snapshot = snapshot_columns(tenant)

        assert snapshot["deleted_at"] == "2026-04-07T00:00:00+00:00"


class TestDiffSnapshots:
    """``diff_snapshots`` drives both the no-op-update short-circuit and the
    ``changed`` field on the audit ``details`` payload."""

    def test_returns_empty_when_both_none(self):
        assert diff_snapshots(None, None) == []

    def test_returns_all_after_keys_when_before_is_none(self):
        # CREATE: there is no "before". Every column counts as changed.
        assert diff_snapshots(None, {"name": "Acme", "id": 1}) == ["id", "name"]

    def test_returns_all_before_keys_when_after_is_none(self):
        # DELETE: there is no "after". Every column counts as changed.
        assert diff_snapshots({"name": "Acme", "id": 1}, None) == ["id", "name"]

    def test_returns_only_changed_keys(self):
        before = {"name": "Old", "balance": "100", "currency": "USD"}
        after = {"name": "New", "balance": "100", "currency": "EUR"}
        assert diff_snapshots(before, after) == ["currency", "name"]

    def test_returns_empty_when_snapshots_match(self):
        # No-op updates must produce an empty diff so the auto-audit hook
        # can skip writing a row at all.
        same = {"name": "Stable", "balance": "100"}
        assert diff_snapshots(same, dict(same)) == []

    def test_includes_keys_present_only_on_one_side(self):
        before = {"name": "Acme"}
        after = {"name": "Acme", "extra": "field"}
        assert diff_snapshots(before, after) == ["extra"]


@pytest.mark.parametrize(
    "before,after,expected",
    [
        ({"a": 1}, {"a": 1}, False),
        ({"a": 1}, {"a": 2}, True),
        ({"a": None}, {"a": ""}, True),
        ({}, {}, False),
    ],
)
def test_diff_truthiness_matches_no_op_skip_logic(before, after, expected):
    """The auto-audit hook uses ``if diff_snapshots(...)`` as the skip gate.

    We pin the boolean coercion here so a future refactor that changes the
    return type does not silently start emitting (or suppressing) audit rows.
    """

    assert bool(diff_snapshots(before, after)) is expected
