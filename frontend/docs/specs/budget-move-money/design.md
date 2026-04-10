# Move Money Between Categories — Frontend Design

## Overview

Dialog to redistribute available funds between outflow categories. Shows a live preview of the impact before confirming.

## UX

### Trigger
"Move money" button in the budget page sidebar (requires `update_budget` permission).

### Dialog
1. **From Category** dropdown — filtered to outflow categories with `available > 0`
2. **To Category** dropdown — filtered to outflow categories, excludes selected source
3. **Amount** input — numeric only
4. **Preview panel** — shows before/after available for both categories
5. **Move Money** button — disabled until all fields valid

### After success
- Toast: "Money Moved — $20.00 redistributed successfully"
- Budget queries invalidated → table refreshes

## Files Modified

| File | Change |
|------|--------|
| `src/hooks/use-budgets.ts` | Added `useMoveBudget()` mutation |
| `src/app/(dashboard)/budgets/page.tsx` | Added `MoveMoneyDialog`, move button in sidebar |
| `src/i18n/locales/en.json` | Move money i18n keys |
| `src/i18n/locales/es.json` | Move money i18n keys (Spanish) |
