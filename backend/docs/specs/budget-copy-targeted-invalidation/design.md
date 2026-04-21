# Targeted Carryover Invalidation for `copy_budget`

## Problem

`backend/src/budget_allocation/service.py:copy_budget` iterated
every target-month budget **post-copy** and invalidated carryover
snapshots for each one, regardless of whether the copy actually
changed that row. Two wasteful paths:

1. `overwrite=False`: target-month budgets that pre-existed were
   skipped by `bulk_copy_from_month` (`ON CONFLICT DO NOTHING`). The
   post-loop still invalidated them — throwing away warm carryover
   snapshots for categories that never changed.
2. Both modes: the `find_all` call also used the default paginator
   (20 rows), so on periods with more than 20 budgets, only 20 were
   returned to the client and only 20 were invalidated.

## Fix

- Snapshot `source_ids` and `target_ids_before` from
  `get_budgeted_by_category` immediately before the copy.
- Compute `affected_ids`:
  - `overwrite=True` → `source_ids` (every source row writes into target)
  - `overwrite=False` → `source_ids - target_ids_before` (only inserts)
- Invalidate rollover snapshots only for `affected_ids`.
- Use `PaginationParams(page=-1)` on the response query so the API
  returns every target-month row, not just the first page.

## Tests

`backend/tests/integration/domain/test_budget_rollover.py`:
- `test_copy_budget_preserves_snapshots_for_untouched_categories` —
  seeds budgets + transaction to warm four snapshots, copies Feb →
  Apr with `overwrite=False` (Apr already has a budget for the
  rollover category), asserts the April snapshot still exists after
  the copy.

## Out of Scope

- Further optimization of `bulk_copy_from_month` itself (e.g.
  returning the affected primary keys directly from PostgreSQL).
  This PR keeps the repository API unchanged and derives the same
  information at the service layer.
