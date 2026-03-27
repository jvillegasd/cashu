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

### Cycle Generation Flow — Worked Example

**Scenario**: User views March 2026. They have 3 recurrent items:
- Netflix: monthly, anchor = 15th
- Yoga Class: weekly, anchor = Tuesday
- Car Insurance: yearly, anchor = Sep 1

```
GET /recurrent-transactions?cycle_date=2026-03-15
                    │
                    ▼
    ┌───────────────────────────────┐
    │  For each recurrent item:     │
    │  Is end_date < Mar 1, 2026?   │──── Yes ──→ cycles = [] (skip)
    │  (expired check)              │
    └───────────┬───────────────────┘
                │ No
                ▼
    ┌───────────────────────────────┐
    │  generate_cycles_for_month()  │
    │  (anchor_date, cadence, ref)  │
    └───────────┬───────────────────┘
                │
       ┌────────┼────────┐
       ▼        ▼        ▼
   MONTHLY   WEEKLY   YEARLY
```

#### Netflix (monthly, anchor = 15th)

```
compute_billing_date(anchor=Jan 15, cadence="monthly", ref=Mar 2026)
  → day = min(15, 31) = 15
  → billing = 2026-03-15

get_cycle_range("monthly", Mar 2026)
  → start = 2026-03-01
  → end   = 2026-03-31

Result: 1 cycle
  ┌─────────────────────────────────────────┐
  │  billing: Mar 15  │  cycle: Mar 1 - 31  │
  └─────────────────────────────────────────┘
```

#### Yoga Class (weekly, anchor = Tuesday)

```
compute_billing_date(anchor=Tue, cadence="weekly", ref=Mar 1 Sun)
  → diff = 2 (Tue) - 6 (Sun) = -4
  → billing = Feb 25 (before month start!)
  → Adjust: Feb 25 + 7 = Mar 4 (first Tuesday in March)

Then iterate every 7 days until past month end:

  Mar 2026
  Mo Tu We Th Fr Sa Su
                     1
   2  3  4  5  6  7  8    ← Mar 4  (Tue)  cycle: Mar 2 - Mar 8
   9 10 11 12 13 14 15    ← Mar 11 (Tue)  cycle: Mar 9 - Mar 15
  16 17 18 19 20 21 22    ← Mar 18 (Tue)  cycle: Mar 16 - Mar 22
  23 24 25 26 27 28 29    ← Mar 25 (Tue)  cycle: Mar 23 - Mar 29
  30 31

Result: 4 cycles
  ┌──────────────────────────────────────────┐
  │  billing: Mar  4  │  cycle: Mar 2 -  8  │
  │  billing: Mar 11  │  cycle: Mar 9 - 15  │
  │  billing: Mar 18  │  cycle: Mar 16 - 22 │
  │  billing: Mar 25  │  cycle: Mar 23 - 29 │
  └──────────────────────────────────────────┘
```

#### Car Insurance (yearly, anchor = Sep 1)

```
compute_billing_date(anchor=Sep 1, cadence="yearly", ref=Mar 2026)
  → day = min(1, 30) = 1
  → billing = 2026-09-01 (outside March, but cycle still shown)

get_cycle_range("yearly", Mar 2026)
  → start = 2026-01-01
  → end   = 2026-12-31

Result: 1 cycle
  ┌─────────────────────────────────────────────┐
  │  billing: Sep 1  │  cycle: Jan 1 - Dec 31   │
  └─────────────────────────────────────────────┘
```

### Payment Enrichment Flow

After cycles are generated for all items, `enrich_cycles_with_payments` marks which are paid:

```
All generated cycles (from above):
  Netflix   → [(Mar 1-31)]
  Yoga      → [(Mar 2-8), (Mar 9-15), (Mar 16-22), (Mar 23-29)]
  Insurance → [(Jan 1 - Dec 31)]
                    │
                    ▼
    ┌────────────────────────────────────────────┐
    │  Batch query RecurrentPayment              │
    │  WHERE recurrent_id IN (1, 2, 3)           │
    │    AND cycle_start >= Jan 1                 │
    │    AND cycle_end   <= Dec 31                │
    └───────────────────┬────────────────────────┘
                        │
                        ▼
    ┌────────────────────────────────────────────┐
    │  Build index:                              │
    │  (Netflix, Mar 1)  → txn #42              │
    │  (Yoga, Mar 2)     → txn #50              │
    │  (Yoga, Mar 9)     → txn #55              │
    └───────────────────┬────────────────────────┘
                        │
                        ▼
    ┌────────────────────────────────────────────┐
    │  Apply to cycles:                          │
    │                                            │
    │  Netflix  Mar 1-31:  is_paid=true  txn=42  │
    │  Yoga     Mar 2-8:   is_paid=true  txn=50  │
    │  Yoga     Mar 9-15:  is_paid=true  txn=55  │
    │  Yoga     Mar 16-22: is_paid=false         │
    │  Yoga     Mar 23-29: is_paid=false         │
    │  Insurance Jan-Dec:  is_paid=false         │
    └────────────────────────────────────────────┘
```

### Edge Cases in Billing Date Projection

```
Anchor = Jan 31 (monthly)
  → Feb: min(31, 28) = Feb 28      (or Feb 29 in leap year)
  → Mar: min(31, 31) = Mar 31
  → Apr: min(31, 30) = Apr 30

Anchor = Feb 29 (yearly, leap year)
  → 2024 (leap):     Feb 29
  → 2025 (non-leap): min(29, 28) = Feb 28

Anchor = Nov 15 (quarterly, offset=1 in Q4)
  → Q1: Jan + 1 = Feb 15
  → Q2: Apr + 1 = May 15
  → Q3: Jul + 1 = Aug 15
  → Q4: Oct + 1 = Nov 15
```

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
