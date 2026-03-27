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

| Item | merchant | cadence | anchor_date | end_date |
|------|----------|---------|-------------|----------|
| #1 | Netflix | monthly | 2025-01-15 | NULL |
| #2 | Yoga Class | weekly | 2025-01-07 (Tue) | NULL |
| #3 | Car Insurance | yearly | 2025-09-01 | NULL |

**Request**: `GET /recurrent-transactions?cycle_date=2026-03-15`

#### Step 1 — Router: expiration check + dispatch

For each item the router checks `end_date` before calling `generate_cycles_for_month`:

```
router.list_recurrent_transactions()
│
├─ item #1 Netflix: end_date=NULL → not expired
│   └─ generate_cycles_for_month(
│        anchor_date = 2025-01-15,
│        cadence     = "monthly",
│        viewing_month = 2026-03-15
│      )
│
├─ item #2 Yoga: end_date=NULL → not expired
│   └─ generate_cycles_for_month(
│        anchor_date = 2025-01-07,   ← a Tuesday (weekday=1)
│        cadence     = "weekly",
│        viewing_month = 2026-03-15
│      )
│
└─ item #3 Insurance: end_date=NULL → not expired
    └─ generate_cycles_for_month(
         anchor_date = 2025-09-01,
         cadence     = "yearly",
         viewing_month = 2026-03-15
       )
```

#### Step 2 — Netflix (monthly): single cycle

`generate_cycles_for_month` hits the non-weekly branch and calls two helpers:

```
generate_cycles_for_month(anchor=2025-01-15, cadence="monthly", viewing=2026-03-15)
│
├─ compute_billing_date(
│    anchor_date = 2025-01-15,
│    cadence     = "monthly",
│    ref_date    = 2026-03-15
│  )
│  │
│  │  # monthly branch:
│  │  _last_day_of_month(2026, 3) → 31
│  │  day = min(15, 31) = 15
│  │  return date(2026, 3, 15)
│  │
│  └─ billing = 2026-03-15
│
├─ get_cycle_range(
│    cadence  = "monthly",
│    ref_date = 2026-03-15
│  )
│  │
│  │  # monthly branch:
│  │  start = 2026-03-15.replace(day=1) = 2026-03-01
│  │  _month_end(2026-03-15) → date(2026, 3, 31)
│  │  return (2026-03-01, 2026-03-31)
│  │
│  └─ cycle_start = 2026-03-01, cycle_end = 2026-03-31
│
└─ return [CycleOut(billing=Mar 15, start=Mar 1, end=Mar 31)]
```

#### Step 3 — Yoga Class (weekly): multiple cycles

`generate_cycles_for_month` hits the weekly branch and iterates:

```
generate_cycles_for_month(anchor=2025-01-07, cadence="weekly", viewing=2026-03-15)
│
├─ month_start = 2026-03-01 (Sunday, weekday=6)
├─ month_end   = 2026-03-31
│
├─ Find first occurrence of anchor weekday in month:
│   │
│   │  compute_billing_date(
│   │    anchor_date = 2025-01-07,     ← Tuesday (weekday=1)
│   │    cadence     = "weekly",
│   │    ref_date    = 2026-03-01      ← Sunday (weekday=6)
│   │  )
│   │  │
│   │  │  # weekly branch:
│   │  │  diff = 1 (Tue) - 6 (Sun) = -5
│   │  │  return 2026-03-01 + (-5 days) = 2026-02-24
│   │  │
│   │  └─ current = 2026-02-24 (before month_start!)
│   │
│   └─ current < month_start → current += 7 → 2026-03-03 (Tuesday)
│
├─ Iteration 1: current = 2026-03-03 (≤ Mar 31 ✓)
│   └─ get_cycle_range("weekly", 2026-03-03)
│       │  start = 2026-03-03 - 1 day (weekday=1) = 2026-03-02 (Monday)
│       │  end   = 2026-03-02 + 6 = 2026-03-08 (Sunday)
│       └─ CycleOut(billing=Mar 3, start=Mar 2, end=Mar 8)
│
├─ Iteration 2: current = 2026-03-10 (≤ Mar 31 ✓)
│   └─ get_cycle_range("weekly", 2026-03-10)
│       └─ CycleOut(billing=Mar 10, start=Mar 9, end=Mar 15)
│
├─ Iteration 3: current = 2026-03-17 (≤ Mar 31 ✓)
│   └─ get_cycle_range("weekly", 2026-03-17)
│       └─ CycleOut(billing=Mar 17, start=Mar 16, end=Mar 22)
│
├─ Iteration 4: current = 2026-03-24 (≤ Mar 31 ✓)
│   └─ get_cycle_range("weekly", 2026-03-24)
│       └─ CycleOut(billing=Mar 24, start=Mar 23, end=Mar 29)
│
├─ Iteration 5: current = 2026-03-31 (≤ Mar 31 ✓)
│   └─ get_cycle_range("weekly", 2026-03-31)
│       └─ CycleOut(billing=Mar 31, start=Mar 30, end=Apr 5)
│
├─ Iteration 6: current = 2026-04-07 (> Mar 31 ✗) → stop
│
└─ return 5 cycles

  Mar 2026
  Mo Tu We Th Fr Sa Su
                     1
   2  3  4  5  6  7  8    ← billing: Mar 3   cycle: Mar 2 - Mar 8
   9 10 11 12 13 14 15    ← billing: Mar 10  cycle: Mar 9 - Mar 15
  16 17 18 19 20 21 22    ← billing: Mar 17  cycle: Mar 16 - Mar 22
  23 24 25 26 27 28 29    ← billing: Mar 24  cycle: Mar 23 - Mar 29
  30 31                   ← billing: Mar 31  cycle: Mar 30 - Apr 5
```

