# Budget System

Canonical reference for Cashu's budget, period, allocation, and rollover system. The design rationale and migration history live at [`specs/budget-system-rewrite/plan.md`](specs/budget-system-rewrite/plan.md).

## Overview

A tenant has exactly one **Budget**. The Budget owns period configuration (`monthly` or fixed `days` cycles), the active currency, and the inflow base-income mode. Each tenant category that should appear in budgeting is registered as a **BudgetCategory**. Concrete time slices are stored as **BudgetPeriod** rows; per-period × per-category numbers — `budgeted`, `activity`, `recurring_activity`, `other_activity`, `carryover_in`, and `available` — live on **BudgetCategoryAllocation**.

Three commitments shape the design:

1. **Periods and allocations are materialized.** A rolling 12-past + 12-future window is created in advance so reads are pure indexed `SELECT`s.
2. **Activity is stored, not recomputed.** Transaction-side hooks update allocation totals in the same DB transaction as the transaction write.
3. **`available` is server-authoritative.** It is a Postgres `GENERATED` column on the allocation row (`budgeted + activity + carryover_in`) — the application never writes to it.

These three together replace the previous read-time aggregation pipeline, the snapshot cache for carryover, and the separate pool ledger.

---

## Architecture

```
┌─────────────┐   HTTP   ┌──────────┐   ┌─────────────┐   ┌──────────────┐
│  frontend   │ ───────► │  router  │ ► │   service   │ ► │ repositories │
└─────────────┘          │  (thin)  │   │             │   │ (tenant-aware│
                         └──────────┘   └──────┬──────┘   └──────┬───────┘
                                               │                  │
                                               ▼                  ▼
                                         ┌──────────────────────────┐
                                         │       UnitOfWork         │
                                         │  - AsyncSession          │
                                         │  - lazy repos            │
                                         │  - toctou_lock(key)      │
                                         └──────────────────────────┘
```

Every endpoint resolves the tenant's `Budget` once via `service.get_budget_settings(uow, user_id)` (which lazy-bootstraps the row if absent), reads `period_type` / `period_anchor` / `period_interval` from it, and snaps any incoming `month` query parameter to a real period boundary via `get_period_boundaries`.

### Entity diagram

```mermaid
erDiagram
    TENANT ||--o| BUDGET : "exactly one"
    BUDGET ||--o{ BUDGET_CATEGORY : owns
    BUDGET ||--o{ BUDGET_PERIOD : materializes
    CATEGORY ||--o{ BUDGET_CATEGORY : "membership"
    BUDGET_CATEGORY ||--o{ BUDGET_CATEGORY_ALLOCATION : "per period"
    BUDGET_PERIOD ||--o{ BUDGET_CATEGORY_ALLOCATION : "per category"

    BUDGET {
        bigint id PK
        int tenant_id FK
        string name
        string period_type "monthly|days"
        date period_anchor "nullable"
        int period_interval
        string base_income_mode "expected|current|larger"
        date starts_on
        string primary_currency
    }
    BUDGET_CATEGORY {
        bigint id PK
        int budget_id FK
        int category_id FK
        string rollover_type "none|enabled"
        int rollover_start_period_id FK "nullable"
        int display_order
        bool is_active
    }
    BUDGET_PERIOD {
        bigint id PK
        int budget_id FK
        date period_start
        date period_end
    }
    BUDGET_CATEGORY_ALLOCATION {
        bigint id PK
        int budget_period_id FK
        int budget_category_id FK
        numeric budgeted
        numeric activity
        numeric recurring_activity
        numeric other_activity
        numeric carryover_in
        numeric available "GENERATED"
    }
```

Tenant scoping flows through `Budget.tenant_id`. Every repository query for the three child tables joins `Budget` and filters on `tenant_id` for defense in depth.

---

## Data Model

### `budget`

One row per tenant. Owns period and base-income config.

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK | |
| `tenant_id` | INT FK | Unique partial index where `deleted_at IS NULL` |
| `name` | VARCHAR(120) | Display name (default `"Cashu"`) |
| `period_type` | VARCHAR(20) | `"monthly"` or `"days"` |
| `period_anchor` | DATE NULL | Required when `period_type = "days"`; optional anchor for `monthly` with `interval > 1` |
| `period_interval` | INT | `1` for monthly, `3` for quarterly, any positive integer for `days` |
| `base_income_mode` | VARCHAR(20) | `"expected"` / `"current"` / `"larger"` |
| `starts_on` | DATE | Earliest period this budget materializes |
| `primary_currency` | VARCHAR(3) | Denormalized from `user_setting` at create time |

### `budget_category`

