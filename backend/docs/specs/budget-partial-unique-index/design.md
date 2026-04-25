# Partial Unique Index on `budget` for Soft-Delete Resurrection

## Problem

`budget` had a plain unique constraint
`UniqueConstraint("month", "category_id", "tenant_id",
name="uq_budget_month_category_tenant")`. The constraint did not
filter on `deleted_at IS NULL`, so soft-deleted rows occupied the
slot just like live ones.

Two user-visible failures followed:

1. `POST /budgets` for a previously soft-deleted slot failed with an
   integrity error. `upsert_budget` calls
   `find_by_month_and_category` which filters out soft-deleted rows,
   so it fell through to `create`, which hit the constraint on the
   tombstoned row.
2. `BudgetRepository.bulk_copy_from_month` used
   `on_conflict_do_update` (or `do_nothing`) against the same
   constraint. If a target-month slot had a soft-deleted row, the
   copy silently "updated" the tombstone instead of resurrecting or
   inserting a live row.

## Fix

- Alembic migration `2026-04-21_budget_partial_unique_index.py`
  drops `uq_budget_month_category_tenant` and creates a partial
  unique index
  `uq_budget_month_category_tenant_active (month, category_id,
  tenant_id) WHERE deleted_at IS NULL`.
- Model `Budget.__table_args__` is updated to declare the same
  partial unique index so autogenerate stays quiet.
- `BudgetRepository.bulk_copy_from_month` passes
  `index_where=Budget.deleted_at.is_(None)` to both
  `on_conflict_do_update` and `on_conflict_do_nothing`, matching the
  partial index predicate so PostgreSQL can target it.

## Tests

`backend/tests/integration/domain/test_budgets.py`:
- `test_recreate_budget_after_soft_delete` — create, soft-delete,
  create again for the same `(month, category, tenant)` slot.
  Succeeds with the fix; would fail with the legacy constraint.

## Out of Scope

- Cleanup of existing tombstones is not required. The partial index
  lets new live rows coexist with tombstones in the same slot.
- No behavior change for `find_*` and `get_*` paths — they already
  filter on `deleted_at IS NULL`.
