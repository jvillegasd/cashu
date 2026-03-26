from datetime import date, timedelta

from src.constants import BRACKET_OPERATORS
from src.dashboard.schemas import (
    BreakdownItemOut,
    BreakdownOut,
    ExpenseGroupOut,
    PeriodSummaryOut,
    UpcomingPaymentOut,
)
from src.pagination import PaginationParams
from src.schemas import QueryFilter
from src.unit_of_work import IUnitOfWork

eq = BRACKET_OPERATORS["[eq]"]
ge = BRACKET_OPERATORS["[ge]"]
le = BRACKET_OPERATORS["[le]"]

ALL_RESULTS = PaginationParams(page=-1)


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


def _is_income_category(transaction) -> bool:
    """Check if a transaction's category is marked as income and trackable."""
    cat = transaction.category
    if not cat:
        return False
    if cat.hidden:
        return False
    group = cat.category_group
    if group and group.hidden:
        return False
    return cat.treat_as_income or (group.treat_as_income if group else False)


def _is_trackable(transaction) -> bool:
    """Check if a transaction's category is trackable (not hidden)."""
    cat = transaction.category
    if not cat:
        return True
    if cat.hidden:
        return False
    group = cat.category_group
    if group and group.hidden:
        return False
    return True


async def get_period_summary(month: date, uow: IUnitOfWork) -> PeriodSummaryOut:
    first_day, last_day = _month_range(month)

    txn_result = await uow.transactions.find_all(
        filters=[
            QueryFilter(field_name="date", operation=ge, value=first_day),
            QueryFilter(field_name="date", operation=le, value=last_day),
        ],
        pagination=ALL_RESULTS,
    )
    transactions = txn_result.items

    recurrent_result = await uow.recurrent_transactions.find_all(
        filters=[
            QueryFilter(field_name="status", operation=eq, value="active"),
        ],
        pagination=ALL_RESULTS,
    )
    recurrents = recurrent_result.items

    trackable = [t for t in transactions if _is_trackable(t)]

    # Raw sums — income amounts are positive, expense amounts are negative
    raw_income = sum(float(t.amount) for t in trackable if _is_income_category(t))
    raw_expense_recurring = sum(
        float(t.amount)
        for t in trackable
        if not _is_income_category(t) and t.recurrent_id is not None
    )
    raw_expense_other = sum(
        float(t.amount)
        for t in trackable
        if not _is_income_category(t) and t.recurrent_id is None
    )

    income_earned = raw_income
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

    # Display values for expenses as positive numbers
    expenses_recurring = abs(raw_expense_recurring)
    expenses_other = abs(raw_expense_other)
    total_expenses = expenses_recurring + expenses_other

    # Net = sum of all raw trackable amounts (positive income + negative expenses)
    current_net = raw_income + raw_expense_recurring + raw_expense_other
    projected_net = income_projected - total_expenses

    # Expenses grouped by category group
    group_totals: dict[str, float] = {}
    for t in trackable:
        if _is_income_category(t):
            continue
        cat = t.category
        if not cat or not cat.category_group:
            group_name = "Uncategorized"
        else:
            group_name = cat.category_group.name
        group_totals[group_name] = group_totals.get(group_name, 0) + abs(
            float(t.amount)
        )

    total_for_pct = sum(group_totals.values()) or 1
    expenses_by_group = [
        ExpenseGroupOut(
            group=name,
            amount=amount,
            percent_total=round(amount / total_for_pct * 100),
        )
        for name, amount in sorted(group_totals.items(), key=lambda x: -x[1])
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

    txn_result = await uow.transactions.find_all(
        filters=[
            QueryFilter(field_name="date", operation=ge, value=first_day),
            QueryFilter(field_name="date", operation=le, value=last_day),
        ],
        pagination=ALL_RESULTS,
    )
    transactions = txn_result.items

    budget_result = await uow.budgets.find_all(
        filters=[
            QueryFilter(field_name="month", operation=eq, value=first_day),
        ],
        pagination=ALL_RESULTS,
    )
    budget_by_category: dict[int, float] = {
        b.category_id: float(b.budgeted) for b in budget_result.items
    }

    income_by_group: dict[str, float] = {}
    expense_by_group: dict[str, float] = {}
    # Track category IDs per group for budget lookup
    group_category_ids: dict[str, list[int]] = {}

    for t in transactions:
        if not _is_trackable(t):
            continue
        cat = t.category
        if not cat:
            group_name = "Uncategorized"
        elif cat.category_group:
            group_name = cat.category_group.name
        else:
            group_name = cat.name
        amount = float(t.amount)

        if _is_income_category(t):
            income_by_group[group_name] = income_by_group.get(group_name, 0) + amount
        else:
            expense_by_group[group_name] = expense_by_group.get(group_name, 0) + abs(
                amount
            )

        if cat and cat.id:
            group_category_ids.setdefault(group_name, [])
            if cat.id not in group_category_ids[group_name]:
                group_category_ids[group_name].append(cat.id)

    def _build_items(by_group: dict[str, float]) -> list[BreakdownItemOut]:
        total = sum(by_group.values()) or 1
        items = []
        for name, actual in sorted(by_group.items(), key=lambda x: -abs(x[1])):
            budgeted = sum(
                budget_by_category.get(cid, 0.0)
                for cid in group_category_ids.get(name, [])
            )
            items.append(
                BreakdownItemOut(
                    category=name,
                    actual=actual,
                    budgeted=budgeted,
                    percent_total=round(abs(actual) / abs(total) * 100),
                )
            )
        return items

    return BreakdownOut(
        income=_build_items(income_by_group),
        expenses=_build_items(expense_by_group),
    )


async def get_upcoming_payments(uow: IUnitOfWork) -> list[UpcomingPaymentOut]:
    from src.recurrent.service import compute_billing_date

    today = date.today()
    end_date = today + timedelta(days=30)

    result = await uow.recurrent_transactions.find_all(
        filters=[
            QueryFilter(field_name="status", operation=eq, value="active"),
        ],
        pagination=ALL_RESULTS,
    )

    payments = []
    for r in result.items:
        # Skip expired items
        if r.end_date and r.end_date < today:
            continue
        # Skip hidden categories/groups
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