Membership row joining a budget to a tenant category, plus rollover settings.

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK | |
| `budget_id` | INT FK | `ON DELETE CASCADE` |
| `category_id` | INT FK | `ON DELETE CASCADE` |
| `rollover_type` | VARCHAR(20) | `"none"` (default) or `"enabled"` |
| `rollover_start_period_id` | INT FK NULL | First period rollover applies; earlier periods get forced `carryover_in = 0` |
| `display_order` | INT | UI ordering hint |
| `is_active` | BOOLEAN | Soft-disable without deleting |

Unique partial index on `(budget_id, category_id) WHERE deleted_at IS NULL` keeps memberships tenant-singletons.

### `budget_period`

Materialized period instance.

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK | |
| `budget_id` | INT FK | `ON DELETE CASCADE` |
| `period_start` | DATE | Inclusive |
| `period_end` | DATE | Inclusive |

Unique partial index on `(budget_id, period_start) WHERE deleted_at IS NULL` plus a covering index on `(budget_id, period_start)` for range scans.

### `budget_category_allocation`

The workhorse table — one row per `(period, category)`.

| Column | Type | Notes |
|--------|------|-------|
| `id` | BIGINT PK | |
| `budget_period_id` | INT FK | `ON DELETE CASCADE` |
| `budget_category_id` | INT FK | `ON DELETE CASCADE` |
| `budgeted` | NUMERIC(19,4) | User's allocation; written via `POST/PUT /budgets`, `/budgets/move`, `/budgets/copy` |
| `activity` | NUMERIC(19,4) | Sum of categorized transaction amounts in this period (negative for outflow) |
| `recurring_activity` | NUMERIC(19,4) | Subset of `activity` where `transaction.recurrent_id IS NOT NULL` |
| `other_activity` | NUMERIC(19,4) | Subset of `activity` where `transaction.recurrent_id IS NULL` |
| `carryover_in` | NUMERIC(19,4) | Surplus or deficit rolled in from the prior period (0 when rollover is `none`) |
| `available` | NUMERIC(19,4) | **Generated**: `budgeted + activity + carryover_in`. Persisted, indexed, never written by application code |

Unique partial index on `(budget_period_id, budget_category_id) WHERE deleted_at IS NULL`.

### Money handling

Monetary columns are `NUMERIC(19,4)`. The Python layer carries them as `Decimal` end-to-end through schemas, services, and transaction hooks. `Out` schemas (`BudgetOut`, `BudgetSummaryTotals`, `BudgetSuggestionsOut`, `BudgetMoveOut`) deliberately use `float` to preserve the existing JSON wire format; the `Decimal → float` conversion happens at the response boundary. Never use `float` for arithmetic on monetary values.

---

## Periods

### Two base types

| Type | Behavior | Anchor | Examples |
|------|----------|--------|----------|
| `monthly` | Calendar-month aligned, spans `interval` months | Optional (only when `interval > 1`) | Monthly (1), Quarterly (3), Semi-annual (6) |
| `days` | Fixed `interval`-day cycles counted from anchor | Required | Weekly (7), Biweekly (14), Custom (any N) |

### UI presets

| Preset | `period_type` | `period_interval` | Anchor required? |
|--------|---------------|-------------------|------------------|
| Monthly | `monthly` | 1 | No |
| Quarterly | `monthly` | 3 | No |
| Weekly | `days` | 7 | Yes |
| Bi-weekly | `days` | 14 | Yes |
| Custom… | `days` | user input | Yes |

### Boundary math

- **`monthly`, `interval = 1`**: Standard calendar months. Anchor is ignored.
- **`monthly`, `interval > 1`**: Multi-month blocks aligned to `period_anchor` (defaults to January when null, producing calendar-aligned quarters/halves).
- **`days`**: Fixed-length cycles counted from `period_anchor` using floor division (`days_since_anchor // interval`), so periods preceding the anchor still snap correctly.

```mermaid
gantt
    title Same year, four presets
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Monthly (interval=1)
    Jan : 2026-01-01, 31d
    Feb : 2026-02-01, 28d
    Mar : 2026-03-01, 31d
    Apr : 2026-04-01, 30d
    section Quarterly
    Q1 : 2026-01-01, 90d
    Q2 : 2026-04-01, 91d
    section Weekly (anchor Apr 14)
    W1 : 2026-04-14, 7d
    W2 : 2026-04-21, 7d
    W3 : 2026-04-28, 7d
```

### Helper functions

