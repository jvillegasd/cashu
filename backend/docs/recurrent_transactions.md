# Recurrent Transactions

Recurrent transactions model subscriptions, bills, and recurring income. They define **rules** (merchant, cadence, amount) that generate **billing cycles**. When a user pays a bill, they link a `Transaction` to the `RecurrentTransaction` via a `RecurrentPayment` bridge record.

## Data Model

### RecurrentTransaction

The rule definition. Stored in `recurrent_transaction`.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `merchant` | String(255) | NOT NULL | Provider name (e.g., "Netflix") |
| `cadence` | String(20) | NOT NULL | `weekly`, `monthly`, `quarterly`, `yearly` |
| `anchor_date` | Date | NOT NULL | Reference date that projects billing dates into each cycle |
| `expected_amount` | Numeric(19,4) | NOT NULL | Expected payment per cycle (negative for expenses, positive for income) |
| `currency` | String(3) | NOT NULL, default "USD" | Currency code |
| `status` | String(20) | NOT NULL, default "active" | `active` or `pending` |
| `category_id` | Integer | FK(category.id), nullable | Category classification |
| `account_id` | Integer | FK(account.id), nullable | Associated account |
| `start_date` | Date | NOT NULL | Earliest cycle to generate |
| `end_date` | Date | nullable | Latest cycle to generate; NULL = no end |
| `description` | String(500) | nullable | Human-readable description |
| `notes` | String(1000) | nullable | Additional notes |

Relationships: `category` and `account` are eager-loaded via `selectin`.

### RecurrentPayment

Tracks which transaction paid which billing cycle. Stored in `recurrent_payment`.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `recurrent_id` | Integer | FK, NOT NULL, indexed | Links to RecurrentTransaction |
| `transaction_id` | Integer | FK, NOT NULL | Links to the actual Transaction |
| `cycle_start` | Date | NOT NULL | Start of the billing cycle |
| `cycle_end` | Date | NOT NULL | End of the billing cycle |

**Unique constraint**: `(recurrent_id, cycle_start)` — one payment per cycle per recurrent item.

### Transaction (recurrent fields)

Transactions optionally reference a recurrent item:

- `recurrent_id`: nullable FK to `recurrent_transaction.id`
- `recurrent`: eager-loaded relationship (returns id, merchant, cadence, expected_amount)

## Relationships

```
RecurrentTransaction (1) ──< (N) Transaction
         │                         │
         │                         │
         └──< RecurrentPayment >───┘
              (recurrent_id + transaction_id + cycle dates)
```

- One RecurrentTransaction can have many Transactions (one per cycle)
- One Transaction belongs to at most one RecurrentTransaction
- RecurrentPayment is the bridge: links a specific Transaction to a specific cycle of a RecurrentTransaction
- Deleting a RecurrentTransaction does NOT cascade-delete Transactions

## Billing Cycle Logic

All cycle logic lives in `src/recurrent/service.py`.

### Anchor Date

The `anchor_date` is a reference point that determines when billing occurs within each cycle period. It is **not** the next billing date — it is projected into each cycle:

| Cadence | What anchor controls | Example |
|---------|---------------------|---------|
| Weekly | Day of week | Anchor = Thursday → bills every Thursday |
| Monthly | Day of month | Anchor = 31st → bills on 31st (or last day if month is shorter) |
| Quarterly | Month offset + day within quarter | Anchor = Feb 15 → bills on 2nd month, 15th day of each quarter |
| Yearly | Month + day | Anchor = Jun 15 → bills Jun 15 every year |

### Cycle Range

`get_cycle_range(cadence, ref_date)` returns `(start, end)` for the cycle containing `ref_date`:

| Cadence | Start | End |
|---------|-------|-----|
| Weekly | Monday of ref_date's week | Sunday of that week |
| Monthly | 1st of ref_date's month | Last day of that month |
| Quarterly | 1st of quarter start month | Last day of quarter end month |
| Yearly | Jan 1 | Dec 31 |

### Billing Date Computation

`compute_billing_date(anchor_date, cadence, ref_date)` projects the anchor into the current cycle:

**Weekly**: Same weekday as anchor within the week containing `ref_date`.

**Monthly**: Anchor's day-of-month, capped to the current month's length.
- Anchor = Jan 31, viewing Feb → billing = Feb 28 (or 29 in leap year)

**Quarterly**: Anchor's month offset within its quarter, applied to the current quarter.
- Anchor = Feb 15 (offset 1 in Q1) → Q3 billing = Aug 15

**Yearly**: Anchor's month and day in the current year, day capped to month length.
- Anchor = Feb 29, non-leap year → billing = Feb 28

### Cycle Generation

`generate_cycles_for_month(anchor_date, cadence, viewing_month)` returns all cycles visible in a given month:

| Cadence | Cycles per month | Logic |
|---------|-----------------|-------|
| Weekly | 4-5 | One CycleOut for each occurrence of anchor's weekday in the month |
| Monthly | 1 | Single cycle covering the month |
| Quarterly | 1 | Single cycle covering the quarter (even if billing date is in a different month) |
| Yearly | 1 | Single cycle covering the year |

**Expired items**: If `end_date < first day of viewing month`, the router returns empty cycles.

### Payment Enrichment

`enrich_cycles_with_payments(items, cycles_map, uow)` marks cycles as paid:

