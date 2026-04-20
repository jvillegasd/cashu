# Budget System

Complete reference for the Cashu budget allocation, tracking, and period management system.

## Overview

The budget system lets users allocate funds across expense categories per period, track spending against allocations, and manage unused balances via rollover. It supports flexible period types (monthly, quarterly, weekly, biweekly, or custom day intervals) and adapts all calculations to the user's configured cycle.

**Core principle**: `budgeted` remains the only user-authored budget amount stored per period. `activity` is still derived from transactions, `available` is still assembled at read time, and rollover is now backed by a derived `budget_carryover` snapshot cache so summary reads do not have to replay full history every time.

---

## Architecture at a Glance

The backend is organised as a thin router on top of a stateless service module. Persistence goes through a per-request `UnitOfWork` (`uow`) which owns the database session, lazy-loads tenant-scoped repositories, and exposes `uow.toctou_lock(key)` for advisory locking.

```
┌─────────────┐   HTTP   ┌──────────┐   ┌─────────────┐   ┌──────────────┐
│  frontend   │ ───────► │  router  │ ► │   service   │ ► │ repositories │
└─────────────┘          │  (thin)  │   │  (business  │   │ (SQLAlchemy, │
                         └──────────┘   │   logic)    │   │  tenant-aware│
                                        └─────────────┘   └──────────────┘
                                              │                   │
                                              ▼                   ▼
                                        ┌─────────────────────────────┐
                                        │        UnitOfWork           │
                                        │  - AsyncSession             │
                                        │  - lazy repos               │
                                        │  - toctou_lock(key)         │
                                        └─────────────────────────────┘
```

Every budget request follows the same shape:

1. Router resolves the user's period config (`period_type`, `anchor`, `interval`) from `user_setting`.
2. Router snaps the request's `month` param to the containing period via `get_period_boundaries()`.
3. Service receives the fully-resolved `(period_start, period_end, period_type, anchor, interval)` and does the work.
4. Repositories execute tenant-scoped, soft-delete-aware queries.

### Entity relationships

```mermaid
erDiagram
    USER_SETTING ||--|| AUTH_USER : "per user"
    AUTH_USER ||--o{ TENANT : "member of"
    TENANT ||--o{ BUDGET : owns
    TENANT ||--o{ BUDGET_CARRYOVER : owns
    TENANT ||--o{ CATEGORY : owns
    TENANT ||--o{ CATEGORY_GROUP : owns
    TENANT ||--o{ TRANSACTION : owns

    CATEGORY_GROUP ||--o{ CATEGORY : groups
    CATEGORY ||--o{ BUDGET : "one per period"
    CATEGORY ||--o{ BUDGET_CARRYOVER : "one per closed period"
    CATEGORY ||--o{ TRANSACTION : "activity source"

    BUDGET {
        bigint id PK
        date month "period_start"
        numeric budgeted
        int category_id FK
        int tenant_id FK
        timestamp deleted_at "soft delete"
    }
    BUDGET_CARRYOVER {
        bigint id PK
        date period_start
        numeric accumulated
        timestamptz computed_at
        int category_id FK
        int tenant_id FK
        timestamp deleted_at "derived cache row"
    }
    CATEGORY {
        bigint id PK
        string name
        bool treat_as_income
        bool hidden
        string rollover_type "none|same_category|general_pool"
        date rollover_start_month "nullable"
        int category_group_id FK "nullable"
    }
    CATEGORY_GROUP {
        bigint id PK
        string name
        bool treat_as_income
        bool hidden
    }
    USER_SETTING {
        bigint id PK
        int user_id FK
        string budget_period_type "monthly|days"
        timestamp budget_period_anchor
        int budget_period_interval
        string base_income "expected|current|larger"
        string primary_currency
    }
    TRANSACTION {
        bigint id PK
        date date
        numeric amount
        int category_id FK
        int recurrent_id FK "nullable"
    }
```

Key constraints (enforced at the DB layer):

- `budget` has a unique composite index on `(month, category_id, tenant_id)` — one allocation per category per period per tenant.
- All tables inherit `tenant_id` + `deleted_at` from `TenantableBase`, so every repository query auto-filters.
- `rollover_start_month` is `NULL` when `rollover_type = 'none'`; Pydantic enforces this coupling on create/update.

Source: `backend/src/budget_allocation/models.py:16-33`, `backend/src/category/models.py`, `backend/src/auth/models.py` (UserSetting), `backend/src/transaction/models.py`.

