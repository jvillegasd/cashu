# Preserve Sign of `left_to_budget`

## Problem

`get_budget_suggestions` clamps the returned `left_to_budget` to
`max(left_to_budget, 0)` (`backend/src/budget_allocation/service.py`).
The frontend's sidebar computes the same quantity
(`remaining = totalInflowAvailable + generalPoolCarryover −
totalBudgetedOutflow` in `frontend/src/app/(dashboard)/budgets/page.tsx`)
**without** a clamp, so when a tenant is over-assigned the two
surfaces disagree: the sidebar shows a negative `Remaining to
Assign`, while the suggestion chip hides the deficit entirely.

## Decision

Numbers are stored and surfaced with their real sign. The backend
returns the signed value; the frontend already hides the
"left-to-budget" chip when the value is not positive, so no
regression there.

## Change

Single-line change in
`backend/src/budget_allocation/service.py:get_budget_suggestions`:

```python
-    left_to_budget=max(left_to_budget, 0),
+    left_to_budget=left_to_budget,
```

## Why this is safe

- `BudgetSuggestionsOut.left_to_budget` has no validator rejecting
  negative numbers (`schemas.py` declares `left_to_budget: float = 0`,
  plain `float`).
- The existing chip gate
  `if (suggestions.left_to_budget > 0) chips.push(...)` continues to
  hide the chip when the value is zero or negative — no frontend
  change required.
- The sidebar already shows negative values unclamped, so both
  surfaces now agree.

## Out of Scope

- Re-theming the sidebar when `Remaining to Assign` goes negative.
- Adding an "over-assigned" suggestion chip.