| Function | File | Purpose |
|----------|------|---------|
| `get_period_boundaries(ref, type, anchor, interval)` | `src/budget/periods.py` | Inclusive `(start, end)` for period containing `ref` |
| `get_adjacent_period(start, direction, …)` | `src/budget/periods.py` | Previous (`-1`) or next (`+1`) period |
| `list_periods_for_year(year, …)` | `src/budget/periods.py` | All periods overlapping the given calendar year |

---

## Materialization

A rolling **12 past + current + 12 future periods** are kept materialized at all times. The `daily_budget_materialization` job (registered with the existing scheduler in `src/main.py`, defined in `src/budget/jobs.py`) walks each active Budget and inserts any missing rows. Running it twice is a no-op.

### Lazy first-touch fallback

If a request needs a period outside the materialized window, the service calls `materialization.get_or_create_period(uow, budget, reference_date)` which:

1. Looks up an existing `budget_period` covering the date.
2. If absent, snaps to the period boundary and uses `BudgetPeriodRepository.insert_if_missing` (`INSERT … ON CONFLICT DO NOTHING`) to materialize the row, then re-selects.
3. Calls `ensure_budget_categories` to populate any new `budget_category` rows for tenant categories that don't yet have one (also via `ON CONFLICT DO NOTHING` on the unique partial index).
4. Bulk-inserts allocation rows for the period across all active categories.

The cron is an optimization, not a correctness requirement. The race-safe `INSERT … ON CONFLICT` ensures that two concurrent first-touch writes for the same period don't trip the unique index.

### Adding a category to the budget

Inserting a new `budget_category` (via `service.create_budget_category` or implicit bootstrap from the transaction hook) triggers `materialize_allocations_for_category`, which inserts an allocation row for it across every existing materialized period.

### Period type change

When `PUT /budget` changes any of `period_type` / `period_anchor` / `period_interval`:

1. `BudgetPeriodRepository.delete_future_empty(budget_id, today)` soft-deletes future periods whose allocations are all zeros.
2. `materialize_window` rebuilds the future side of the window with the new boundaries.

Past periods are preserved as historical record.

---

## Activity Storage

Activity is stored on the allocation row. Every transaction write is mirrored into the affected allocation in the same DB transaction.

### Hooks (`src/budget/transaction_hooks.py`)

| Hook | Called from | Effect |
|------|-------------|--------|
| `apply_transaction(uow, txn)` | `transaction.service.create_transaction` | Adds the converted amount to the matching allocation |
| `revert_transaction(uow, txn)` | `transaction.service.delete_transaction` | Subtracts the converted amount |
| `reapply_transaction(uow, old, new)` | `transaction.service.update_transaction` | Reverts old + applies new (handles category swaps and date changes) |

Each call:

1. Resolves the budget for the tenant.
2. Calls `ensure_budget_categories` so new tenant categories get a membership row before activity attribution.
3. Looks up the `budget_category` for `txn.category_id`.
4. Lazy-creates the period covering `txn.date` via `get_or_create_period`.
5. Increments `activity` and either `recurring_activity` (if `txn.recurrent_id is not None`) or `other_activity`.
6. Calls `propagate_carryover_forward` if rollover is enabled on the membership.

Currency conversion: when `txn.currency != budget.primary_currency`, the hook multiplies through `transaction.exchange_rate_value` and the latest `exchange_rate.rate` for the primary currency on `txn.date`. If either value is missing the increment falls back to zero — the transaction is still recorded but its activity contribution is skipped.

### Reconciliation safety net

```
POST /budget/reconcile?period_start=YYYY-MM-DD
```

Runs `BudgetCategoryAllocationRepository.reset_activity_for_period` which zeroes the period's activity columns then writes the SQL-aggregated totals from `transaction.sum_by_categories_in_range_split`. Used when drift is suspected. Not on a schedule.

---

## Rollover

Rollover is configured per `budget_category`:

| `rollover_type` | `carryover_in` of period N+1 | Notes |
|-----------------|------------------------------|-------|
| `none` (default) | Always `0` | Each period stands alone |
| `enabled` | `available` of period N (= `budgeted + activity + carryover_in`) | Surplus *and* overspend roll forward |

`rollover_start_period_id` marks the first period rollover applies. Periods strictly before that point are forced to `carryover_in = 0` even when their `available` would otherwise propagate.

### Propagation

`carryover.propagate_carryover_forward(uow, budget_category_id, from_period_id)`:

```
for each materialized period after from_period_id, in chronological order:
    new_carryover_in = previous_period.available
    if alloc.carryover_in == new_carryover_in: break    # short-circuit, no-op
    alloc.carryover_in = new_carryover_in
    previous = alloc
```