#### Step 4 — Car Insurance (yearly): single cycle

```
generate_cycles_for_month(anchor=2025-09-01, cadence="yearly", viewing=2026-03-15)
│
├─ compute_billing_date(
│    anchor_date = 2025-09-01,
│    cadence     = "yearly",
│    ref_date    = 2026-03-15
│  )
│  │
│  │  # yearly branch:
│  │  _last_day_of_month(2026, 9) → 30
│  │  day = min(1, 30) = 1
│  │  return date(2026, 9, 1)
│  │
│  └─ billing = 2026-09-01 (outside March — but cycle still shown)
│
├─ get_cycle_range(
│    cadence  = "yearly",
│    ref_date = 2026-03-15
│  )
│  │
│  │  # yearly branch:
│  │  start = 2026-03-15.replace(month=1, day=1) = 2026-01-01
│  │  end   = 2026-03-15.replace(month=12, day=31) = 2026-12-31
│  │
│  └─ cycle_start = 2026-01-01, cycle_end = 2026-12-31
│
└─ return [CycleOut(billing=Sep 1, start=Jan 1, end=Dec 31)]
```

#### Step 5 — Router: enrich with payments

```
enrich_cycles_with_payments(
  recurrent_items = [Netflix #1, Yoga #2, Insurance #3],
  cycles_map = {
    1: [CycleOut(Mar 15, Mar 1-31)],
    2: [CycleOut(Mar 3, Mar 2-8), CycleOut(Mar 10, Mar 9-15), ...],  ← 5 cycles
    3: [CycleOut(Sep 1, Jan 1-Dec 31)],
  },
  uow
)
│
├─ all_ids    = [1, 2, 3]
├─ all_cycles = flatten → 7 CycleOut objects
├─ min_start  = min(Mar 1, Mar 2, ..., Jan 1) = 2026-01-01
├─ max_end    = max(Mar 31, ..., Dec 31)       = 2026-12-31
│
├─ SQL: find_by_recurrent_ids_and_cycle([1,2,3], 2026-01-01, 2026-12-31)
│   │
│   │  SELECT * FROM recurrent_payment
│   │  WHERE recurrent_id IN (1, 2, 3)
│   │    AND cycle_start >= '2026-01-01'
│   │    AND cycle_end   <= '2026-12-31'
│   │    AND deleted_at IS NULL
│   │    AND tenant_id = 1
│   │
│   └─ returns: [
│        RecurrentPayment(recurrent_id=1, cycle_start=Mar 1,  txn_id=42),
│        RecurrentPayment(recurrent_id=2, cycle_start=Mar 2,  txn_id=50),
│        RecurrentPayment(recurrent_id=2, cycle_start=Mar 9,  txn_id=55),
│      ]
│
├─ Build index (dict comprehension):
│   payment_index = {
│     (1, 2026-03-01): 42,
│     (2, 2026-03-02): 50,
│     (2, 2026-03-09): 55,
│   }
│
└─ Apply to each cycle:
    cycles_map[1][0]: key=(1, Mar 1)  → FOUND → is_paid=True, txn_id=42
    cycles_map[2][0]: key=(2, Mar 2)  → FOUND → is_paid=True, txn_id=50
    cycles_map[2][1]: key=(2, Mar 9)  → FOUND → is_paid=True, txn_id=55
    cycles_map[2][2]: key=(2, Mar 16) → miss  → is_paid=False
    cycles_map[2][3]: key=(2, Mar 23) → miss  → is_paid=False
    cycles_map[2][4]: key=(2, Mar 30) → miss  → is_paid=False
    cycles_map[3][0]: key=(3, Jan 1)  → miss  → is_paid=False
```

#### Step 6 — Router: build response

```
For each recurrent item:
  out = RecurrentTransactionOut.model_validate(item)
  out.cycles = cycles_map[item.id]

return PaginationResponse(
  items = [
    Netflix  { ..., cycles: [{billing: Mar 15, start: Mar 1,  end: Mar 31, is_paid: true,  txn: 42}] },
    Yoga     { ..., cycles: [{billing: Mar 3,  start: Mar 2,  end: Mar 8,  is_paid: true,  txn: 50},
                             {billing: Mar 10, start: Mar 9,  end: Mar 15, is_paid: true,  txn: 55},
                             {billing: Mar 17, start: Mar 16, end: Mar 22, is_paid: false, txn: null},
                             {billing: Mar 24, start: Mar 23, end: Mar 29, is_paid: false, txn: null},
                             {billing: Mar 31, start: Mar 30, end: Apr 5,  is_paid: false, txn: null}] },
    Insurance { ..., cycles: [{billing: Sep 1, start: Jan 1, end: Dec 31, is_paid: false, txn: null}] },
  ],
  total = 3, page = 1, ...
)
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