1. Collect all recurrent IDs and cycle date ranges
2. Single batch query: `RecurrentPaymentRepository.find_by_recurrent_ids_and_cycle()`
3. Index results by `(recurrent_id, cycle_start)` for O(1) lookup
4. Update each cycle in-place: set `is_paid=True` and `transaction_id`

## Transaction Lifecycle

### Create with recurrent_id

```
POST /transactions {recurrent_id: 5, date: "2024-05-15", ...}
  → INSERT Transaction
  → Fetch RecurrentTransaction(id=5) to get cadence
  → create_payment(recurrent_id=5, transaction_id=NEW, date=2024-05-15, cadence="monthly")
    → get_cycle_range("monthly", 2024-05-15) → (2024-05-01, 2024-05-31)
    → INSERT RecurrentPayment(recurrent_id=5, transaction_id=NEW, cycle_start=05-01, cycle_end=05-31)
```

### Update recurrent_id (link/unlink/change)

```
PUT /transactions/123 {recurrent_id: 7}
  → Fetch old transaction → old_recurrent_id = 5
  → UPDATE transaction SET recurrent_id = 7
  → old_recurrent_id (5) != new_recurrent_id (7):
    → SOFT DELETE RecurrentPayment WHERE transaction_id = 123
    → Fetch RecurrentTransaction(id=7) to get cadence
    → INSERT new RecurrentPayment for recurrent_id=7
```

Setting `recurrent_id: null` unlinks: deletes the RecurrentPayment, no new one created.

### Delete linked transaction

```
DELETE /transactions/123
  → Fetch transaction → recurrent_id = 5
  → SOFT DELETE RecurrentPayment WHERE transaction_id = 123
  → SOFT DELETE Transaction(id=123)
```

## API Endpoints

### Recurrent CRUD

| Method | Path | Description |
|--------|------|-------------|
| GET | `/recurrent-transactions` | List with pagination, filters, and enriched cycles |
| GET | `/recurrent-transactions/burn` | Monthly burn: expected totals + actual paid trend |
| POST | `/recurrent-transactions` | Create |
| GET | `/recurrent-transactions/{id}` | Get one |
| PUT | `/recurrent-transactions/{id}` | Update (partial) |
| DELETE | `/recurrent-transactions/{id}` | Soft delete |

### List endpoint details

Query params:
- `?page=N&page_size=M` — Pagination (1-indexed, max 100, default 20)
- `?sort_by=field&sort_order=asc|desc` — Sorting (default: `anchor_date` asc)
- `?cycle_date=YYYY-MM-DD` — Reference date for cycle generation (default: today)
- Filters: `?merchant[ilike]=net&cadence[eq]=monthly&status[eq]=active`

Available filter operators:

| Field | Operators |
|-------|-----------|
| `merchant` | `[eq]`, `[ilike]` |
| `cadence` | `[eq]`, `[in]` |
| `status` | `[eq]` |
| `category_id` | `[eq]` |
| `account_id` | `[eq]` |
| `anchor_date` | `[eq]`, `[gt]`, `[lt]`, `[ge]`, `[le]` |

### Burn endpoint details

Returns aggregated financial data for the burn indicator:

```json
{
  "total_income": 5000.00,
  "total_expenses": -1805.97,
  "current_month_paid": 1500.00,
  "previous_month_paid": 1650.00
}
```

- `total_income/total_expenses`: expected amounts from all **active, visible, non-expired** recurrent items
- `current_month_paid/previous_month_paid`: actual transaction amounts paid this/last month where `recurrent_id IS NOT NULL`

Exclusions: hidden categories, hidden category groups, items past `end_date`.

## Dashboard Integration

### Period Summary (`GET /dashboard/summary?month=YYYY-MM`)

Uses recurrent data in two ways:

1. **Expense classification**: Transactions with `recurrent_id IS NOT NULL` go into `expenses_recurring`; without go into `expenses_other`
2. **Income projection**: Sums `expected_amount` from active RecurrentTransactions where category is marked as income (excluding hidden)

### Upcoming Payments (`GET /dashboard/upcoming`)

Computes next 30 days of billing dates from active RecurrentTransactions:

1. Fetch all active recurrent items
2. Skip expired (`end_date < today`) and hidden categories
3. For each: compute billing date using `compute_billing_date(anchor_date, cadence, today)`
4. Keep only those where `today <= billing <= today + 30 days`
5. Return top 10 sorted by date

### Spending Breakdown (`GET /dashboard/breakdown?month=YYYY-MM`)

Groups all transactions by category — no special treatment for recurrent vs non-recurrent. Compares actual spending against budget allocations.

## Validation Rules

- `cadence` must be one of: `weekly`, `monthly`, `quarterly`, `yearly`
- `status` must be one of: `active`, `pending`
- `end_date` must be on or after `start_date` (if both provided)
- `merchant` is 1-255 characters
- `expected_amount` allows both positive (income) and negative (expense) values

## Soft Delete & Tenant Isolation

- All models use `deleted_at` for soft delete — queries auto-filter `deleted_at IS NULL`
- All models inherit `tenant_id` from `TenantableBase` — repositories auto-filter by tenant
- Deleting a RecurrentTransaction does not cascade to Transactions or RecurrentPayments
