# Multi-Currency Support

## Overview

Cashu supports multi-currency transactions, accounts, and budgets. Exchange rates are fetched daily from the [Frankfurter API](https://api.frankfurter.dev), stored in the `exchange_rate` table, and used to convert all financial summaries to the user's primary currency.

## Provider: Frankfurter v2

The client calls Frankfurter's v2 API (`/v2/rates?base=EUR`), which aggregates **164 live fiat and commodity currencies from 35 central banks** — including Banco de la República for COP, Banco Central de Chile for CLP, Banco Central de la República Argentina for ARS, Banco Central de Reserva del Perú for PEN, and every other Latin American / Asian / African currency the app might need.

No API key, no quota, commercial use allowed, MIT-licensed service.

### Version Fallback

The version is pinned via `settings.FRANKFURTER_API_VERSION` (default `"v2"`, override via the env var of the same name). If the v2 beta ever regresses, flip the env var to `"v1"` and restart the backend — the client falls back to the ECB-only 30-currency feed with no code change.

v1 and v2 return different JSON shapes:

| Version | Shape | Notes |
|---|---|---|
| v1 | `{amount, base, date, rates: {USD: 1.17, ...}}` | One date for all currencies |
| v2 | `[{date, base, quote, rate}, ...]` | Each central bank publishes independently; currencies can carry different dates in one response |

The client's `_parse_v2_rates_response` helper normalizes v2 into the same `(date, {currency: rate})` tuple the scheduler already expects, using the most recent date in the response as the effective date for all rates.

## Architecture

### EUR-Based Rate Storage

All rates are stored relative to EUR (Frankfurter's base currency). EUR always has `rate = 1.0`.

To convert amount from currency A to currency B:
```
converted = amount * (rate_B / rate_A)
```

This keeps storage at ~164 rows per day (one per supported currency) instead of N-squared pairs.

### No Date Gaps

The daily scheduler fills weekends and holidays with the previous business day's rate. This ensures every calendar date has rates, allowing queries to use simple equi-joins without fallback logic.

### Rate-on-Transaction Pattern

When a transaction is created, the EUR-based rate for that currency on that date is stored directly on the transaction:

- `exchange_rate_id` — FK to the `exchange_rate` row
- `exchange_rate_value` — denormalized copy of the EUR-based rate

This eliminates per-row lookups in aggregation queries. Summaries only need one JOIN (for the primary currency's rate per date).

### Defense in Depth: Null-Safe Conversion

`_converted_amount_expr` in `src/transaction/repositories.py` only contains **two** CASE branches:

1. Same-currency (`Transaction.currency == primary_currency`) → raw amount
2. Otherwise → `amount * (er.rate / transaction.exchange_rate_value)`

If `exchange_rate_value` or `ExchangeRate.rate` is NULL (provider outage, half-upserted day, new currency not yet in the feed), the division short-circuits to NULL and `SUM()` silently skips the row. This mirrors `accounts-overview.tsx` skipping unconvertible accounts from net worth, and guarantees that totals are **never wrong in a different currency** — at worst they are slightly incomplete, which is recoverable.

## Domain Module: `src/exchange_rate/`

| File | Purpose |
|------|---------|
| `models.py` | `ExchangeRate` model — `(currency, rate, date)` with unique constraint |
| `constants.py` | `SUPPORTED_CURRENCIES` list (164 entries), Frankfurter base URL |
| `repositories.py` | `ExchangeRateRepository` — upsert, date lookup, latest date |
| `client.py` | Async Frankfurter API client — `fetch_latest()`, `fetch_for_date()`, version-aware routing |
| `scheduler.py` | Daily rate fetch job (`run_daily_rate_fetch`) with gap-fill helper |
| `service.py` | Conversion functions — `get_conversion_rate()`, `convert_amount()`, `get_source_rate_info()` |
| `router.py` | `GET /currencies`, `GET /exchange-rates/latest` |
| `schemas.py` | Pydantic schemas for API responses |

## ExchangeRate Model

```python
class ExchangeRate(Base):
    __tablename__ = "exchange_rate"
    currency: Mapped[str]       # String(3), e.g. "USD"
    rate: Mapped[float]         # Numeric(19,10), relative to EUR
    date: Mapped[date]          # Date
    # Unique constraint: (currency, date)
    # Index: (date, currency)
```

Not tenantable — rates are global across all tenants.

## Transaction Rate Fields

```python
class Transaction(TenantableBase):
    # ... existing fields ...
    exchange_rate_id: Mapped[Optional[int]]     # FK to exchange_rate.id
    exchange_rate_value: Mapped[Optional[float]] # EUR-based rate (denormalized)
```

Populated at creation time via `attach_exchange_rate()` in `src/transaction/service.py`, and re-applied on update if the currency or date changes. Both fields remain NULL only if no rate row exists for that currency and date (in practice: never, once the scheduler has been running).

## Aggregation Query Pattern

All summary queries (dashboard, budget) accept a `primary_currency` parameter and use `_converted_amount_expr` via a `LEFT JOIN` on the primary currency's rate row per date:

```sql
SELECT SUM(
  CASE
    WHEN t.currency = :primary_currency THEN t.amount
    ELSE t.amount * (er.rate / t.exchange_rate_value)
  END
)
FROM transaction t
LEFT JOIN exchange_rate er
  ON er.currency = :primary_currency
  AND er.date = t.date
```

Methods in `TransactionRepository`:
- `aggregate_period_summary()` — dashboard income/expense/recurring
- `aggregate_spending_breakdown()` — dashboard breakdown by group
- `sum_by_categories_in_month()` — budget activity per category
- `sum_by_categories_in_month_split()` — budget recurring vs other split

## Scheduler

Registered in `main.py` lifespan as an APScheduler CronTrigger job:

- **Schedule**: Daily at 14:30 UTC (most central banks publish earlier)
- **Job**: `run_daily_rate_fetch()` — fetches latest rates, fills weekend/holiday gaps with the prior business day's stored rates, forward-fills today's row if the latest publication date lags behind
- **Manual re-seed**: `python -c "import asyncio; from src.exchange_rate.scheduler import run_daily_rate_fetch; asyncio.run(run_daily_rate_fetch())"` — useful during development

There is no backfill mechanism because Cashu never has historical transactions predating the rate table.

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /currencies` | Full 164-entry supported currency list with codes and names |
| `GET /exchange-rates/latest` | Most recent rates and date |

## Adding or Removing a Currency

Frankfurter v2 already covers the 35 central banks' published currencies. To add or remove an entry from the picker:

1. Edit `SUPPORTED_CURRENCIES` in `exchange_rate/constants.py`
2. If the code is in Frankfurter's `/v2/currencies` response, the daily scheduler will fetch it on the next run
3. No migration needed

If a currency is genuinely missing from Frankfurter (the project has not observed this for any realistic fiat currency since the v2 upgrade), a second provider can be integrated later by writing another client and merging its output into the same `exchange_rate` table.

## Conversion Math Examples

User's primary currency: COP. Transaction in USD on 2026-04-11.

```
USD rate on 2026-04-11: 1.1693 (per EUR)
COP rate on 2026-04-11: 4272.14 (per EUR)

Transaction: -100 USD
Stored: exchange_rate_value = 1.1693

Conversion to COP: -100 * (4272.14 / 1.1693) = -365,358.76 COP
```

Transaction in ARS on 2026-04-11:
```
ARS rate on 2026-04-11: 1617.42
COP rate on 2026-04-11: 4272.14

Transaction: -50,000 ARS
Stored: exchange_rate_value = 1617.42

Conversion to COP: -50,000 * (4272.14 / 1617.42) = -132,066.50 COP
```

## Rollback Drill

To confirm the v1 fallback path works before trusting it in production:

```bash
FRANKFURTER_API_VERSION=v1 docker compose restart backend
docker compose exec db psql -U username -d cashu_db -c "UPDATE transaction SET exchange_rate_id = NULL; DELETE FROM exchange_rate;"
docker compose exec backend python -c "import asyncio; from src.exchange_rate.scheduler import run_daily_rate_fetch; asyncio.run(run_daily_rate_fetch())"
docker compose exec db psql -U username -d cashu_db -c "SELECT count(*) FROM exchange_rate WHERE date = CURRENT_DATE;"
# Expect: 30 (v1) instead of 164 (v2)
```
