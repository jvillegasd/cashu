# Budget Suggestions — Frontend Design

## Overview

Shows contextual suggestion chips below the budget input when editing, allowing users to quickly fill values based on historical data.

## UX

When a user focuses on a budget input, a small popover appears below with chips like:

```
$200 prev | $185 spent | $192 avg | $150 recur | $450 left
```

- Clicking a chip fills the input with that value
- Chips use `onMouseDown` with `preventDefault` to avoid triggering blur
- Popover dismisses when input loses focus
- Suggestions are fetched lazily (only when editing) with 60s stale time

## Hook

`useBudgetSuggestions(month, categoryId)` — enabled only when `categoryId !== null`.

## Files Modified

| File | Change |
|------|--------|
| `src/hooks/use-budgets.ts` | Added `useBudgetSuggestions()` query |
| `src/app/(dashboard)/budgets/page.tsx` | Added `SuggestionChips` component, wired to budget input |
| `src/i18n/locales/en.json` | Suggestion label keys |
| `src/i18n/locales/es.json` | Suggestion label keys (Spanish) |
