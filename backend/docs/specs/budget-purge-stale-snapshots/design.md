# Purge Stale Snapshots During Rollover Rebuild

## Problem

`_compute_carryover_for_categories` already handles the case where
the newest snapshot for a category sits before its current
`rollover_start_month` (`latest.period_start < cat_start`) by
resetting the rebuild to `cat_start` with
`accumulated = 0`. The stale rows themselves are left in the table.

`update_category` does wipe snapshots when rollover-sensitive fields
change, so in the normal path stale rows are unlikely. But any
divergence (race during update, direct DB edit, legacy data from
before the wipe was wired up) leaves those rows behind. They're
benign until `rollover_start_month` is moved back again — then they
could briefly re-surface as authoritative for intermediate periods.

## Fix

Add `BudgetCarryoverRepository.delete_before_period(category_id,
before_period_start)` — the inverse of `delete_from_period`.

During the locked gap-rebuild pass in
`_compute_carryover_for_categories`, when we detect a snapshot
`latest.period_start < cat_start`, delete every snapshot strictly
before `cat_start` for that category before re-seeding the gap walk.
This keeps the table tidy and makes the rebuild path the single
source of truth for which snapshots are valid.

## Tests

`backend/tests/integration/domain/test_budget_rollover.py`:
- `test_stale_snapshots_before_rollover_start_are_purged_on_rebuild` —
  direct-inserts a pre-start carryover row via the test session,
  triggers a summary rebuild, asserts the stale row is gone and the
  expected fresh snapshot exists.

## Out of Scope

- Eager cleanup when `rollover_start_month` moves forward —
  `update_category` already wipes everything in that path. This PR
  covers the rebuild path only.
