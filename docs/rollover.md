# Budget Rollover

Implementation reference for Cashu's per-category rollover system.

For the surrounding budget system, period math, and endpoint overview, see [`budgets.md`](budgets.md).

---

## Overview

Each category can opt into carrying its unused or overspent balance forward between budget periods.

The behavior is controlled by two fields on `category`:

| Column | Meaning |
|---|---|
| `rollover_type` | `none`, `same_category`, or `general_pool` |
| `rollover_start_month` | earliest date from which rollover history is considered |

Modes:

| Mode | Category row `available` | Remaining to Assign |
|---|---|---|
| `none` | `budgeted + activity` | unchanged |
| `same_category` | `budgeted + activity + carryover` | unchanged |
| `general_pool` | `budgeted + activity` | `+ general_pool_carryover` |

Income categories are always excluded from rollover.

---

## Current Model

Rollover is cumulative, but it is no longer recomputed from the beginning of history on every read.

Cashu now persists a derived snapshot per closed period in `budget_carryover`:

| Column | Meaning |
|---|---|
| `tenant_id` | tenant scope |
| `category_id` | category the snapshot belongs to |
| `period_start` | snapped period boundary for the closed period |
| `accumulated` | ending balance at the end of that period |
| `computed_at` | last recompute timestamp |

The carryover into period `P` is the latest snapshot with `period_start < P`.

This is still accumulative because each snapshot already includes prior rollover history:

```python
available = budgeted + activity + previous_accumulated
accumulated = available
```

That means:

- read-time logic only needs the immediately previous snapshot when the cache is warm
- the product behavior still matches cumulative rollover
- old history only has to be replayed when snapshots are missing

---

## Read Path

Primary implementation lives in:

- `backend/src/budget_allocation/service.py`
- `backend/src/budget_allocation/repositories.py`

High-level flow for `GET /budgets/summary`:

1. Collect visible, non-income rollover categories.
2. Snap each `rollover_start_month` to a real period boundary.
3. Query `budget_carryover.latest_before(category_id, requested_period_start)`.
4. If that snapshot belongs to the immediately previous period, use `accumulated` directly.
5. If snapshots are missing, walk only the missing gap and upsert new rows.
6. Route the result:
   - `same_category` contributes to the category row
   - `general_pool` contributes to `general_pool_carryover`

Cold-path helper:

- `_walk_carryover_gap(...)`

Hot-path coordinator:

- `_compute_carryover_for_categories(...)`

### Gap rebuild arithmetic

For every missing period in the gap:

```python
budgeted = budgeted_by_period[p_start].get(category_id, 0)
activity = activity_by_period[p_start].get(category_id, 0)
accumulated = budgeted + activity + accumulated
```

The final `accumulated` becomes both:

- the carryover into the requested period
- the persisted snapshot for the last rebuilt closed period

### Key properties

- **Strictly historical**: the target period never feeds its own carryover.
- **Snapshot-backed**: warm reads reuse the latest prior snapshot.
- **Gap-only rebuilds**: cold reads only replay missing periods.
- **Batched rebuild I/O**: budget/activity are fetched once per gap period across the affected category batch.

---

## Invalidation Model

Cashu uses **delete-and-rebuild**, not stale markers.

When source data changes, snapshot rows are hard-deleted from the affected period forward, and the next read rebuilds them lazily.

Why this model:

- simpler than `stale_from`
- idempotent
- safe for backdated edits
- keeps writes cheaper than eager recompute

### Invalidation hooks

Budget writes:

- `POST /budgets`
- `PUT /budgets/{id}`
- `DELETE /budgets/{id}`
- `DELETE /budgets/clear`
- `POST /budgets/move`
- `POST /budgets/copy`

These invalidate from the affected period for the affected category or categories.

Transaction writes:

- create, update, delete in `backend/src/transaction/service.py`

These invalidate from the transaction period forward.
When category or date changes, both old and new category paths are invalidated from the earlier affected date.

Category and category-group writes:

- `backend/src/category/service.py`

These conservatively delete snapshots for categories whose rollover eligibility may have changed because of:

- `rollover_type`
- `rollover_start_month`
- `hidden`
- `treat_as_income`
- `category_group_id`
- group `hidden`
- group `treat_as_income`

User settings writes:

- `backend/src/auth/service.py`

When any of these change:

- `budget_period_type`
- `budget_period_anchor`
- `budget_period_interval`

all carryover snapshots for the tenant are deleted, because period boundaries are no longer compatible with the old rows.

---

## Concurrency

The cache rebuild path uses the existing advisory lock primitive on the `UnitOfWork`.

Lock pattern:

```python
await uow.toctou_lock(f"carryover:{category_id}:{period_start.isoformat()}")
```

This serializes concurrent rebuilds for the same category and target period and avoids duplicate cold-path work.

It reuses the same Postgres advisory-lock infrastructure already used by budget moves.

---

## Operational Notes

- `budget_carryover` is derived state.
- If rows are wrong or missing, deleting them is safe.
- The next summary read will rebuild the required history lazily.
- No backfill or background worker is required in the current implementation.

---

## Related Files

| File | Responsibility |
|---|---|
| `backend/src/budget_allocation/models.py` | `BudgetCarryover` ORM model |
| `backend/src/budget_allocation/repositories.py` | snapshot repository methods |
| `backend/src/budget_allocation/service.py` | cache-first carryover read path |
| `backend/src/category/service.py` | category and group invalidation hooks |
| `backend/src/transaction/service.py` | transaction invalidation hooks |
| `backend/src/auth/service.py` | tenant-wide reset on budget-period setting changes |
| `backend/alembic/versions/2026-04-19_add_budget_carryover_table.py` | schema migration |
