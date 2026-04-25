# Rollover Assignment Invariant

## Problem

The "once assigned, it's gone" invariant must hold uniformly across
all rollover types. Today it holds only for `same_category`; the
`general_pool` path is broken and `move_budget` cannot drain
general-pool categories at all.

### Why same_category already satisfies the invariant

For category X with `rollover_type = same_category` and previous
`accumulated = 70`:

- The next period shows `available = 70` on X's row.
- If the user spends via activity on X, `activity` offsets the surplus
  (`accumulated = budgeted + activity + prev`).
- If the user moves money out of X via `POST /budgets/move`, the service
  writes a negative `budgeted` on X and invalidates X's downstream
  snapshots (`backend/src/budget_allocation/service.py:609-647`). The
  next snapshot correctly reflects `-amount + 0 + 70`.

Both paths deduct from X's ledger. The invariant holds.

### Why general_pool breaks the invariant

For category X with `rollover_type = general_pool` and previous
`accumulated = 70`:

- Summary read sums X's `accumulated` into `general_pool_carryover`
  (`service.py:404-406`).
- "Remaining to Assign" rises by 70:
  `inflow + general_pool_carryover − outflow_budgeted`.
- The user assigns 70 by raising `budgeted` on Y (any non-income
  category).
- `upsert_budget` invalidates Y's snapshots only
  (`service.py:779-786`).
- X's ledger is untouched. Next period, X emits 70 into the pool
  again. Double count.

There is also no supported path to drain a general-pool source through
`POST /budgets/move`: `_compute_category_available` explicitly
excludes carryover unless `rollover_type == SAME_CATEGORY`
(`service.py:488-506`).

## Design Goal

One invariant, implemented once, covering both rollover modes:

> Any rollover balance that is reassigned to another envelope is
> deducted from its source, and cannot be reassigned a second time.

## Options

### Option A — Period-close materialization (strongest isolation, biggest change)

Introduce an explicit tenant-wide pool ledger:

```
budget_pool_balance
  tenant_id, period_start, deposits, withdrawals,
  carryover_in, carryover_out, computed_at
```

At period-close for each general-pool X:

1. `accumulated` at end of period P becomes a **one-shot deposit** to
   `budget_pool_balance(tenant, P+1)`.
2. X's snapshot for P+1 starts with `prev_accumulated = 0` (the balance
   has moved out of X).
3. The pool carries forward as:
   `carryover_out = carryover_in + deposits − withdrawals_within_period`.
4. Summary surfaces `general_pool_carryover = carryover_in + deposits`
   and the act of raising `budgeted` on any category records a
   withdrawal so the next period inherits only what's left.

Pros:
- Single source of truth. Easy to audit.
- Snapshot semantics for X become strictly "fresh period only"; no
  re-emission risk.
- Naturally covers the "pool persists across periods if unspent" case.

Cons:
- New table, new migrations, new repository.
- All invalidation paths gain a pool-side counterpart.
- Requires a backfill for existing tenants with rollover history.

### Option B — Per-category draw ledger (smaller surface)

Track withdrawals against the contributing categories directly:

```
budget_pool_draw
  tenant_id, category_id, period_start, drawn, created_at, deleted_at
```

At summary time, each X's effective contribution is
`accumulated − sum(drawn WHERE period_start ≤ target_period_start)`.
When `remaining_to_assign` would dip below zero given the user's
raise, the delta is recorded as a draw. First-in-first-out across
eligible X's: oldest surplus drains first.

Pros:
- No new pool entity; all math re-derivable from existing rows plus
  the draw ledger.
- Easy to invalidate (delete draws for a category/period).
- Fits the existing delete-and-rebuild pattern.

Cons:
- Needs a deterministic allocation rule across multiple general-pool
  X's (FIFO by `rollover_start_month`?).
- Must debit and credit draws as the user adjusts budgets in the same
  period (re-lowering `budgeted` should release the draw).

### Option C — Snap accumulated to the assigned net (simplest, least precise)

Treat the pool like `same_category` with a virtual "pool category": on
assignment, generate a **negative budget row** on the contributing
category X equal to the portion of the pool consumed. X's snapshot
naturally reflects the drain via the existing `budgeted + activity +
prev` formula.

Pros:
- No new tables; reuses the existing invariant path.
- `move_budget` becomes the canonical mechanism; the pool UI becomes a
  helper that picks X implicitly.

Cons:
- Reporting confusion: X shows a negative `budgeted` the user never
  typed.
- Still needs a source-picking rule (FIFO).
- Leaks the implementation into the user's transaction/budget history.

## Recommendation

Option B. It's the smallest change that:

- preserves the cache-first snapshot model,
- keeps X's own ledger honest (no synthetic negative budgets),
- is reversible (drop the draw table without losing real data),
- gives us a natural audit trail of pool consumption.

Implementation outline for Option B:

1. New model `BudgetPoolDraw` (soft-delete, tenantable).
2. Alembic migration `add_budget_pool_draw_table`.
3. `BudgetPoolDrawRepository` with:
   - `upsert_draw(category_id, period_start, amount)`
   - `total_drawn_for_categories(category_ids, up_to_period_start) -> dict`
   - `delete_for_category_from_period(category_id, period_start)`
4. Summary read changes
   (`backend/src/budget_allocation/service.py`):
   - For each general-pool X, subtract its total prior draws from
     `raw_carryover` before aggregating into `general_pool_carryover`.
5. Budget-write path (`upsert_budget`,
   `update_budget_by_id`, `delete_budget_by_id`,
   `clear_budgets_for_period`, `move_budget`, `copy_budget`):
   - After the write, recompute the period's net pool balance.
   - If the target category is **not** itself general-pool, compute the
     drawdown required for this period and allocate across eligible
     source X's (FIFO by `rollover_start_month`, then by `id`).
   - Persist draws; on invalidation, delete the same draws so gap
     rebuilds reconstruct them deterministically.
6. `move_budget` stops excluding general-pool source carryover;
   it now includes `raw_carryover − drawn` in `from_available`.
7. Tests:
   - Integration: assign pool → next period sees pool reduced.
   - Integration: repeated assigns cannot exceed the deposit.
   - Integration: lowering the assignment releases the draw.
   - Integration: moving X → Y via `move_budget` drains the pool by
     exactly `amount`.

## Open Questions

1. Allocation rule when multiple general-pool X's could fund a draw.
   Proposed: FIFO by `(rollover_start_month asc, category_id asc)`.
2. What UX signal accompanies the draw? A read-only "pool consumed:
   $N" row next to `general_pool_carryover`, or silent?
3. Do we need a backfill migration that rewrites historical snapshots
   for existing rollover users, or do we let the first summary read
   rebuild? (Current pattern favours the latter.)

## Out of Scope

- Multi-user period configuration (see finding #4 — deferred).
- Any UI surface for manually crediting/debiting the pool.

## Files Touched (projected)

| File | Responsibility |
|---|---|
| `backend/src/budget_allocation/models.py` | Add `BudgetPoolDraw` |
| `backend/src/budget_allocation/repositories.py` | `BudgetPoolDrawRepository` |
| `backend/src/budget_allocation/service.py` | Draw computation, invariant wiring |
| `backend/src/unit_of_work.py` | Wire up new repo property |
| `backend/alembic/versions/<stamp>_add_budget_pool_draw.py` | Migration |
| `backend/tests/integration/domain/test_budget_rollover.py` | Extend |