Bounded by the materialized window (≤ 24 row updates). Called whenever an upstream allocation's `budgeted`, `activity`, or `carryover_in` changes — that is, from every `apply_transaction`/`revert_transaction`/`reapply_transaction`, every budget write (`upsert_budget`, `update_budget_by_id`, `delete_budget_by_id`, `move_budget`, `copy_budget`), and every category-level rollover-setting change (`invalidate_carryover_for_categories`).

Income categories never feed into the carryover chain — the propagation is conditioned on the membership's `rollover_type`, and inflow categories conventionally use `none`.

### Operational notes

- No snapshot cache, no `stale_from` markers, no walker. Every value lives on the allocation row and the propagation is idempotent.
- If carryover ever drifts (e.g. a manual DB edit), `POST /budget/reconcile` rebuilds activity from raw transactions and the carryover chain re-propagates.
- Period type changes trigger a re-materialization that rebuilds the carryover chain on the new grid.

---

## API Surface

All endpoints are tenant-scoped, require auth, and live under `src/budget/router.py` (two routers: `/budgets` and `/budget`).

### Allocation endpoints (`/budgets`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/budgets` | Paginated allocations for the current period |
| `GET` | `/budgets/summary?month=YYYY-MM-DD` | Single-call summary for the budget page (per-category numbers, inflow/outflow totals, `general_pool_carryover`) |
| `GET` | `/budgets/activity?month=YYYY-MM-DD` | `{ category_id: activity }` for the period |
| `GET` | `/budgets/periods?year=YYYY` | Period boundaries overlapping the year (lazy-materializes any gaps) |
| `GET` | `/budgets/suggestions?month=…&category_id=…` | 5 chips: previous_budgeted, previous_activity, average_activity_3m, recurring_total, left_to_budget |
| `POST` | `/budgets` | Upsert `budgeted` for `(month, category)` |
| `PUT` | `/budgets/{id}` | Update `budgeted` on an allocation row |
| `POST` | `/budgets/move` | Transfer `budgeted` between two non-income categories within one period |
| `POST` | `/budgets/copy` | Copy `budgeted` values between periods |
| `DELETE` | `/budgets/clear?month=…` | Zero `budgeted` for every allocation in the period |
| `DELETE` | `/budgets/{id}` | Soft-delete an allocation |