---

## Data Model

### Budget Table

One record per category per period per tenant.

| Column | Type | Description |
|--------|------|-------------|
| `id` | BIGINT PK | Auto-increment |
| `month` | DATE | Period start date (e.g., `2026-04-01` for April or `2026-04-14` for a week starting that day) |
| `budgeted` | NUMERIC(19,4) | User's allocation for this category in this period |
| `category_id` | INT FK | References `category.id` |
| `tenant_id` | INT FK | Tenant isolation |
| `created_at` | TIMESTAMP | Auto-set |
| `updated_at` | TIMESTAMP | Auto-set on change |
| `deleted_at` | TIMESTAMP | Soft-delete marker |

**Unique constraint**: `(month, category_id, tenant_id)` — one budget per category per period.

### Budget Carryover Table

Derived snapshot table used to cache rollover state.

| Column | Type | Description |
|--------|------|-------------|
| `id` | BIGINT PK | Auto-increment |
| `period_start` | DATE | Closed period this snapshot represents |
| `accumulated` | NUMERIC(19,4) | Category ending balance at the end of the period |
| `computed_at` | TIMESTAMPTZ | Last recompute timestamp |
| `category_id` | INT FK | References `category.id` |
| `tenant_id` | INT FK | Tenant isolation |
| `deleted_at` | TIMESTAMP | Present via base model, but rows are invalidated with hard delete |

**Unique constraint**: `(tenant_id, category_id, period_start)` — one snapshot per category per closed period.

### Computed Fields (Never Stored)

| Field | Formula | Source |
|-------|---------|--------|
| `activity` | Sum of transactions in the period for the category | `TransactionRepository` |
| `recurring_activity` | Transactions where `recurrent_id IS NOT NULL` | Transaction split query |
| `other_activity` | Transactions where `recurrent_id IS NULL` | Transaction split query |
| `available` | `budgeted + activity + carryover` | Computed in service/frontend |
| `carryover` | Latest prior accumulated ending balance for rollover categories | Snapshot-backed `_compute_carryover_for_categories` |

### Related Settings (on `user_setting` table)

| Column | Type | Default | Description |
|--------|------|---------|-------------|
| `budget_period_type` | VARCHAR(20) | `"monthly"` | `"monthly"` or `"days"` |
| `budget_period_anchor` | TIMESTAMP WITH TZ | NULL | Anchor date for day-based periods |
| `budget_period_interval` | INT | 1 | Multiplier: 1=monthly, 3=quarterly, 7=weekly, 14=biweekly |
| `base_income` | VARCHAR(20) | `"expected"` | How inflow available is computed |

### Category Rollover Fields (on `category` table)

| Column | Type | Default | Description |
|--------|------|---------|-------------|
| `rollover_type` | VARCHAR(20) | `"none"` | `"none"`, `"same_category"`, or `"general_pool"` |
| `rollover_start_month` | DATE | NULL | When to begin tracking rollover (required if type != none) |

---

## Budget Periods

### Two Base Types

| Type | Behavior | Anchor Required | Examples |
|------|----------|-----------------|----------|
| `monthly` | Calendar-month aligned, spans `interval` months | Only if interval > 1 | Monthly (1), Quarterly (3), Semi-annual (6) |
| `days` | Fixed `interval`-day cycles counted from anchor | Yes | Weekly (7), Biweekly (14), Custom (any N) |

### UI Presets

Users see friendly preset names that map to base type + interval:

| Preset | Stored `type` | Stored `interval` | Anchor? |
|--------|---------------|-------------------|---------|
| Monthly | `monthly` | 1 | No |
| Weekly | `days` | 7 | Yes |
| Bi-weekly | `days` | 14 | Yes |
| Quarterly | `monthly` | 3 | No |
| Custom... | `days` | user input | Yes |

A natural language summary is displayed below the preset selector:
- Monthly: *"Your budget resets every month."*
- Weekly: *"Your budget resets every week, starting from Tuesday, April 14, 2026."*
- Quarterly: *"Your budget resets every 3 months."*

### Period Boundary Math

**Monthly** (interval = 1): Standard calendar months. Jan 1-31, Feb 1-28/29, etc. Anchor is ignored.

**Monthly** (interval > 1): Multi-month blocks aligned to the anchor month (defaults to January when anchor is null, producing calendar-aligned quarters/semesters). Given anchor=Jan and interval=3: Q1 = Jan 1 – Mar 31, Q2 = Apr 1 – Jun 30, etc.

