# Scale `run_daily_budget_materialization`

## Context

`backend/src/budget/jobs.py` runs nightly to keep each tenant's rolling 12-past + 12-future budget-period window materialized. Today it:

- `SELECT *` all non-deleted Budgets into a Python list,
- iterates serially,
- opens a fresh `UnitOfWork` (= new connection) per tenant,
- calls `materialize_window`, which calls `materialize_period` 25 times,
- and inside each `materialize_period` performs `find_for_period_and_category` **once per `budget_category`** (an N+1 with N ≈ category count, ~30 in practice).

Steady-state cost is roughly `1 SELECT + N × ~875 queries` per night. At ~100 tenants this finishes in seconds; at ~10 000 tenants it pegs one DB connection for hours and emits ~9M queries. The `INSERT … ON CONFLICT DO NOTHING` shape is correct and the lazy first-touch fallback (`get_or_create_period` in the request path) makes the cron a *correctness optimization*, not a hard requirement — but we still want the cron to be cheap and finish in a single-digit-minute window.

This spec covers five changes from the review, in increasing scope:

| # | Change | LOC | Speedup expectation | Scope it unlocks |
|---|--------|-----|---------------------|------------------|
| 1 | Batch inner per-period allocation lookup | ~30 | 25–30× per budget | mid hundreds → low thousands of tenants |
| 2 | Bound-concurrent tenant fan-out | ~20 | 10× wall clock | low thousands → ~5k |
| 3 | Stream tenants with `yield_per` | ~10 | constant memory at any tenant count | unblocks higher fan-out |
| 4 | `last_extended_through DATE` on `Budget` | ~50 + migration | per-tenant work → 1 period in steady state | 5k → 100k+ |
| 6 | SQL-only `INSERT … SELECT` materialization | ~100 + perf testing | application loop → single statement | 100k+ |

