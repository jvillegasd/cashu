# Budget Rollover — Backend Design

## Overview

Per-category budget rollover enables envelope budgeting and sinking funds. Unspent (or overspent) budget carries forward between months based on each category's rollover setting.

## Rollover Modes

| Mode | Behavior |
|------|----------|
| `none` (default) | Current behavior — no carryover between months |
| `same_category` | Available balance carries forward within the category |
| `general_pool` | Available balance returns to the global "Remaining to Assign" pool |

## Data Model

### Category table — new columns

```
rollover_type         VARCHAR(20)  NOT NULL  DEFAULT 'none'
rollover_start_month  DATE         NULL
```

- `rollover_type`: Enum (`none`, `same_category`, `general_pool`)
- `rollover_start_month`: When rollover tracking begins. Prevents computing back to the beginning of time. NULL = rollover disabled regardless of type.

No new tables required. Carryover is computed dynamically from existing budget + transaction data.

## Carryover Computation

### Algorithm

For each category with rollover enabled:

1. Walk forward from `rollover_start_month` to the month before the requested month
2. For each historical month: `available[m] = budgeted[m] + activity[m] + accumulated`
3. `accumulated` starts at 0 and is set to `available[m]` after each iteration
4. Final `accumulated` = carryover into the requested month

### Same Category vs General Pool

- **Same category**: Carryover is added to the individual category's `available`
  - `available = budgeted + activity + carryover`
- **General pool**: Carryover is summed across all general-pool categories and added to the summary's `general_pool_carryover` field (increases "Remaining to Assign")

### Performance

Carryover computation iterates from `rollover_start_month` forward. For most users this is 1-12 months. Each month requires two queries (budgeted map + activity map). These are lightweight indexed lookups.

## API Changes

### Budget Summary Response

New fields in `BudgetSummaryCategoryTotals`:
- `carryover: float` — rollover amount from previous periods

New fields in `BudgetSummaryTotals`:
- `carryover: float` — aggregated carryover across categories

New fields in `BudgetSummaryOut`:
- `general_pool_carryover: float` — sum of general-pool rollovers

### Category Schemas

`CategoryCreateIn` / `CategoryUpdateIn` accept:
- `rollover_type: RolloverType` (default: `none`)
- `rollover_start_month: date | None`

`CategoryOut` returns both new fields.

## Files Modified

| File | Change |
|------|--------|
| `src/category/constants.py` | Added `RolloverType` enum |
| `src/category/models.py` | Added `rollover_type`, `rollover_start_month` columns |
| `src/category/schemas.py` | Added rollover fields to all schemas |
| `src/budget_allocation/schemas.py` | Added `carryover` to totals, `general_pool_carryover` to summary |
| `src/budget_allocation/service.py` | Added `_compute_carryover_for_categories()`, updated `get_budget_summary()` |
| `alembic/versions/2026-04-10_add_rollover_fields_to_category.py` | Migration |
