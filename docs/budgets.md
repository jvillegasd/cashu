# Budget System

Complete reference for the Cashu budget allocation, tracking, and period management system.

## Overview

The budget system lets users allocate funds across expense categories per period, track spending against allocations, and manage unused balances via rollover. It supports flexible period types (monthly, quarterly, weekly, biweekly, or custom day intervals) and adapts all calculations to the user's configured cycle.

**Core principle**: Only `budgeted` amounts are stored. `activity` (transaction sums), `available` (budgeted + activity + carryover), and `carryover` (accumulated balance from prior periods) are always computed on-the-fly.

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

### Computed Fields (Never Stored)

| Field | Formula | Source |
|-------|---------|--------|
| `activity` | Sum of transactions in the period for the category | `TransactionRepository` |
| `recurring_activity` | Transactions where `recurrent_id IS NOT NULL` | Transaction split query |
| `other_activity` | Transactions where `recurrent_id IS NULL` | Transaction split query |
| `available` | `budgeted + activity + carryover` | Computed in service/frontend |
| `carryover` | Accumulated available from prior periods | `_compute_carryover_for_categories` |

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

**Monthly** (interval = 1): Standard calendar months. Jan 1-31, Feb 1-28/29, etc.

**Monthly** (interval > 1): Multi-month blocks aligned to an anchor month. With anchor=January and interval=3: Q1 = Jan 1 - Mar 31, Q2 = Apr 1 - Jun 30, etc.

**Days**: Fixed-length cycles from anchor. Given `anchor = Apr 14` and `interval = 7`: periods are Apr 14-20, Apr 21-27, Apr 28 - May 4, etc. Periods before the anchor are computed using floor division: `period_num = days_since_anchor // interval`.

### Key Functions

```
get_period_boundaries(reference_date, period_type, anchor, interval) → (start, end)
get_adjacent_period(current_start, direction, period_type, anchor, interval) → (start, end)
list_periods_for_year(year, period_type, anchor, interval) → [(start, end), ...]
```

**Location**: `backend/src/budget_allocation/periods.py`

---

## Rollover System

### How It Works

Categories can carry unused budget forward to the next period. Rollover is configured per category with two settings:

1. **Rollover Type**: Controls where unused funds go
   - `none` — Budget resets each period (default)
   - `same_category` — Surplus/deficit stays on the category (envelope budgeting)
   - `general_pool` — Surplus returns to the shared "Remaining to Assign" pool

2. **Rollover Start Month**: The date from which rollover tracking begins. Carryover is computed by walking forward from this date through each period, accumulating `budgeted + activity + previous_carryover`.

### Carryover Computation

The carryover for a category in period P is the accumulated available balance across all periods from `rollover_start_month` to P-1:

```
For each period from rollover_start to current-1:
    available = budgeted + activity + accumulated
    accumulated = available
carryover = accumulated
```

- Only outflow categories participate (income is excluded)
- `same_category` carryover is added to the category's `available` in the summary
- `general_pool` carryover is aggregated into `general_pool_carryover` on the summary response, which feeds into the sidebar's "Remaining to Assign"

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
- Both must be outflow (income categories rejected)
- Amount must be > 0
- Source must have sufficient available balance (budgeted + activity + same_category_carryover)
- A `FOR UPDATE` row lock is acquired on the source budget before the balance check to prevent concurrent overspend (TOCTOU protection)

### Operation

1. Lock source budget row
2. Compute source available
3. Validate amount <= available
4. Decrease source `budgeted` by amount
5. Increase target `budgeted` by amount
6. Create budget records via upsert if they don't exist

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
