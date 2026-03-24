# Dashboard Endpoints — Requirements

## Problem

The frontend dashboard renders 4 components (Period Summary, Accounts Overview, Spending Breakdown, Upcoming Payments) using hardcoded mock data. The backend has no dashboard endpoints — only CRUD for individual domains (transactions, accounts, budgets, recurrent, categories).

## Goal

Create backend endpoints that aggregate data from existing domains to serve the dashboard. The frontend should replace mock data with real API calls.

## User Stories

### US-1: Period Summary
**When** a user views the dashboard
**Then** they see a summary for the current month showing:
- Income earned (sum of actual income transactions)
- Income projected (sum of expected amounts from income recurrent transactions)
- Income remaining (projected - earned)
- Expenses recurring (sum of transactions linked to a recurrent transaction)
- Expenses other (sum of expense transactions not linked to recurrent)
- Current net (earned - total expenses)
- Projected net (projected income - total expenses)

**Acceptance Criteria:**
- `GET /dashboard/summary` returns the above fields
- Accepts optional `month` query param (YYYY-MM format, defaults to current month)
- Only considers non-deleted transactions within the specified month
- Only considers active recurrent transactions (status = "active")
- All amounts are numbers (not strings)
- Tenant-scoped (uses authenticated user's tenant)

### US-2: Spending Breakdown
**When** a user views the dashboard
**Then** they see income and expenses grouped by category with:
- Category name
- Actual amount (sum of transactions for the month)
- Budgeted amount (from budget allocations for the month)
- Percentage of total

**Acceptance Criteria:**
- `GET /dashboard/breakdown` returns `{ income: [...], expenses: [...] }`
- Each item has `category`, `actual`, `budgeted`, `percent_total`
- Income categories: transactions where `is_income = true`, grouped by category
- Expense categories: transactions where `is_income = false`, grouped by category
- Budgeted comes from `budget` table matching category + month
- `percent_total` = (actual / sum of all in group) * 100, rounded to nearest integer
- Accepts optional `month` query param
- Sorted by `actual` descending within each group
- Tenant-scoped

### US-3: Upcoming Payments
**When** a user views the dashboard
**Then** they see upcoming recurring payments/income within the next 30 days:
- Name (merchant from recurrent transaction)
- Date (next_billing_date)
- Amount (expected_amount)
- Whether it's income or expense
- Label (account name or payment method)

**Acceptance Criteria:**
- `GET /dashboard/upcoming` returns an array of upcoming payments
- Filters recurrent transactions where `next_billing_date` is between today and today + 30 days
- Only includes active recurrent transactions (status = "active")
- Includes related account name as `label`
- Sorted by `next_billing_date` ascending
- Limited to 10 items
- Tenant-scoped

### US-4: Accounts Overview (existing endpoint)
**When** a user views the dashboard
**Then** they see accounts grouped by type with balances and net worth

**Acceptance Criteria:**
- Uses existing `GET /accounts` endpoint (no new backend work)
- Frontend groups accounts by type (cash, credit, investment, loan)
- Net worth calculated on frontend as sum of all balances
- Already has `useAllAccounts` and `useAccountGroups` hooks

## Out of Scope

- Historical trend data (month-over-month comparisons)
- Budget alerts or notifications
- Real-time balance updates
- Account syncing with external services

## Dependencies

- Existing domains: `transaction`, `account`, `budget_allocation`, `recurrent`, `category`
- All dashboard endpoints are read-only aggregations — no new models or migrations needed
