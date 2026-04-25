# Soft-Delete for `clear_budgets_for_period`

## Problem

`backend/src/budget_allocation/service.py:clear_budgets_for_period`
has two defects:

1. Uses `bulk_hard_delete`, which physically removes rows. This
   violates the project-wide soft-delete rule
   (`.claude/rules/code-conventions.md`: "Soft-delete all models
   unless explicitly specified otherwise") and drops audit history
   (`bulk_hard_delete` skips the per-row audit event).
2. Calls `find_all` without pagination, so the invalidation loop
   only walks the first `PaginationParams()` page (20 categories).
   Clearing a period with more than 20 budgets silently skips
   carryover invalidation for the remainder — stale snapshot rows
   survive.

## Fix

- Fetch every matching budget with `PaginationParams(page=-1)`.
- Iterate `budgets.items` and call `uow.budgets.delete_by_id(id)` per
  row. This soft-deletes via `BaseModel.soft_delete` and emits the
  per-row audit event.
- Keep the existing carryover-invalidation pass, now walking the full
  set of affected categories.

## Tests

`backend/tests/integration/domain/test_budgets.py`:
- `test_clear_budgets_soft_deletes_rows`: creates a budget, calls
  `DELETE /budgets/clear?month=…`, asserts the row still exists with
  `deleted_at` populated.

## Not Changed

- `bulk_hard_delete` remains available on the base repository for
  audit-skipped models (e.g. `BudgetCarryover`).
- `delete_budget_by_id` was already correct.