(The intermediate "5: queue per-tenant work" step from the original review is intentionally **not** in this plan — once 1+2+4 land we'd revisit whether queueing is needed, since the daily run becomes a near no-op in steady state.)

Each change ships behind the existing `daily_budget_materialization` job, preserves the `INSERT … ON CONFLICT DO NOTHING` race-safety contract, and continues to tolerate the cron being skipped or partial.

---

## Change 1 — Batch the inner per-period lookup

### Today

`materialize_period` (`backend/src/budget/materialization.py:122-160`) loops over `budget_categories` and for each calls `uow.budget_category_allocations.find_for_period_and_category(period.id, bc.id)` to decide whether to enqueue a row for `bulk_insert_missing`. With 30 categories that's 30 SELECTs per period, 750 per budget per day.

### Change

Replace the per-category SELECT with one SELECT that returns the existing `(budget_category_id)` set for the period, then build the candidate rows from `budget_categories \ existing_ids`. `bulk_insert_missing` already does `ON CONFLICT DO NOTHING`, so the existence check could be dropped entirely — but keeping it lets us also populate the `carryover_in` field correctly for first-time materialization (which depends on the previous period's `available`).

```python
async def materialize_period(uow, budget, period_start, period_end):
    period = await uow.budget_periods.insert_if_missing(
        budget.id, period_start, period_end
    )
    budget_categories = await ensure_budget_categories(uow, budget)
    existing_bc_ids = {
        a.budget_category_id
        for a in await uow.budget_category_allocations.list_for_period(period.id)
    }
    previous = await uow.budget_periods.previous_period(budget.id, period_start)
    rollover_starts = (
        await uow.budget_category_allocations.list_for_period(previous.id)
        if previous is not None
        else []
    )
    prev_available_by_bc = {a.budget_category_id: a.available for a in rollover_starts}

    rows = []
    for bc in budget_categories:
        if bc.id in existing_bc_ids:
            continue
        carryover = ZERO
        if (
            bc.rollover_type == BudgetRolloverType.ENABLED
            and bc.rollover_start_period_id is not None
            and previous is not None
        ):
            carryover = prev_available_by_bc.get(bc.id, ZERO)
        rows.append(
            {
                "budget_period_id": period.id,
                "budget_category_id": bc.id,
                "carryover_in": carryover,
            }
        )
    await uow.budget_category_allocations.bulk_insert_missing(rows)
    return period
```

Drops 30 SELECTs to 2 (current period + previous period) per `materialize_period` call.

### Files

- `backend/src/budget/materialization.py` — `materialize_period`, plus equivalent fix in `materialize_allocations_for_category`.
- `backend/tests/integration/domain/test_budget.py` — assert allocation count after `materialize_window` and after re-running it (already covered by `test_materialize_window_is_idempotent`); add a fixture-level assert that no period contains duplicate `(budget_period_id, budget_category_id)` rows.

### Verification

- Existing `test_materialize_window_is_idempotent` and `test_get_or_create_period_is_race_safe` keep passing.
- Add a micro-benchmark: seed N=30 categories × 25 periods, run `materialize_window` twice, assert ≤ 60 SELECTs the first time and ≤ 30 the second (`pytest --capture=tee-sys` with a `pg_stat_statements` reset, or instrument `AsyncSession.execute` for the test).

---

## Change 2 — Bound-concurrent tenant fan-out

### Today

`run_daily_budget_materialization` is a serial `for budget in budgets:` loop. With ~50ms per tenant in steady state it scales linearly: 100 tenants ≈ 5s, 10 000 ≈ 500s.

### Change

Use `asyncio.gather` with a semaphore sized to the available DB connection budget. The pool default is `pool_size=10, max_overflow=20`, so a semaphore of `min(pool_size, 10)` keeps us safely under the cap and amortizes the per-tenant connection acquire.

```python
import asyncio
from typing import Iterable

from src.budget.materialization import materialize_window
from src.budget.models import Budget
from src.unit_of_work import UnitOfWork

CONCURRENCY = 10  # pin to DB pool size; raise after benchmarking


async def _materialize_one(budget_id: int, tenant_id: int, today: date, sem: asyncio.Semaphore) -> None:
    async with sem, UnitOfWork(tenant_id=tenant_id) as uow:
        budget = await uow.budgets.get_by_id(budget_id)
        await materialize_window(uow, budget, today)


async def run_daily_budget_materialization() -> None:
    today = date.today()
    sem = asyncio.Semaphore(CONCURRENCY)
    async with UnitOfWork() as uow:
        result = await uow.session.execute(
            select(Budget.id, Budget.tenant_id).where(Budget.deleted_at.is_(None))
        )
        rows = result.all()
    await asyncio.gather(*(
        _materialize_one(b_id, t_id, today, sem) for b_id, t_id in rows
    ))
```

A failure in one tenant raises into the gather, which (via default behavior) cancels siblings. Switch to `return_exceptions=True` and log+continue on per-tenant errors so one bad tenant doesn't black-hole the whole nightly run.

### Files

- `backend/src/budget/jobs.py` — rewrite of `run_daily_budget_materialization`.
- `backend/src/settings.py` (optional) — expose `BUDGET_MATERIALIZATION_CONCURRENCY` env var so we can tune in prod without redeploy.
- `backend/tests/unit/budget/test_jobs.py` (new) — `_materialize_one` semaphore behavior, `return_exceptions=True` per-tenant failure isolation, and that the same tenant isn't started twice.

### Verification

- Stand up 50 fixture tenants, run the job, assert wall-clock ≈ `(50 / CONCURRENCY) × per_tenant_time` rather than `50 × per_tenant_time`.
- Inject a one-tenant failure (e.g. a missing FK) and assert the job logs the error and finishes the other 49.
- Confirm pool exhaustion alarms via Postgres `pg_stat_activity` are not triggered at peak fan-out.

---

## Change 3 — Stream tenants with `yield_per`

### Today

`select(Budget).where(Budget.deleted_at.is_(None))` materializes every Budget in memory before the loop starts. Negligible at 10k tenants (one row each, ~200B), but bounds memory and lets us interleave the fetch with the fan-out workers.

### Change

Use SQLAlchemy's `.execution_options(yield_per=N)` to stream rows in chunks. With async, the idiomatic pattern is `await result.partitions(size)`:

```python
async with UnitOfWork() as uow:
    stream = await uow.session.stream(
        select(Budget.id, Budget.tenant_id)
        .where(Budget.deleted_at.is_(None))
        .execution_options(yield_per=500)
    )
    async for partition in stream.partitions():
        await asyncio.gather(*(
            _materialize_one(b_id, t_id, today, sem)
            for b_id, t_id in partition
        ), return_exceptions=True)
```

Each partition (default 500 rows) is dispatched into the gather with the semaphore still bounding parallel work. Memory stays flat at ≤ partition_size budgets in flight.

### Files

- `backend/src/budget/jobs.py` — wrap the gather in an `async for partition`.
- `backend/tests/unit/budget/test_jobs.py` — already-existing tests still pass; add one that seeds 1 200 tenants with a small yield_per (say 100) and asserts the partition loop runs ≥ 12 times.

### Verification

- Production: confirm the job's resident memory plateaus rather than growing with tenant count via the existing process metrics.
- Functional: identical to Change 2 — same allocation rows produced, same idempotency.

---

## Change 4 — `last_extended_through` on `Budget`

### Today

Every nightly run re-checks all 25 periods of every budget regardless of whether anything has changed since yesterday. In steady state, only one new future period actually needs to be added (today's `+12 future` rolls forward by one). We pay 25× the necessary work.

### Change

Add a `last_extended_through DATE NULL` column on `budget`. The cron computes the current "right edge" of the window (the `period_end` of `current_period + 12 future`); if `budget.last_extended_through >= right_edge`, skip this tenant entirely. Otherwise materialize from `last_extended_through + 1 day` forward and update the column.

```sql
ALTER TABLE budget ADD COLUMN last_extended_through DATE NULL;
```

```python
async def _materialize_one(...):
    async with sem, UnitOfWork(tenant_id=tenant_id) as uow:
        budget = await uow.budgets.get_by_id(budget_id)
        right_edge = _window_right_edge(today, budget)
        if budget.last_extended_through is not None and budget.last_extended_through >= right_edge:
            return  # already current
        await materialize_window(uow, budget, today)
        budget.last_extended_through = right_edge
        await uow.session.flush()
```

**Past periods**: also worth tracking? No — the past side of the window doesn't grow; once the daily job has materialized the 12 prior periods for a budget, they don't change shape. Tracking only the right edge is enough.

**Period-config changes**: when `update_budget_settings` re-materializes, it must clear `last_extended_through` (or set it to today's right edge for the new grid). Existing call site at `service.py:99` already calls `materialize_window`; add a `budget.last_extended_through = None` reset there.

**Lazy first-touch path**: must NOT touch `last_extended_through` (it materializes a single off-window period, not the whole window).

### Files

- `backend/src/budget/models.py` — `Budget.last_extended_through` column.
- `backend/alembic/versions/<ts>_add_last_extended_through_to_budget.py` — additive migration; nullable column, default NULL, no backfill (the column is implicitly populated on the next nightly run).
- `backend/src/budget/jobs.py` — early-return shortcut on the right-edge check.
- `backend/src/budget/materialization.py` — expose a `materialization_window_right_edge(today, budget)` helper for the job.
- `backend/src/budget/service.py:update_budget_settings` — reset `last_extended_through` when the period grid changes.

### Verification

- Run the cron twice the same day — second run should observe every budget as already-current and exit in O(SELECT all budgets) time.
- Move the system clock forward one day, run again — expect each budget to materialize exactly one new period.
- Change `period_type` on one tenant via `PUT /budget`; the next cron run must re-materialize for that tenant only.
- Snapshot per-period query counts in `pg_stat_statements` before and after to confirm steady-state work dropped roughly 25×.

---

## Change 6 — SQL-only `INSERT … SELECT` materialization

### Today

After Changes 1–4 the loop is: per tenant, fetch `budget_categories`, fetch `budget_periods` covering the new edge, build candidate `(budget_category_id, budget_period_id)` rows in Python, send a bulk INSERT. The Python round-trips are minimal but each tenant is still N+M queries.

### Change

Materialize a tenant's missing allocation rows in **one** statement using `generate_series` (for the periods), `LATERAL` joins (for active categories), and `INSERT … SELECT … ON CONFLICT DO NOTHING`. The shape is roughly:

```sql
WITH window_periods AS (
  SELECT
    bp.id AS budget_period_id,
    bp.budget_id,
    bp.period_start,
    bp.period_end,
    LAG(bp.id) OVER (PARTITION BY bp.budget_id ORDER BY bp.period_start) AS previous_period_id
  FROM budget_period bp
  WHERE bp.budget_id = :budget_id AND bp.deleted_at IS NULL
),
prev_available AS (
  SELECT bca.budget_period_id, bca.budget_category_id, bca.available
  FROM budget_category_allocation bca
  JOIN window_periods wp ON wp.budget_period_id = bca.budget_period_id
  WHERE bca.deleted_at IS NULL
)
INSERT INTO budget_category_allocation (
  budget_period_id, budget_category_id, carryover_in
)
SELECT
  wp.budget_period_id,
  bc.id,
  COALESCE(
    CASE
      WHEN bc.rollover_type = 'enabled' AND bc.rollover_start_period_id IS NOT NULL
      THEN pa.available
      ELSE 0
    END,
    0
  )
FROM window_periods wp
CROSS JOIN budget_category bc
LEFT JOIN prev_available pa
       ON pa.budget_period_id = wp.previous_period_id
      AND pa.budget_category_id = bc.id
WHERE bc.budget_id = :budget_id
  AND bc.deleted_at IS NULL
  AND bc.is_active = true
ON CONFLICT (budget_period_id, budget_category_id)
WHERE deleted_at IS NULL DO NOTHING;
```

Period rows themselves can be inserted with a similar pattern using `generate_series` for monthly windows; the `days` period type doesn't fit `generate_series` cleanly so the period insert may stay in Python while only the allocation insert moves to SQL.

### Why we don't ship this first

It collapses the per-tenant loop into a near-constant database call, but:

- The CTE references `rollover_type = 'enabled'` as a literal — if we change the enum it has to update in lockstep with `BudgetRolloverType`.
- It bypasses the audit-context wiring we get for free through `BaseRepository.create`. The cron currently doesn't write audit rows, so this is fine **today**, but if we ever decide to audit allocation creation we'd need to either re-introduce a row-level path or attach a trigger.
- It's harder to instrument and step-debug than the Python loop.

So land this only after Changes 1–4 are in production for a release cycle and we know we still need the throughput. Validate by replaying a snapshot of prod data through both the Python and SQL paths and asserting equal allocation rowsets.

### Files

- `backend/src/budget/repositories.py` — `BudgetCategoryAllocationRepository.bulk_materialize_window(budget_id)` returning the count of inserted rows.
- `backend/src/budget/jobs.py` — call the repo method instead of `materialize_window` for the cron path. Keep `materialize_window` for the lazy path (which only ever materializes a single period, not the whole window).
- `backend/tests/integration/domain/test_budget.py` — explicit equivalence test: produce the same allocation set via the Python path and the SQL path on the same fixtures.

### Verification

- Replay test: seed 100 tenants × 30 categories × 25 periods through the Python path (Changes 1–4); seed an identical 100 tenants through the SQL path; `EXCEPT` the two sets and assert empty.
- pgBadger or `pg_stat_statements` before/after: per-tenant query count drops from O(periods + categories) to O(1).
- Wall clock at 10k tenants drops to seconds.

---

## Out of scope

- **Queueing** (Celery/RQ/Arq). Once Change 4 lands, the daily run is a near no-op and we'd take on operational complexity for marginal benefit. Re-evaluate when the SQL path also lands and the bottleneck shifts elsewhere.
- **Past-period drift detection.** The existing `POST /budget/reconcile` endpoint already covers this surface; it doesn't need to live in the cron.
- **Multi-budget per tenant.** Locked at 1 by `uq_budget_tenant_active`; the loop currently iterates over `Budget`, not `Tenant`, so the eventual lift would be no-op here.

## Roll-out order

1. Land Changes 1 and 2 in one PR, behind no flag (idempotent + race-safe + correctness fallback intact). Watch a week of cron logs.
2. Land Change 3 in a small follow-up.
3. Land Change 4 with the migration; verify the `pg_stat_statements` drop in staging before pushing to prod.
4. Sit for a release, then land Change 6 if (a) tenant count crossed ~10k and (b) the cron's 95p still trends up.

## Verification (cross-cutting)

```bash
cd backend
uv run ruff check src tests alembic/versions
uv run pytest tests/integration/domain/test_budget.py -q
uv run pytest tests/unit/budget -q

docker compose up -d db
uv run alembic upgrade head
uv run alembic heads      # must show a single head after each migration

uv run python -m src.budget.jobs   # one-shot run
```

Then exercise: a brand-new tenant gets a Budget on first request; the cron the next morning materializes its window; the second nightly run is a no-op for everyone whose `last_extended_through` is current; `POST /budget/reconcile` continues to work as the safety net.
