# Dashboard Wiring — Requirements

## Problem

Dashboard components use hardcoded mock data from `lib/mock-data.ts`. The `use-dashboard.ts` hooks exist but are disabled (`enabled: false`) because backend endpoints don't exist yet.

## Goal

Wire dashboard components to real backend endpoints via the existing TanStack Query hooks. Replace mock data with live data.

## User Stories

### US-1: Wire Period Summary
**When** the dashboard loads
**Then** PeriodSummaryCard fetches real data from `GET /api/dashboard/summary`
**And** shows the current month's income, expenses, and net figures
**And** shows a loading skeleton while fetching

### US-2: Wire Spending Breakdown
**When** the dashboard loads
**Then** SpendingBreakdown fetches from `GET /api/dashboard/breakdown`
**And** renders income and expense categories with actual vs budgeted
**And** shows progress bars based on percentages

### US-3: Wire Upcoming Payments
**When** the dashboard loads
**Then** UpcomingPayments fetches from `GET /api/dashboard/upcoming`
**And** renders upcoming recurrent payments sorted by date
**And** shows amounts color-coded (income green, expense red)

### US-4: Wire Accounts Overview
**When** the dashboard loads
**Then** AccountsOverview fetches from `GET /api/accounts`
**And** groups accounts by type
**And** calculates and displays net worth

## Acceptance Criteria

- All 4 components fetch real data (no mock data imports)
- Loading skeletons show while data is fetching
- Error states handled gracefully (empty state or error message)
- Mock data file can be deleted or kept as reference only
- Hooks in `use-dashboard.ts` have `enabled: true`
- Uses `clientApi` from the ApiClient class

## Dependencies

- Backend dashboard endpoints (see `backend/docs/specs/dashboard/`)
- Existing `use-accounts.ts` hooks for AccountsOverview
