# Dashboard — Tasks

## Backend

### T1: Create dashboard schemas
- `src/dashboard/__init__.py`
- `src/dashboard/schemas.py` — PeriodSummaryOut, BreakdownItemOut, BreakdownOut, UpcomingPaymentOut

### T2: Create dashboard service
- `src/dashboard/service.py` — get_period_summary(), get_spending_breakdown(), get_upcoming_payments()
- Queries transactions, recurrent, budgets, categories repos via UoW

### T3: Create dashboard router
- `src/dashboard/router.py` — 3 GET endpoints
- Register in `src/main.py`

### T4: Backend tests
- Unit tests for service functions with mocked UoW

## Frontend

### T5: Update use-dashboard hooks
- Enable hooks, use clientApi, map response types

### T6: Wire dashboard components
- Replace mock data with hook data
- Add loading states

### T7: E2E test
- Verify dashboard loads with real data
