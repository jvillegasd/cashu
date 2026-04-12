# Custom Budget Periods — Backend Design

## Overview

Support weekly, bi-weekly, and custom-day budget cycles instead of monthly only. Users configure their period type in settings, and the system resolves dates to period boundaries accordingly.

## Period Types

| Type | Behavior |
|------|----------|
| `monthly` (default) | Calendar month — 1st to last day |
| `weekly` | Every N weeks from anchor date |
| `biweekly` | Every 2 weeks from anchor date |
| `custom_days` | Every N days from anchor date |

## Data Model

### `user_setting` — new columns

```
budget_period_type      VARCHAR(20)    NOT NULL  DEFAULT 'monthly'
budget_period_anchor    TIMESTAMPTZ    NULL
budget_period_interval  INTEGER        NOT NULL  DEFAULT 1
```

- `budget_period_type`: One of `BudgetPeriodType` enum values
- `budget_period_anchor`: Reference date for counting periods (payday start)
- `budget_period_interval`: Multiplier (e.g., 2 for "every 2 weeks" with weekly type)

## Period Utility Module

`src/budget_allocation/periods.py` provides:

- `get_period_boundaries(date, type, anchor, interval)` → `(start, end)`
- `get_adjacent_period(start, direction, type, anchor, interval)` → `(start, end)`
- `list_periods_for_year(year, type, anchor, interval)` → `list[(start, end)]`

## API

### `GET /budgets/periods?year=2026`

Returns all period boundaries overlapping with the given year:
```json
[
  {"period_start": "2026-01-01", "period_end": "2026-01-14"},
  {"period_start": "2026-01-15", "period_end": "2026-01-28"},
  ...
]
```

Used by the frontend period navigator.

## Migration Strategy

The `budget.month` column continues to store the period start date. For monthly periods, this is always the 1st of the month (unchanged). For non-monthly periods, it stores the actual period start date. The unique constraint `(month, category_id, tenant_id)` remains valid.

## Files Modified / Created

| File | Change |
|------|--------|
| `src/auth/constants.py` | Added `BudgetPeriodType` enum |
| `src/auth/models.py` | Added 3 period columns to `UserSetting` |
| `src/auth/schemas.py` | Added period fields to `UserSettingOut` and `UserSettingUpdateIn` |
| `src/budget_allocation/periods.py` | **NEW** — Period boundary utilities |
| `src/budget_allocation/router.py` | Added `GET /budgets/periods` endpoint |
| `alembic/versions/2026-04-10_add_budget_period_settings.py` | Migration |
