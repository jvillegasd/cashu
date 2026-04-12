# Budget Rollover — Frontend Design

## Overview

Displays carryover amounts in the budget table and provides UI for configuring rollover settings per category.

## Budget Table Changes

### Carryover indicator

When a category has non-zero carryover, a small chip appears next to the available amount:

- Positive carryover: green chip `+$50.00` (uses `bg-tertiary-fixed/10 text-on-tertiary-fixed-variant`)
- Negative carryover: red chip `-$20.00` (uses `bg-error-container text-on-error-container`)

### Remaining to Assign

The sidebar's "Remaining to Assign" now includes `generalPoolCarryover`:
```
remaining = totalInflowAvailable + totalOutflow + generalPoolCarryover
```

## Category Sheet Changes

### Rollover settings section

Added below the "Hide from Tracking" toggle, only shown for non-income categories (ungrouped mode):

1. **Rollover Type** dropdown: None / Same Category / General Pool
2. **Track rollover from** month picker (shown when rollover != none)
3. Helper text explaining each mode

## Type Changes

### `BudgetRow`
Added `carryover: number` field.

### `Category`
Added `rolloverType: RolloverType` and `rolloverStartMonth: string | null`.

### API types
Added `carryover` to `ApiBudgetSummaryTotals` and `ApiBudgetSummaryCategoryTotals`.
Added `general_pool_carryover` to `ApiBudgetSummary`.
Added `rollover_type` and `rollover_start_month` to `ApiCategory`.

## Files Modified

| File | Change |
|------|--------|
| `src/types/api.ts` | Added carryover and rollover fields to API types |
| `src/types/index.ts` | Added `RolloverType`, carryover to `BudgetRow`, rollover to `Category` |
| `src/hooks/use-budgets.ts` | Pass through carryover, expose `generalPoolCarryover` |
| `src/hooks/use-categories.ts` | Map rollover fields in `toCategory()` |
| `src/app/(dashboard)/budgets/page.tsx` | Carryover chip, updated remaining calculation |
| `src/components/categories/category-sheet.tsx` | Rollover settings UI |
| `src/i18n/locales/en.json` | Rollover i18n keys |
| `src/i18n/locales/es.json` | Rollover i18n keys (Spanish) |
