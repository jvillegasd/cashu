# Dashboard Endpoints — Design

## Architecture

Dashboard is a read-only aggregation domain — no models, no migrations. Service functions query existing repos via UnitOfWork and return computed results.

```
src/dashboard/
├── __init__.py
├── schemas.py      # Output schemas
├── service.py      # Aggregation logic
└── router.py       # 3 GET endpoints
```

## Endpoints

### GET /dashboard/summary?month=YYYY-MM

**Query**: Optional `month` param (default: current month)

**Logic**:
1. Get all transactions for the month
2. Get active recurrent transactions
3. Compute:
   - `income_earned` = sum of transactions where `is_income=true`
   - `income_projected` = sum of `expected_amount` from income recurrent transactions
   - `income_remaining` = projected - earned
   - `expenses_recurring` = sum of transactions where `is_income=false` AND `recurrent_id IS NOT NULL`
   - `expenses_other` = sum of transactions where `is_income=false` AND `recurrent_id IS NULL`
   - `current_net` = income_earned - (expenses_recurring + expenses_other)
   - `projected_net` = income_projected - (expenses_recurring + expenses_other)

**Response**:
```json
{
  "income_earned": 8450.00,
  "income_projected": 12000.00,
  "income_remaining": 3550.00,
  "expenses_recurring": 3200.00,
  "expenses_other": 1450.00,
  "current_net": 3800.00,
  "projected_net": 7350.00
}
```

### GET /dashboard/breakdown?month=YYYY-MM

**Query**: Optional `month` param

**Logic**:
1. Get all transactions for the month with category relationships
2. Get budgets for the month
3. Group by category, split income vs expense
4. For each category: actual = sum(amounts), budgeted = budget.budgeted, percent = actual/group_total * 100

**Response**:
```json
{
  "income": [
    { "category": "Salary", "actual": 8450.00, "budgeted": 9500.00, "percent_total": 58 }
  ],
  "expenses": [
    { "category": "Housing", "actual": 2550.00, "budgeted": 2550.00, "percent_total": 55 }
  ]
}
```

### GET /dashboard/upcoming

**Logic**:
1. Get active recurrent transactions where `next_billing_date` between today and today+30
2. Include account relationship for label
3. Sort by date ascending, limit 10

**Response**:
```json
[
  {
    "id": 1,
    "name": "Rent Payment",
    "date": "2024-10-24",
    "amount": -2400.00,
    "is_income": false,
    "label": "Auto-Pay"
  }
]
```

## Dependencies

- `TenantableUnitOfWorkDependency` for all endpoints
- No FilterSet needed (simple query params)
- No pagination (fixed result sizes)

## Frontend Wiring

Update `use-dashboard.ts` hooks:
- Set `enabled: true`
- Use `clientApi` instead of old apiClient
- Map snake_case response to camelCase TypeScript types

Update dashboard components:
- Replace mock data imports with hook calls
- Add loading skeletons
- Handle empty states
