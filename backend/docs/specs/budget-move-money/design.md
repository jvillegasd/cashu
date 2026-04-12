# Move Money Between Categories — Backend Design

## Overview

Allows users to redistribute available budget between outflow categories. Mechanically adjusts `budgeted` on both the source and target categories so the net budget total stays unchanged.

## API

### `POST /budgets/move`

**Request:**
```json
{
  "month": "2026-04-01",
  "from_category_id": 5,
  "to_category_id": 8,
  "amount": 20.00
}
```

**Validation:**
- `amount > 0` (enforced by Pydantic `Field(gt=0)`)
- `from_category_id != to_category_id` (400 Bad Request)
- Both categories must belong to the tenant (enforced by repository)

**Response:**
```json
{
  "from_category_id": 5,
  "from_new_budgeted": 180.00,
  "to_category_id": 8,
  "to_new_budgeted": 120.00,
  "amount_moved": 20.00
}
```

**Permission:** `update_budget`

## Service Logic

1. Find or create budget record for source category in the given month
2. Decrease source's `budgeted` by `amount`
3. Find or create budget record for target category in the given month
4. Increase target's `budgeted` by `amount`
5. Net total budget unchanged

## Files Modified

| File | Change |
|------|--------|
| `src/budget_allocation/schemas.py` | Added `BudgetMoveIn`, `BudgetMoveOut` |
| `src/budget_allocation/service.py` | Added `move_budget()` |
| `src/budget_allocation/router.py` | Added `POST /budgets/move` endpoint |
