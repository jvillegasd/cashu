# Recreate Budget & Rollover System (Greenfield)

## Context

The current budget system grew organically and has structural problems:

- **No real `Budget` entity.** `budget_allocation` is just a flat per-`(month, category)` row storing `budgeted`. Period config lives on `Tenant` (`budget_period_type`, `budget_period_anchor`, `budget_period_interval`); rollover config lives on `Category` (`rollover_type`, `rollover_start_month`); base-income mode lives on `user_setting`. Budget concerns are scattered.
- **Recalculation on every read.** `compute_activity` runs `SUM(amount) GROUP BY category` on every `/budgets/summary` call. `available` is computed by the frontend.
- **Cache-then-invalidate carryover.** `BudgetCarryover` is a derived snapshot recomputed by walking forward from `rollover_start_month` whenever a budget changes (`_walk_carryover_gap`, `invalidate_carryover_from_period`). Complex and write-amplifying.
- **Separate pool ledger.** `BudgetPoolBalance` walks period-by-period over inflow surplus — its own subsystem with its own invalidation logic.

We are doing a from-scratch redesign. Breaking change is acceptable; **no backfill needed** — old budget data is dropped on migration. Frontend contract for `/budgets/summary` is preserved (same response shape) so the UI keeps working with minimal churn.

## Design Overview

Four new tables replace the budget subsystem. The dominant ideas: **one Budget owns its period config**, **periods and per-category allocations are materialized eagerly in a rolling window**, **activity is stored and kept current by transaction-side hooks**, and **carryover lives on the allocation row, propagated forward when upstream values change**.

### New Schema

```
budget
  id                  PK
  tenant_id           FK -> tenant         (UNIQUE where deleted_at IS NULL — one per tenant)
  name                VARCHAR(120)
  period_type         VARCHAR(20)          ('monthly' | 'days')
  period_anchor       DATE   NULL
  period_interval     INT    DEFAULT 1
  base_income_mode    VARCHAR(20)          ('expected' | 'current' | 'larger')
  starts_on           DATE                 earliest period this budget materializes
  primary_currency    VARCHAR(3)           denormalized from user_setting at create time
  created_at, updated_at, deleted_at

budget_category                            membership + per-budget category settings
  id                  PK
  budget_id           FK -> budget
  category_id         FK -> category
  rollover_type       VARCHAR(20)          ('none' | 'enabled') DEFAULT 'none'
  rollover_start_period_id  FK -> budget_period  NULL
  display_order       INT
  is_active           BOOLEAN              DEFAULT true
  created_at, updated_at, deleted_at
  UNIQUE (budget_id, category_id) WHERE deleted_at IS NULL

budget_period                              materialized period instance
  id                  PK
  budget_id           FK -> budget
  period_start        DATE                 inclusive
  period_end          DATE                 inclusive
  created_at, updated_at, deleted_at
  UNIQUE (budget_id, period_start) WHERE deleted_at IS NULL
  INDEX (budget_id, period_start)

budget_category_allocation                 the workhorse table — one row per (period, category)
  id                       PK
  budget_period_id         FK -> budget_period
  budget_category_id       FK -> budget_category
  budgeted                 DECIMAL(19,4) DEFAULT 0
  activity                 DECIMAL(19,4) DEFAULT 0
  recurring_activity       DECIMAL(19,4) DEFAULT 0
  other_activity           DECIMAL(19,4) DEFAULT 0
  carryover_in             DECIMAL(19,4) DEFAULT 0   surplus/deficit from prior period (0 if rollover_type=none)
  available                DECIMAL(19,4) GENERATED ALWAYS AS (budgeted + activity + carryover_in) STORED
  created_at, updated_at, deleted_at
  UNIQUE (budget_period_id, budget_category_id) WHERE deleted_at IS NULL
  INDEX (budget_category_id, budget_period_id)
```

`available` as a Postgres `GENERATED` column means we never have to keep it in sync in app code — it's always correct.

### Tables Removed

- `budget_allocation` (replaced by `budget_category_allocation`)
- `budget_carryover` (carryover now lives on the allocation row as `carryover_in`)
- `budget_pool_balance` ("remaining to assign" is computed on demand from inflow allocations)

### Columns Removed

- `tenant.budget_period_type`, `tenant.budget_period_anchor`, `tenant.budget_period_interval` — moved to `budget`
- `category.rollover_type`, `category.rollover_start_month` — moved to `budget_category`
- `user_setting.base_income_mode` (if present) — moved to `budget`

## Materialization Strategy

A rolling window keeps **12 past + 12 future periods** materialized at all times relative to today. This makes reads pure indexed `SELECT`s.

