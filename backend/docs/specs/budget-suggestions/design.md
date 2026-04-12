# Budget Suggestions — Backend Design

## Overview

Provides contextual suggestions when editing a budget amount, based on historical data and recurring items.

## API

### `GET /budgets/suggestions?month=YYYY-MM-DD&category_id=N`

**Response:**
```json
{
  "previous_budgeted": 200.00,
  "previous_activity": 185.50,
  "average_activity_3m": 192.33,
  "recurring_total": 150.00,
  "left_to_budget": 450.00
}
```

All fields except `left_to_budget` are nullable (null when no historical data exists).

**Permission:** `read_budget`

## Computation

| Field | Source |
|-------|--------|
| `previous_budgeted` | Budget record for previous month |
| `previous_activity` | `abs(sum(transactions))` for previous month |
| `average_activity_3m` | Mean of `abs(activity)` for the 3 months before `month` |
| `recurring_total` | `abs(sum(recurring transactions))` for the requested month |
| `left_to_budget` | `inflow_available + outflow_budgeted` from budget summary (clamped to 0) |

## Files Modified

| File | Change |
|------|--------|
| `src/budget_allocation/schemas.py` | Added `BudgetSuggestionsOut` |
| `src/budget_allocation/service.py` | Added `get_budget_suggestions()` |
| `src/budget_allocation/router.py` | Added `GET /budgets/suggestions` endpoint |