**Days**: Fixed-length cycles counted from `anchor`. Given anchor = Tue Apr 14 and interval = 7: periods are Apr 14–20, Apr 21–27, Apr 28 – May 4. Periods before the anchor use floor division: `period_num = days_since_anchor // interval` (Python's `//` gives correct floor behaviour for negative numerators).

### Timeline illustration

The same reference date falls into very different periods depending on `(type, interval, anchor)`. Each row below is the same calendar with a different preset applied.

```mermaid
gantt
    title Monthly, interval=1 (anchor ignored)
    dateFormat YYYY-MM-DD
    axisFormat %b
    section 2026
    Jan : m1, 2026-01-01, 31d
    Feb : m2, 2026-02-01, 28d
    Mar : m3, 2026-03-01, 31d
    Apr : m4, 2026-04-01, 30d
    May : m5, 2026-05-01, 31d
    Jun : m6, 2026-06-01, 30d
```

```mermaid
gantt
    title Monthly, interval=3 (quarterly, anchor = Jan 1)
    dateFormat YYYY-MM-DD
    axisFormat %b
    section 2026
    Q1 Jan-Mar : q1, 2026-01-01, 90d
    Q2 Apr-Jun : q2, 2026-04-01, 91d
    Q3 Jul-Sep : q3, 2026-07-01, 92d
    Q4 Oct-Dec : q4, 2026-10-01, 92d
```

```mermaid
gantt
    title Days, interval=7 (weekly, anchor = Tue Apr 14 2026)
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Periods
    Week 1 (Tue-Mon) : w1, 2026-04-14, 7d
    Week 2 (Tue-Mon) : w2, 2026-04-21, 7d
    Week 3 (Tue-Mon) : w3, 2026-04-28, 7d
    Week 4 (Tue-Mon) : w4, 2026-05-05, 7d
```

```mermaid
gantt
    title Days, interval=14 (biweekly, anchor = Tue Apr 14 2026)
    dateFormat YYYY-MM-DD
    axisFormat %b %d
    section Periods
    Biweek 1 : b1, 2026-04-14, 14d
    Biweek 2 : b2, 2026-04-28, 14d
    Biweek 3 : b3, 2026-05-12, 14d
```

For all four presets the containing period of any date is computed by the same function: `get_period_boundaries(reference_date, period_type, anchor, interval) → (start, end)` — both ends inclusive.

### Key Functions

| Function | Returns | Purpose |
|----------|---------|---------|
| `get_period_boundaries(ref, type, anchor, interval)` | `(start, end)` | Period containing `ref` |
| `get_adjacent_period(current_start, direction, …)` | `(start, end)` | Previous (`-1`) or next (`+1`) period |
| `list_periods_for_year(year, …)` | `[(start, end), …]` | All periods overlapping the given calendar year |

**Location**: `backend/src/budget_allocation/periods.py` (`get_period_boundaries` at line 27, `get_adjacent_period` at line 78, `list_periods_for_year` at line 98).

---

## Rollover System

### How It Works

Categories can carry unused budget forward to the next period. Rollover is configured per category with two settings:

1. **Rollover Type**: Controls where unused funds go
   - `none` — Budget resets each period (default)
   - `same_category` — Surplus/deficit stays on the category (envelope budgeting)
   - `general_pool` — Surplus returns to the shared "Remaining to Assign" pool

2. **Rollover Start Month**: The date from which rollover tracking begins. Carryover into period `P` is the ending balance of the immediately previous eligible period, and that ending balance is cumulative because each snapshot already includes prior rollover history.

### Carryover Computation

Cashu now uses a cache-first snapshot model:

1. Snap each category's `rollover_start_month` to a real period boundary.
2. Look up the latest `budget_carryover` row with `period_start < requested_period_start`.
3. If that row is the immediately previous period, use its `accumulated` value directly as the carryover into the requested period.
4. If snapshots are missing, walk only the missing gap, persist new snapshots, and return the last accumulated balance.

The arithmetic is unchanged from the original walker; only the storage and read path changed. See [`rollover.md`](rollover.md) for the dedicated rollover reference.

```mermaid
flowchart TD
    A([get_budget_summary called for month P]) --> B[Collect all visible categories]
    B --> C{Filter rollover candidates}
    C -->|rollover_type != NONE<br/>AND rollover_start_month &lt; P<br/>AND not is_income| D[Snap each start_month<br/>to its period boundary]
    C -->|otherwise| X[skip — contributes 0]
    D --> E[Fetch latest snapshot<br/>period_start &lt; P]
    E --> F{Snapshot for<br/>immediately previous period?}
    F -->|yes| J[carryover_of_cat = snapshot.accumulated]
    F -->|no| G[Walk only the missing gap]
    G --> H[Batch fetch budgeted/activity<br/>for the gap periods]
    H --> I[Upsert new snapshots]
    I --> J[carryover_of_cat = final accumulated]
    J --> K{rollover_type?}
    K -->|SAME_CATEGORY| L[displayed on category row<br/>available = budgeted + activity + carryover]
    K -->|GENERAL_POOL| M[aggregated into<br/>general_pool_carryover<br/>carryover on category = 0]
    L --> Z([assemble BudgetSummaryOut])
    M --> Z
    X --> Z
```

**Accumulation formula** (used for cold rebuilds and gap fills):

```python
for p_start, _ in periods:
    if p_start < cat_start:
        continue
    budgeted = budgeted_by_period.get(p_start, {}).get(cid, 0)
    activity = activity_by_period.get(p_start, {}).get(cid, 0)
    available = budgeted + activity + accumulated
    accumulated = available
snapshot[cid, p_start] = accumulated
```

Key properties:

- **Outflow-only**: Income categories are filtered out; carryover never applies to them.
- **Strictly historical**: The target period's own budget and activity never feed its own carryover.
- **Snapshot-backed**: Warm reads use the latest prior snapshot directly; cold reads rebuild only the missing suffix.
- **Batched gap rebuilds**: Budgeted amounts and activity totals are fetched once per period across all rollover categories in the missing gap.
- **Two routing branches**: `SAME_CATEGORY` surfaces on the row's `available`; `GENERAL_POOL` adds to `BudgetSummaryOut.general_pool_carryover`.

Location: `backend/src/budget_allocation/service.py` (`_compute_carryover_for_categories`, `_walk_carryover_gap`), `backend/src/budget_allocation/repositories.py` (`BudgetCarryoverRepository`).

### Validation

Creating or updating a category enforces:
- If `rollover_type != "none"`, `rollover_start_month` is required
- If `rollover_type == "none"`, `rollover_start_month` is cleared to NULL

---

## Budget Suggestions

When a user focuses a budget input field, up to 5 contextual suggestion chips appear:

| Chip | Value | Description |
|------|-------|-------------|
| Previous Budgeted | `previous_budgeted` | What was allocated in the prior period |
| Previous Spent | `previous_activity` | Actual spending in the prior period (absolute value) |
| 3-Period Average | `average_activity_3m` | Average spending across the 3 prior periods |
| Recurring Total | `recurring_total` | Sum of recurring transactions in the current period |
| Left to Budget | `left_to_budget` | Remaining assignable income after all outflow allocations |

**`left_to_budget` formula**: Respects the user's `base_income` setting:
- `"expected"`: `inflow_budgeted + general_pool_carryover - outflow_budgeted`
- `"current"`: `inflow_activity + general_pool_carryover - outflow_budgeted`
- `"larger"`: `max(inflow_budgeted, inflow_activity) + general_pool_carryover - outflow_budgeted`

Chips with `null` values (no historical data) are hidden. Clicking a chip populates the input field.

---

## Move Money

Users can transfer budget between outflow categories within the same period.

### Rules

- Both categories must exist and belong to the user's tenant
- Both must be outflow (income categories rejected, including categories whose group has `treat_as_income`)
- Amount must be > 0
- Source must have sufficient available balance (`budgeted + activity + same_category_carryover`)
- A transaction-scoped **advisory lock** (`uow.toctou_lock("move_budget:{cat}:{period}")`) serialises concurrent moves on the same source envelope. This is required because a category can have positive `available` from activity or carryover **without a budget row existing yet**, so a `SELECT … FOR UPDATE` on the budget row cannot guard that case. See the sequence diagram in [Request flows](#request-flows).

### Operation

1. Acquire `uow.toctou_lock` for `(source_category, period_start)` — blocks until granted, auto-released on commit/rollback.
2. Fetch source budget row with `for_update=True` (belt-and-suspenders when the row does exist).
3. Compute source `available` via `_compute_category_available`.
4. Reject with `400` if `amount > available`.
5. Decrease source `budgeted` by `amount` (upsert: update or create).
6. Increase target `budgeted` by `amount` (upsert: update or create).

Source budgets are allowed to go negative when `available` still covers the move (because activity or carryover is positive).

Location: `backend/src/budget_allocation/service.py:364` (`move_budget`), `backend/src/unit_of_work.py:125` (`toctou_lock`).

---

## Base Income Setting

Controls how the inflow side of the budget is interpreted:

| Mode | Inflow Available | Use Case |
|------|-----------------|----------|
| `expected` | The budgeted amount | "I plan to earn $5,000" |
| `current` | Actual income activity | "I've received $4,200 so far" |
| `larger` | `max(budgeted, activity)` | Optimistic: use whichever is higher |

This affects:
- The "Budgetable" column in the Inflow table
- The "Remaining to Assign" in the sidebar
- The "Left to Budget" suggestion chip

---

## API Endpoints

All endpoints are tenant-scoped and require authentication.

### Read Operations

| Method | Route | Description | Key Params |
|--------|-------|-------------|------------|
| GET | `/budgets` | List budgets with pagination/filtering | `page`, `page_size`, filters |
| GET | `/budgets/summary?month=` | Full budget summary for a period | `month` (YYYY-MM-DD) |
| GET | `/budgets/activity?month=` | Transaction sums per category | `month` |
| GET | `/budgets/periods?year=` | All period boundaries for a year | `year` (int) |
| GET | `/budgets/suggestions?month=&category_id=` | Contextual suggestions | `month`, `category_id` |

### Write Operations

| Method | Route | Description | Body |
|--------|-------|-------------|------|
| POST | `/budgets` | Create/upsert budget | `{ month, budgeted, category_id }` |
| PUT | `/budgets/{id}` | Update budgeted amount | `{ budgeted }` |
| POST | `/budgets/move` | Move budget between categories | `{ month, from_category_id, to_category_id, amount }` |
| POST | `/budgets/copy` | Copy budgets between periods | `{ source_month, target_month, overwrite }` |
| DELETE | `/budgets/{id}` | Soft-delete a budget | |
| DELETE | `/budgets/clear?month=` | Hard-delete all budgets for a period | `month` |

### Endpoint Behavior Notes

- **POST /budgets** is idempotent: if a budget exists for the month+category, it updates instead of creating a duplicate.
- **GET /budgets/summary** is the primary endpoint for the budget page. It returns everything in one call: per-category breakdowns, inflow/outflow totals, activity splits, carryover, and general pool carryover.
- All endpoints resolve the user's period configuration (type, anchor, interval) and pass period boundaries to service functions.

---

## Request Flows

Sequence diagrams for the three endpoints that exercise the business logic. The remaining endpoints are thin CRUD wrappers; read the router to see them (`backend/src/budget_allocation/router.py`).

### A. GET /budgets/summary — the orchestrator

This is the primary endpoint that feeds the budget page. It assembles categories, budgets, activity (split recurring vs other), and carryover into a single response.

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant R as Router<br/>budget_summary
    participant S as Service<br/>get_budget_summary
    participant P as periods
    participant U as UoW / repos

    C->>R: GET /budgets/summary?month=YYYY-MM-DD
    R->>U: user_settings.get_or_create_by_user_id(user.id)
    U-->>R: period_type, anchor, interval
    R->>P: get_period_boundaries(month, …)
    P-->>R: (period_start, period_end)
    R->>S: get_budget_summary(month, uow, …, period_start, period_end)

    S->>U: category_groups.find_visible()
    U-->>S: groups (with categories)
    S->>U: categories.find_ungrouped_visible()
    U-->>S: ungrouped categories

    S->>U: budgets.get_budgeted_by_category(p_start)
    U-->>S: {cat_id: budgeted}
    S->>U: budgets.get_budget_ids_by_category(p_start)
    U-->>S: {cat_id: budget_id}

    S->>U: transactions.sum_by_categories_in_month_split(…)
    U-->>S: (recurring_map, other_map)

    S->>S: _compute_carryover_for_categories(…)
    Note over S: cache-first: latest snapshot →<br/>reuse or walk missing gap →<br/>upsert snapshots

    S->>S: assemble per-category totals<br/>and inflow/outflow aggregates
    S-->>R: BudgetSummaryOut
    R-->>C: 200 OK
```

Source: `backend/src/budget_allocation/router.py:105` (`budget_summary`), `backend/src/budget_allocation/service.py:147` (`get_budget_summary`).

### B. POST /budgets/move — the concurrency-critical write

Advisory lock is acquired **before** any availability read. This is the fix for the TOCTOU race where two concurrent moves could both pass the availability check on a category that had no budget row yet.

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant R as Router<br/>move_budget_endpoint
    participant S as Service<br/>move_budget
    participant U as UoW / repos
    participant PG as Postgres

    C->>R: POST /budgets/move<br/>{month, from, to, amount}
    R->>S: move_budget(month, from, to, amount, …)

    S->>U: categories.get_by_id(from)
    U-->>S: from_category
    S->>U: categories.get_by_id(to)
    U-->>S: to_category

    alt either is income
        S-->>R: HTTPException 400
        R-->>C: 400 "Move is only supported between outflow categories"
    end

    S->>U: toctou_lock("move_budget:{from}:{p_start}")
    U->>PG: SELECT pg_advisory_xact_lock(hashtextextended(key, 0))
    PG-->>U: granted (may have waited)
    U-->>S: ok

    S->>U: budgets.find_by_month_and_category(p_start, from, for_update=true)
    U-->>S: from_budget (or None)
    S->>S: _compute_category_available(from, …)

    alt amount > from_available
        S-->>R: HTTPException 400
        R-->>C: 400 "Source has X available, cannot move Y"
    end

    S->>U: budgets.update_by_id OR create (source, budgeted -= amount)
    U-->>S: ok
    S->>U: budgets.find_by_month_and_category(p_start, to, for_update=true)
    U-->>S: to_budget (or None)
    S->>U: budgets.update_by_id OR create (target, budgeted += amount)
    U-->>S: ok

    S-->>R: (from_new, to_new)
    Note over PG: advisory lock released<br/>on transaction commit
    R-->>C: 200 OK BudgetMoveOut
```

Source: `backend/src/budget_allocation/router.py:337` (`move_budget_endpoint`), `backend/src/budget_allocation/service.py:364` (`move_budget`), `backend/src/unit_of_work.py:125` (`toctou_lock`).

### C. GET /budgets/suggestions — the chip calculator

Five optional chips that appear when the user focuses a budget input. Four are historical queries on the target category; the fifth (`left_to_budget`) reuses the full summary and applies the `base_income` mode.

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant R as Router<br/>budget_suggestions
    participant S as Service<br/>get_budget_suggestions
    participant P as periods
    participant U as UoW / repos

    C->>R: GET /budgets/suggestions?month=&category_id=
    R->>U: user_settings.get_or_create_by_user_id(user.id)
    U-->>R: period_type, anchor, interval, base_income, primary_currency
    R->>P: get_period_boundaries(month, …)
    P-->>R: (period_start, period_end)
    R->>S: get_budget_suggestions(month, category_id, …, base_income)

    S->>P: get_adjacent_period(p_start, -1)
    P-->>S: (prev_start, prev_end)
    S->>U: budgets.find_by_month_and_category(prev_start, category_id)
    U-->>S: previous_budgeted
    S->>U: transactions.sum_by_categories_in_range(prev_start, prev_end, …)
    U-->>S: previous_activity

    loop 3 times (walk back 3 periods)
        S->>P: get_period_boundaries(cursor)
        P-->>S: (p_start_b, p_end_b)
        S->>U: transactions.sum_by_categories_in_range(…)
        U-->>S: activity_i
        S->>P: get_adjacent_period(p_start_b, -1)
    end
    S->>S: average_activity_3m = mean(activity_i)

    S->>U: transactions.sum_by_categories_in_range_split(p_start, p_end, …)
    U-->>S: (recurring_map, other_map)
    S->>S: recurring_total = abs(recurring_map[cat])

    S->>S: summary = await get_budget_summary(month, …)
    Note over S: Full summary reused<br/>to get inflow totals +<br/>general_pool_carryover

    S->>S: apply base_income mode:<br/>expected → inflow.budgeted<br/>current  → inflow.activity<br/>larger   → max(budgeted, activity)
    S->>S: left_to_budget = inflow_available +<br/>general_pool_carryover -<br/>outflow.budgeted

    S-->>R: BudgetSuggestionsOut
    R-->>C: 200 OK
```

Source: `backend/src/budget_allocation/router.py:200` (`budget_suggestions`), `backend/src/budget_allocation/service.py:488` (`get_budget_suggestions`). The three `base_income` branches live at `service.py:574-579`.

---

## Frontend Architecture

### Data Flow

```
User navigates to period
  → useBudgetPeriodsWindow(year) fetches 3 years of period boundaries
  → useBudgetsForDisplay(monthStr, baseIncome) fetches GET /budgets/summary
  → Response split into budgetInflow / budgetOutflow groups
  → Rendered as collapsible tables with inline editing
  → On blur: POST (new) or PUT (existing) → invalidates query → refetch
```

### Key Hooks

| Hook | Purpose |
|------|---------|
| `useBudgetSummary(month)` | Raw API call to GET /budgets/summary |
| `useBudgetsForDisplay(month, baseIncome)` | Processes summary into inflow/outflow groups with computed available |
| `useBudgetSuggestions(month, categoryId)` | Lazy-loaded suggestions (60s stale time) |
| `useBudgetPeriods(year)` | Period boundaries for a single year |
| `useBudgetPeriodsWindow(centerYear)` | 3-year window with deduplication for smooth navigation |
| `useCreateBudget()` | POST /budgets |
| `useUpdateBudget()` | PUT /budgets/{id} |
| `useMoveBudget()` | POST /budgets/move |
| `useCopyBudget()` | POST /budgets/copy |
| `useClearBudgets()` | DELETE /budgets/clear |

### Page Components

| Component | Purpose |
|-----------|---------|
| `BudgetGroupRow` | Collapsible category group with inline editing |
| `SuggestionChips` | 5 contextual chips shown on input focus |
| `MoveMoneyDialog` | Transfer budget between outflow categories with preview |
| `CopyBudgetDialog` | Copy allocations from another period (MonthPicker or PeriodPicker) |
| `ClearPeriodDialog` | Confirmation to delete all budgets in a period |
| `PeriodPicker` | Scrollable period list for non-monthly users |
| `MonthNavigator` | Shared component: chevrons + month grid or period list dropdown |

### Period Navigation

- **Monthly (interval=1)**: Month grid picker (3x4 grid with year selector)
- **All other types**: Scrollable period list in dropdown, with current period highlighted
- **3-year window**: `useBudgetPeriodsWindow` fetches centerYear-1, centerYear, centerYear+1 and deduplicates, enabling seamless year-boundary navigation (e.g., Q4 2025 to Q1 2026)

### Inline Budget Editing

- Categories without a budget record render with `id: null` and `$0.00`
- On focus: suggestion chips appear (lazy-loaded from GET /budgets/suggestions)
- On blur: if `id` exists → PUT update; if `id` is null → POST create (upsert)
- A `pendingCreates` ref (Set) prevents duplicate POST calls for the same category during rapid editing
- State is derived from props on each render (no stale useState)

---

## Sidebar: Budget Overview

The right sidebar on the budget page shows:

| Section | Content |
|---------|---------|
| **Remaining to Assign** | `inflow_available + general_pool_carryover - outflow_budgeted` |
| **Total Inflow** | Activity and budgeted totals |
| **Total Outflow** | Activity and budgeted totals |
| **Budget Utilization** | `outflow_budgeted / inflow_budgeted * 100%` |
| **Actions** | Move Money, Copy Budget, Clear Period buttons (permission-gated) |

---

## Call Graph & File Map

Jump table for engineers touching the service layer. Line numbers refer to `backend/src/budget_allocation/service.py` unless otherwise noted.

| Function | File:line | Calls (`uow.*` and helpers) | Called by |
|---|---|---|---|
| `get_user_period_config` | service.py:21 | `uow.user_settings.get_or_create_by_user_id` | Every router endpoint that needs period config |
| `compute_activity` | service.py:35 | `uow.transactions.sum_by_categories_in_range` / `_in_month` | `list_budgets` (router.py:80), `get_month_activity` (router.py:150), `create_budget` / `update_budget` post-save (router.py:273, 319), `_compute_category_available` (service.py:331) |
| `_compute_carryover_for_categories` | service.py:58 | `get_period_boundaries`, `get_adjacent_period`, `uow.budgets.get_budgeted_by_category`, `uow.transactions.sum_by_categories_in_range` | `get_budget_summary`, `_compute_category_available` |
| `get_budget_summary` | service.py:147 | `uow.category_groups.find_visible`, `uow.categories.find_ungrouped_visible`, `uow.budgets.get_budgeted_by_category`, `uow.budgets.get_budget_ids_by_category`, `uow.transactions.sum_by_categories_in_month_split` / `_in_range_split`, `_compute_carryover_for_categories` | `budget_summary` router (router.py:105), `get_budget_suggestions` |
| `_compute_category_available` | service.py:304 | `uow.budgets.find_by_month_and_category`, `compute_activity`, `_compute_carryover_for_categories` | `move_budget` |
| `move_budget` | service.py:364 | `uow.categories.get_by_id`, `uow.toctou_lock`, `uow.budgets.find_by_month_and_category (for_update)`, `_compute_category_available`, `uow.budgets.update_by_id` / `create` | `move_budget_endpoint` router (router.py:337) |
| `get_budget_suggestions` | service.py:488 | `get_adjacent_period`, `get_period_boundaries`, `uow.budgets.find_by_month_and_category`, `uow.transactions.sum_by_categories_in_range` / `_split`, `get_budget_summary` | `budget_suggestions` router (router.py:200) |
| `copy_budget` | service.py:594 | `uow.budgets.bulk_copy_from_month`, `uow.budgets.find_all` | `copy_budget` router (router.py:403) |
| `uow.toctou_lock` | unit_of_work.py:125 | `session.execute("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))")` | `move_budget` (and future read-modify-write service code) |

### Router entrypoints

| Endpoint | File:line | Primary service call |
|---|---|---|
| `GET /budgets` | router.py:55 | `uow.budgets.find_all` (+ `compute_activity` post-fetch) |
| `GET /budgets/summary` | router.py:105 | `get_budget_summary` |
| `GET /budgets/activity` | router.py:135 | `compute_activity` |
| `GET /budgets/periods` | router.py:164 | `list_periods_for_year` |
| `GET /budgets/suggestions` | router.py:200 | `get_budget_suggestions` |
| `POST /budgets` | router.py:235 | Upsert via `uow.budgets.find_by_month_and_category` + `update_by_id` / `create` |
| `PUT /budgets/{id}` | router.py:291 | `uow.budgets.update_by_id` |
| `POST /budgets/move` | router.py:337 | `move_budget` |
| `POST /budgets/copy` | router.py:403 | `copy_budget` |
| `DELETE /budgets/clear` | router.py:432 | `uow.budgets.bulk_hard_delete(filters)` (filtered by `month`) |
| `DELETE /budgets/{id}` | router.py:466 | `uow.budgets.delete_by_id` (soft) |

---

## File Reference

### Backend

| File | Purpose |
|------|---------|
| `src/budget_allocation/models.py` | Budget ORM model |
| `src/budget_allocation/service.py` | Core business logic (summary, carryover, move, suggestions, copy) |
| `src/budget_allocation/router.py` | 11 API endpoints |
| `src/budget_allocation/schemas.py` | 9 Pydantic schemas |
| `src/budget_allocation/repositories.py` | Data access (tenant-scoped queries, bulk copy) |
| `src/budget_allocation/periods.py` | Period boundary math (monthly + day-based) |
| `src/budget_allocation/dependencies.py` | FastAPI dependency injection |
| `src/category/constants.py` | `RolloverType` enum |
| `src/auth/constants.py` | `BudgetPeriodType`, `BaseIncome` enums |
| `src/auth/schemas.py` | UserSettings with period/budget fields |

### Frontend

| File | Purpose |
|------|---------|
| `src/app/(dashboard)/budgets/page.tsx` | Budget page + 4 dialogs |
| `src/app/(dashboard)/settings/page.tsx` | BudgetSection with preset dropdown + summary |
| `src/hooks/use-budgets.ts` | 9 TanStack Query hooks |
| `src/hooks/use-budget-periods.ts` | Period fetching with 3-year window |
| `src/lib/period-utils.ts` | `formatPeriodLabel`, `findCurrentPeriod`, `getAdjacentPeriod` |
| `src/components/shared/month-navigator.tsx` | Period navigator (month grid + period list modes) |
| `src/types/index.ts` | `BudgetRow`, `BudgetGroup`, `BudgetPeriodType`, `BaseIncome` |
| `src/types/api.ts` | `ApiBudgetSummary`, `ApiBudgetSummaryCategory` |
| `src/i18n/locales/en.json` | English translations (preset labels, summary templates) |
| `src/i18n/locales/es.json` | Spanish translations |
