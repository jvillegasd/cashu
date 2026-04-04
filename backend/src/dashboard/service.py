from datetime import date, timedelta

from src.constants import BRACKET_OPERATORS
from src.dashboard.schemas import (
    BreakdownItemOut,
    BreakdownOut,
    ExpenseGroupOut,
    PeriodSummaryOut,
    UpcomingPaymentOut,
)
from src.interfaces import IUnitOfWork
from src.pagination import PaginationParams
from src.schemas import QueryFilter

eq = BRACKET_OPERATORS["[eq]"]

UPCOMING_PAYMENTS_PAGE_SIZE = 500


def _month_range(month: date) -> tuple[date, date]:
    """Return first and last day of the given month."""
    first_day = month.replace(day=1)
    if month.month == 12:
        last_day = month.replace(year=month.year + 1, month=1, day=1) - timedelta(
            days=1
        )
    else:
        last_day = month.replace(month=month.month + 1, day=1) - timedelta(days=1)
    return first_day, last_day


async def get_period_summary(month: date, uow: IUnitOfWork) -> PeriodSummaryOut:
    first_day, last_day = _month_range(month)

    # Use SQL aggregation instead of loading all transactions
    totals, expense_groups = await uow.transactions.aggregate_period_summary(
        first_day, last_day
    )

    # Get projected income from active recurrent transactions (small set)
    recurrent_result = await uow.recurrent_transactions.find_all(
        filters=[
            QueryFilter(field_name="status", operation=eq, value="active"),
        ],
        pagination=PaginationParams(page=1, page_size=UPCOMING_PAYMENTS_PAGE_SIZE),
    )
    recurrents = recurrent_result.items

    income_earned = totals.income
    income_projected = sum(
        abs(float(r.expected_amount))
        for r in recurrents
        if r.category
        and r.category.treat_as_income
        and not r.category.hidden
        and not (r.category.category_group and r.category.category_group.hidden)
    )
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


async def get_spending_breakdown(month: date, uow: IUnitOfWork) -> BreakdownOut:
    first_day, last_day = _month_range(month)

    # Use SQL aggregation for per-group breakdown
    group_rows = await uow.transactions.aggregate_spending_breakdown(
        first_day, last_day
    )

    # Get budgets for the month (bounded query)
    budget_result = await uow.budgets.find_all(
        filters=[
            QueryFilter(field_name="month", operation=eq, value=first_day),
        ],
        pagination=PaginationParams(page=1, page_size=100),
    )
    budget_by_category: dict[int, float] = {
        b.category_id: float(b.budgeted) for b in budget_result.items
    }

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
    from src.recurrent.service import compute_billing_date

    today = date.today()
    end_date = today + timedelta(days=30)

    result = await uow.recurrent_transactions.find_all(
        filters=[
            QueryFilter(field_name="status", operation=eq, value="active"),
        ],
        pagination=PaginationParams(page=1, page_size=UPCOMING_PAYMENTS_PAGE_SIZE),
    )

    payments = []
    for r in result.items:
        if r.end_date and r.end_date < today:
            continue
        if r.category and r.category.hidden:
            continue
        if (
            r.category
            and r.category.category_group
            and r.category.category_group.hidden
        ):
            continue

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
