# Custom Budget Periods — Frontend Design

## Overview

Settings UI for configuring budget period type and anchor date. MonthNavigator supports custom period labels.

## Settings Page

New fields in the Budget section:

1. **Budget Period** dropdown: Monthly / Weekly / Bi-weekly / Custom (days)
2. **Start Date** date picker (shown for non-monthly types) — anchor date for period counting
3. **Interval (days)** number input (shown only for custom_days) — cycle length

## MonthNavigator Enhancement

Added optional `label` prop to `MonthNavigator`:
- If provided, overrides the default "MMMM yyyy" display
- Budget page can pass period range labels like "Apr 1 – Apr 14, 2026" for non-monthly periods

## Type Changes

### `ApiUserSettings`
Added `budget_period_type`, `budget_period_anchor`, `budget_period_interval`.

### `UserSettings`
Added `budgetPeriodType`, `budgetPeriodAnchor`, `budgetPeriodInterval`.

### `BudgetPeriodType`
New type: `"monthly" | "weekly" | "biweekly" | "custom_days"`.

## Files Modified

| File | Change |
|------|--------|
| `src/types/api.ts` | Added period fields to `ApiUserSettings` |
| `src/types/index.ts` | Added `BudgetPeriodType`, period fields to `UserSettings` |
| `src/hooks/use-user-settings.ts` | Map period fields in both directions |
| `src/components/shared/month-navigator.tsx` | Added optional `label` prop |
| `src/app/(dashboard)/settings/page.tsx` | Period settings UI |
| `src/i18n/locales/en.json` | Period settings i18n keys |
| `src/i18n/locales/es.json` | Period settings i18n keys (Spanish) |