### Settings endpoints (`/budget`)

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/budget` | Tenant's `Budget` (period config, base-income mode, primary currency) |
| `PUT` | `/budget` | Update name / `period_type` / `period_anchor` / `period_interval` / `base_income_mode`; period-grid changes trigger re-materialization |
| `POST` | `/budget/reconcile?period_start=…` | Recompute activity for a period from raw transactions |
| `GET` | `/budget/categories` | List `budget_category` rows |
| `POST` | `/budget/categories` | Create or upsert a membership |
| `PUT` | `/budget/categories/{id}` | Update rollover settings, display order, active flag |
| `DELETE` | `/budget/categories/{id}` | Soft-delete a membership |

### `BudgetSummaryOut` shape

```jsonc
{
  "month": "2026-04-01",
  "period_start": "2026-04-01",
  "period_end": "2026-04-30",
  "totals": {
    "inflow":  { "budgeted": …, "activity": …, "available": …, "carryover": …, "recurring_activity": …, "other_activity": … },
    "outflow": { … }
  },
  "categories": [
    {
      "category": { "id": …, "name": …, "group_id": …, "group_name": …, "is_income": false },
      "totals":   { "budget_id": …, "budgeted": …, "activity": …, "available": …, "carryover": …, "recurring_activity": …, "other_activity": … }
    }
  ],
  "general_pool_carryover": 0
}
```

Hidden categories and groups are excluded at query level. The wire format is unchanged from the previous system, which is why the frontend works without modification.

---

## Move Money

`POST /budgets/move` transfers `budgeted` between two non-income categories within the same period.

1. The router parses `BudgetMoveIn` (Pydantic), which enforces `amount > 0`, snaps `month` to a period boundary, and rejects `from_category_id == to_category_id`.
2. The service acquires `uow.toctou_lock(f"move_budget:{from}:{to}:{month}")` — a Postgres advisory lock that auto-releases on commit/rollback.
3. Both `budget_category` rows are looked up; income categories raise `MoveBudgetIncomeCategory`.
4. Both allocation rows are fetched `FOR UPDATE`.
5. If `amount > from_alloc.available` → `MoveBudgetInsufficientFunds` (400).
6. `from_alloc.budgeted -= amount`, `to_alloc.budgeted += amount` (Decimal arithmetic), then `propagate_carryover_forward` runs for both memberships.

The advisory lock is necessary because `available` can be positive purely from `activity` or `carryover_in` even when no `budgeted` row would normally lock the read-modify-write window; a row-level `FOR UPDATE` cannot guard a row that doesn't exist yet.

---

## Base Income mode

`Budget.base_income_mode` controls how the inflow-side "Budgetable" column and the sidebar's "Remaining to Assign" / suggestions chip are computed:

| Mode | Inflow available | Use case |
|------|------------------|----------|
| `expected` | `inflow.budgeted` | "I plan to earn $5,000" |
| `current`  | `inflow.activity` | "I've received $4,200 so far" |
| `larger`   | `max(inflow.budgeted, inflow.activity)` | Optimistic |

`left_to_budget` (returned from `GET /budgets/suggestions`) is `inflow_available + general_pool_carryover − outflow.budgeted`.

---

## Frontend Integration

The frontend reads `GET /budgets/summary` once per period and renders inflow/outflow tables with inline editing.

| Hook | Purpose |
|------|---------|
| `useBudgetSummary(month)` | Raw call to `GET /budgets/summary` |
| `useBudgetsForDisplay(month, baseIncome)` | Splits the response into inflow/outflow groups, computes the displayed `available` per row |
| `useBudgetSuggestions(month, categoryId)` | Lazy-loaded chip data on input focus |
| `useBudgetPeriods(year)` / `useBudgetPeriodsWindow(centerYear)` | Period list for the navigator (3-year window) |
| `useCreateBudget` / `useUpdateBudget` | `POST /budgets` (upsert) / `PUT /budgets/{id}` |
| `useMoveBudget` / `useCopyBudget` / `useClearBudgets` | The corresponding write endpoints |

Inline editing semantics:

- Categories without an allocation render with `id: null` and `$0.00`.
- On blur: `id` exists → `PUT`; `id` is null → `POST` (upsert).
- A `pendingCreates` ref guards against duplicate POSTs during rapid editing.
- `available` returned by the server is authoritative; the frontend recomputes the *displayed* value only for the inflow rows where `base_income_mode` selects between budgeted/activity/larger.

---

## Repositories and Services — Quick Map

| Layer | File | Responsibility |
|-------|------|----------------|
| Models | `src/budget/models.py` | `Budget`, `BudgetCategory`, `BudgetPeriod`, `BudgetCategoryAllocation` |
| Repos | `src/budget/repositories.py` | Tenant-scoped queries; `insert_if_missing` (period) and `bulk_insert_missing` (category, allocation) for race-safe materialization |
| Service | `src/budget/service.py` | `get_budget_settings`, `get_tenant_period_config`, `update_budget_settings`, `upsert_budget`, `move_budget`, `copy_budget`, `clear_budgets_for_period`, `get_budget_summary`, `get_budget_suggestions`, `reconcile_period`, `invalidate_carryover_for_categories` |
| Materialization | `src/budget/materialization.py` | `materialization_window`, `ensure_budget_categories`, `materialize_period`, `materialize_window`, `get_or_create_period`, `materialize_allocations_for_category` |
| Carryover | `src/budget/carryover.py` | `propagate_carryover_forward` |
| Hooks | `src/budget/transaction_hooks.py` | `apply_transaction`, `revert_transaction`, `reapply_transaction` |
| Periods | `src/budget/periods.py` | `get_period_boundaries`, `get_adjacent_period`, `list_periods_for_year` |
| Job | `src/budget/jobs.py` | `run_daily_budget_materialization` |
| Router | `src/budget/router.py` | All endpoints listed above |
| Schemas | `src/budget/schemas.py` | All In/Out shapes, period-boundary validators, RolloverType regex |
| Constants | `src/budget/constants.py` | RBAC permissions, `BudgetRolloverType`, `BudgetBaseIncomeMode` |
| Exceptions | `src/budget/exceptions.py` | `BudgetCategoryNotFound`, `MoveBudgetSameCategory`, `MoveBudgetIncomeCategory`, `MoveBudgetInsufficientFunds` |

---

## Tests

| Path | Coverage |
|------|----------|
| `tests/integration/domain/test_budget.py` | Materialization idempotency and race-safety, transaction-hook apply/revert/reapply (including category swap), carryover propagation, `move_budget` invariants, `BudgetPeriodRepository` tenant isolation |
| `tests/integration/domain/test_dashboard.py` | Dashboard endpoints that read `budget_category_allocation.budgeted` via `get_budgeted_by_category` |
| `tests/integration/audit/test_audit_instrumentation.py` | Budget writes emit audit log rows |

The rewrite migration is `backend/alembic/versions/2026-04-26_recreate_budget_system.py` (revision `7d2f1b9a6c43`) — drops the old `budget` table, creates the four new tables, and bootstraps one `Budget` row per tenant.
