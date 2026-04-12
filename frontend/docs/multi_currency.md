# Multi-Currency Support

## Overview

The frontend displays financial data in the user's primary currency. All currency conversion is performed by the backend — the frontend simply displays pre-converted values for summaries and native values for individual transactions.

## Currency Settings

Managed via the Settings page (Budget tab):

- **Primary Currency**: The currency used for all totals, summaries, and dashboard figures
- **Supported Currencies**: Currencies available for use in accounts and transactions
- **Currency Locale**: Controls number formatting (e.g., `en-US` → `$1,234.56`, `es-CO` → `$1.234,56`)

Settings are stored via `PATCH /auth/settings` and available globally through `useSettings()`.

## Currency List from API

The frontend fetches the curated list of supported currencies from `GET /currencies` instead of using a hardcoded array.

### Hook: `use-currencies.ts`

```typescript
import { useCurrencies } from "@/hooks/use-currencies";

const { data: currencies } = useCurrencies();
// currencies: Array<{ code: string; name: string }>
```

- Uses `staleTime: Infinity` since the currency list doesn't change during a session
- Falls back to a hardcoded list if the API is unavailable

### Usage

- **Settings page**: Primary currency dropdown, supported currencies picker
- **Account sheet**: Currency selection when creating/editing accounts

## Transaction Display

### Native Amount

Each transaction displays its amount in its native currency:
```typescript
formatCurrency(tx.amount, tx.currency, settings.currencyLocale)
```

### Foreign Currency Indicator

When a transaction has a stored exchange rate (`exchangeRateValue != null`) and its currency differs from the user's primary currency, a small `currency_exchange` icon appears next to the amount. The icon has a `title` attribute showing the conversion direction (e.g., "EUR -> USD").

### Types

```typescript
interface Transaction {
  // ... existing fields ...
  exchangeRateId: number | null;    // FK to exchange_rate table
  exchangeRateValue: number | null; // EUR-based rate (for display)
}
```

## Account Balances

### Converted Balance

The `Account` type includes an optional `convertedBalance` field:

```typescript
interface Account {
  // ... existing fields ...
  convertedBalance: number | null; // Balance in primary currency (null if same currency)
}
```

### Net Worth Calculation

Net worth sums `convertedBalance` (falling back to `balance` when null):
```typescript
const netWorth = accounts.reduce((sum, a) => sum + (a.convertedBalance ?? a.balance), 0);
```

Individual accounts display their native balance; group totals and net worth use converted balances.

## Dashboard & Budget Summaries

All summary endpoints (dashboard period summary, budget summary, spending breakdown) return amounts already converted to the user's primary currency by the backend. The frontend simply formats them:

```typescript
formatCurrency(summary.incomeEarned, settings.primaryCurrency, settings.currencyLocale)
```

No client-side conversion logic is needed.

## Key Files

| File | Purpose |
|------|---------|
| `hooks/use-currencies.ts` | Fetches currency list from API |
| `types/index.ts` | `Transaction.exchangeRateValue`, `Account.convertedBalance`, `Currency` type |
| `types/api.ts` | `ApiTransaction.exchange_rate_value`, `ApiAccount.converted_balance` |
| `hooks/use-accounts.ts` | Maps `converted_balance` to `convertedBalance` |
| `hooks/use-transactions.ts` | Maps `exchange_rate_value` to `exchangeRateValue` |
| `app/(dashboard)/settings/page.tsx` | Currency settings UI with API-sourced list |
| `components/accounts/account-sheet.tsx` | Account currency dropdown from API |
| `components/dashboard/accounts-overview.tsx` | Net worth with converted balances |
| `app/(dashboard)/transactions/page.tsx` | Exchange rate indicator on foreign transactions |
| `lib/currency.ts` | `formatCurrency(amount, currency, locale)` |