**Daily background job** (`backend/src/budget/jobs.py` — new):
1. For each active budget, compute the desired window using existing `get_period_boundaries` from `backend/src/budget_allocation/periods.py`.
2. Insert any missing `budget_period` rows.
3. For each new period, insert one `budget_category_allocation` row per active `budget_category` (all zeros, `carryover_in` populated from the prior period's `available` if rollover is enabled).
4. Idempotent — running twice is a no-op.

**Lazy first-touch fallback** in the read path: if a request asks for a period that hasn't been materialized yet (cron is late, brand-new tenant, user navigates far), `uow.budget_periods.get_or_create(...)` materializes it and its allocation rows on the spot. The cron is an optimization, not a correctness requirement.

**Adding a category to the budget** (insert a `budget_category`): same code path inserts allocation rows for it across every existing materialized period.

**Period type change**: drop un-touched future periods (those with all-zero allocations), re-materialize with new boundaries. Past periods preserved as historical record.

## Activity Storage Strategy

Activity is **stored on `budget_category_allocation`** and updated by hooks in the transaction service. Reads never aggregate.

**New module**: `backend/src/budget/transaction_hooks.py`

Three entry points called by the transaction service inside the same DB transaction:

```python
async def apply_transaction(uow, txn): ...      # called after create
async def revert_transaction(uow, txn): ...     # called before delete
async def reapply_transaction(uow, old, new): ...  # called on update — revert old + apply new
```

Each hook:
1. Resolves the budget for the tenant (single lookup; cached per-request).
2. Finds the `budget_period` covering `txn.date` (indexed lookup; lazy-creates if missing).
3. Finds the `budget_category_allocation` for that period and the txn's category.
4. Atomically increments `activity`, plus `recurring_activity` xor `other_activity` based on whether the transaction has a `recurrent_id`.
5. If the affected `budget_category` has rollover enabled, calls `propagate_carryover_forward(...)` (see below).

**Wired into**: `backend/src/transaction/service.py` (`create_transaction`, `update_transaction`, `delete_transaction`) and the recurrent-instance materializer in `backend/src/recurrent/`.

**Reconciliation safety net**: an admin endpoint `POST /budget/reconcile?period_start=...` recomputes a period's totals from raw transactions and overwrites the cached values. Used if drift is ever suspected. Not on a schedule — manual lever.

## Rollover / Carryover

Rollover is configured **per `budget_category`** (not per `Category`):

- `rollover_type = 'none'` — `carryover_in` is always 0. Each period stands alone.
- `rollover_type = 'enabled'` — `carryover_in` of period N+1 = `available` of period N (which is `budgeted + activity + carryover_in`, so positive surplus AND negative overspend both roll forward).

**`propagate_carryover_forward(uow, budget_category_id, from_period_id)`**:

```
prev = period referenced by from_period_id
for each subsequent materialized period in chronological order:
  new_carryover_in = prev.available
  if alloc.carryover_in == new_carryover_in: break   # no-op short-circuit
  alloc.carryover_in = new_carryover_in
  prev = alloc
```

Bounded by the materialized window (≤24 row updates). Called whenever an upstream allocation's `budgeted`, `activity`, or `carryover_in` changes.

**Rollover start**: `rollover_start_period_id` marks the first period rollover applies. Carryover of any earlier period is forced to 0.

## Routes (preserve current frontend contract)

The existing endpoints under `backend/src/budget_allocation/router.py` are recreated under `backend/src/budget/router.py` with the same paths and the same response shapes:

- `GET /budgets/summary?month=YYYY-MM-DD` — same `BudgetSummaryOut` shape (totals + categories with `budgeted`/`activity`/`available`/`carryover`/`recurring_activity`/`other_activity`, plus `general_pool_carryover` computed from inflow allocations)
- `GET /budgets/periods?year=YYYY` — list of `{period_start, period_end}` from materialized `budget_period` rows
- `GET /budgets/activity?month=...`, `GET /budgets/suggestions?...`
- `POST /budgets` (create allocation) → updates `budgeted` on a `budget_category_allocation` row
- `PUT /budgets/{id}` → updates `budgeted` on an allocation row, propagates carryover
- `DELETE /budgets/clear?month=...` → zeros `budgeted` for a period
- `POST /budgets/move` → debits one allocation's `budgeted`, credits another, in one DB transaction
- `POST /budgets/copy` → copies `budgeted` values from source period's allocations to target period's allocations

New endpoints:

- `GET /budget` — return the tenant's Budget (settings, period config, base-income mode)
- `PUT /budget` — update budget settings (name, period config, base-income mode); changing period config triggers re-materialization
- `GET /budget/categories`, `POST /budget/categories`, `PUT /budget/categories/{id}`, `DELETE /budget/categories/{id}` — manage budget_category membership and per-category rollover settings

## Files to Create

- `backend/src/budget/__init__.py`
- `backend/src/budget/models.py` — `Budget`, `BudgetCategory`, `BudgetPeriod`, `BudgetCategoryAllocation`
- `backend/src/budget/repository.py` — repos for each model; reuses `TenantableRepository` base
- `backend/src/budget/service.py` — budget settings CRUD, allocation read/write, copy/move/clear, suggestions, summary assembly
- `backend/src/budget/router.py` — endpoints (paths above)
- `backend/src/budget/schemas.py` — Pydantic schemas (mirror existing `BudgetSummaryOut` shape exactly)
- `backend/src/budget/materialization.py` — window computation, `materialize_period`, `get_or_create_period`
- `backend/src/budget/carryover.py` — `propagate_carryover_forward`
- `backend/src/budget/transaction_hooks.py` — `apply_transaction`, `revert_transaction`, `reapply_transaction`
- `backend/src/budget/jobs.py` — daily window-extension job (registered with the existing scheduler)
- `backend/alembic/versions/<timestamp>_recreate_budget_system.py` — drops old tables, creates new, removes moved columns

## Files to Modify

- `backend/src/category/models.py` — drop `rollover_type`, `rollover_start_month`
- `backend/src/tenant/models.py` — drop `budget_period_type`, `budget_period_anchor`, `budget_period_interval`
- `backend/src/user_setting/models.py` — drop `base_income_mode` if present
- `backend/src/transaction/service.py` — call `apply_transaction` / `revert_transaction` / `reapply_transaction` from `create_transaction` / `delete_transaction` / `update_transaction`
- `backend/src/recurrent/service.py` — same hook calls when recurrent instances are materialized
- `backend/src/uow.py` — register the new repositories on `UnitOfWork`
- `backend/src/main.py` (or scheduler entry point) — register the daily window-extension job

## Files to Delete

- `backend/src/budget_allocation/` — entire module (models, service, router, repository, schemas, periods, tests)
- All `BudgetCarryover` / `BudgetPoolBalance` references

Reuse `backend/src/budget_allocation/periods.py`'s `get_period_boundaries` and `get_adjacent_period` by **moving** them to `backend/src/budget/periods.py` (pure functions, no model deps).

## Migration

Single Alembic revision (destructive, no data migration):

1. `DROP TABLE budget_allocation, budget_carryover, budget_pool_balance` (CASCADE).
2. `CREATE TABLE budget, budget_category, budget_period, budget_category_allocation`.
3. `ALTER TABLE category DROP COLUMN rollover_type, rollover_start_month`.
4. `ALTER TABLE tenant DROP COLUMN budget_period_type, budget_period_anchor, budget_period_interval`.
5. (If present) `ALTER TABLE user_setting DROP COLUMN base_income_mode`.
6. Bootstrap: for every existing tenant, `INSERT INTO budget (tenant_id, name, period_type, period_interval, base_income_mode, starts_on, primary_currency)` with sane defaults so `/budget` doesn't 404 on first read. No periods/allocations created here — the daily job (or first request) handles materialization.

## Tests

New tests under `backend/tests/`:

- `unit/budget/test_materialization.py` — window computation, idempotency, period-type-change behavior
- `unit/budget/test_carryover.py` — `propagate_carryover_forward` with rollover enabled/disabled, short-circuit, rollover-start boundary
- `unit/budget/test_transaction_hooks.py` — apply/revert/reapply update allocation totals correctly, including category change and date change
- `unit/budget/test_service.py` — copy/move/clear, suggestions
- `unit/budget/test_schemas.py` — Pydantic validation
- `integration/budget/test_summary.py` — `/budgets/summary` returns the same shape as the old endpoint, with rollover and recurring/other splits correct end-to-end
- `integration/budget/test_transactions_update_allocations.py` — creating a transaction updates the right allocation row in the same DB transaction

Delete `backend/tests/unit/budget_allocation/` and `backend/tests/integration/domain/test_budgets.py` / `test_budget_rollover.py`.

## Verification

End-to-end manual + automated:

1. **DB**: `cd backend && uv run alembic upgrade head` succeeds; `\d budget_*` shows new tables; old tables gone.
2. **Backend tests**: `cd backend && uv run pytest tests/unit/budget tests/integration/budget -v` all pass.
3. **Full backend suite**: `cd backend && uv run pytest` all pass — confirms transaction hooks didn't break unrelated tests.
4. **Stack**: `make up`, then in browser:
   - `/budgets` page renders without console errors; period selector works; inflow/outflow tables show correct numbers for a fresh tenant.
   - Create a transaction in `/transactions` — the corresponding category's `activity` updates immediately on `/budgets`.
   - Set `rollover_type=enabled` on a category, set its `budgeted=100`, leave activity at 0, navigate to next period — `carryover_in` shows 100.
   - Edit a transaction's amount — both old and new period's `activity` update correctly.
   - Edit a transaction's category — old category's activity decreases, new category's activity increases.
   - Delete a transaction — activity reverts.
   - `Move Money` between two outflow categories — both allocations update, total budgeted unchanged.
   - `Copy Budget` from prior period — target period's `budgeted` values match source.
5. **Daily job**: trigger it manually (`uv run python -m budget.jobs`) and confirm new periods materialize at the window edge.
6. **Reconciliation**: `POST /budget/reconcile?period_start=...` recomputes activity from raw transactions and matches the stored values.

## Out of Scope

- Multi-budget per tenant (locked at 1).
- Migrating existing budget data (no backfill, per request).
- Currency conversion changes (Budget denormalizes `primary_currency` from user_setting at creation; conversion logic unchanged).
- Frontend rewrite — `/budgets/summary` keeps the same shape so the existing page renders unchanged. Only new admin UI surface needed is for managing `budget_category` rollover settings and budget settings; tracked separately.
