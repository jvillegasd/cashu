from datetime import date, timedelta

from src.budget.periods import get_period_boundaries
from src.dashboard.schemas import (
    BreakdownItemOut,
    BreakdownOut,
    ExpenseGroupOut,
    PeriodSummaryOut,
    UpcomingPaymentOut,
)
from src.interfaces import IUnitOfWork


async def get_period_summary(
    month: date,
    uow: IUnitOfWork,
    primary_currency: str = "USD",
    *,
    period_start: date | None = None,
    period_end: date | None = None,
) -> PeriodSummaryOut:
    if period_start is not None and period_end is not None:
        first_day, last_day = period_start, period_end
    else:
        first_day, last_day = get_period_boundaries(month, "monthly")

    # Use SQL aggregation instead of loading all transactions
    totals, expense_groups = await uow.transactions.aggregate_period_summary(
        first_day, last_day, primary_currency=primary_currency
    )

    # Get projected income via SQL aggregation
    income_earned = totals.income
    income_projected = await uow.recurrent_transactions.get_projected_income()
    if income_projected == 0:
        income_projected = income_earned
    income_remaining = income_projected - income_earned

    expenses_recurring = abs(totals.expense_recurring)
    expenses_other = abs(totals.expense_other)
    total_expenses = expenses_recurring + expenses_other

    current_net = totals.income + totals.expense_recurring + totals.expense_other
    projected_net = income_projected - total_expenses

    total_for_pct = sum(g.total for g in expense_groups) or 1
    expenses_by_group = [
        ExpenseGroupOut(
            group=g.group_name,
            amount=g.total,
            percent_total=round(g.total / total_for_pct * 100),
        )
        for g in sorted(expense_groups, key=lambda x: -x.total)
    ]

    return PeriodSummaryOut(
        income_earned=income_earned,
        income_projected=income_projected,
        income_remaining=income_remaining,
        expenses_recurring=expenses_recurring,
        expenses_other=expenses_other,
        current_net=current_net,
        projected_net=projected_net,
        expenses_by_group=expenses_by_group,
    )


async def get_spending_breakdown(
    month: date,
    uow: IUnitOfWork,
    primary_currency: str = "USD",
    *,
    period_start: date | None = None,
    period_end: date | None = None,
) -> BreakdownOut:
    if period_start is not None and period_end is not None:
        first_day, last_day = period_start, period_end
    else:
        first_day, last_day = get_period_boundaries(month, "monthly")

    # Use SQL aggregation for per-group breakdown
    group_rows = await uow.transactions.aggregate_spending_breakdown(
        first_day, last_day, primary_currency=primary_currency
    )

    # Get all budgets for the month as a flat map (no pagination needed)
    budget_by_category = await uow.budget_category_allocations.get_budgeted_by_category(
        first_day
    )

    income_items: list[BreakdownItemOut] = []
    expense_items: list[BreakdownItemOut] = []

    total_income = sum(abs(g.income) for g in group_rows if g.income) or 1
    total_expense = sum(g.expense for g in group_rows if g.expense) or 1

    for g in group_rows:
        budgeted = sum(budget_by_category.get(cid, 0.0) for cid in g.category_ids)

        if g.income:
            income_items.append(
                BreakdownItemOut(
                    category=g.group_name,
                    actual=g.income,
                    budgeted=budgeted,
                    percent_total=round(abs(g.income) / abs(total_income) * 100),
                )
            )
        if g.expense:
            expense_items.append(
                BreakdownItemOut(
                    category=g.group_name,
                    actual=g.expense,
                    budgeted=budgeted,
                    percent_total=round(g.expense / total_expense * 100),
                )
            )

    income_items.sort(key=lambda x: -abs(x.actual))
    expense_items.sort(key=lambda x: -x.actual)

    return BreakdownOut(
        income=income_items,
        expenses=expense_items,
    )


async def get_upcoming_payments(uow: IUnitOfWork) -> list[UpcomingPaymentOut]:
    """Return the next 10 upcoming payments within 30 days.

    Expired, hidden category, and hidden group filtering is done in SQL
    via find_active_visible(). Only billing date computation stays in
    Python since it depends on anchor_date + cadence logic.
    """
    from src.recurrent.service import compute_billing_date

    today = date.today()
    end_date = today + timedelta(days=30)

    recurrents = await uow.recurrent_transactions.find_active_visible()

    payments = []
    for r in recurrents:
        billing = compute_billing_date(r.anchor_date, r.cadence, today)
        if not (today <= billing <= end_date):
            continue
        is_income = r.category.treat_as_income if r.category else False
        label = r.account.name if r.account else None

        payments.append(
            UpcomingPaymentOut(
                id=r.id,
                name=r.merchant,
                date=billing,
                amount=float(r.expected_amount),
                is_income=is_income,
                label=label,
            )
        )

    payments.sort(key=lambda p: p.date)
    return payments[:10]
