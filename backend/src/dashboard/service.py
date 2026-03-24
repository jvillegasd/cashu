from datetime import date, timedelta

from src.constants import BRACKET_OPERATORS
from src.dashboard.schemas import (
    BreakdownItemOut,
    BreakdownOut,
    PeriodSummaryOut,
    UpcomingPaymentOut,
)
from src.pagination import PaginationParams
from src.schemas import QueryFilter
from src.unit_of_work import IUnitOfWork

eq = BRACKET_OPERATORS["[eq]"]
ge = BRACKET_OPERATORS["[ge]"]
le = BRACKET_OPERATORS["[le]"]
is_null = BRACKET_OPERATORS["[is_null]"]
is_not_null = BRACKET_OPERATORS["[is_not_null]"]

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


async def get_period_summary(month: date, uow: IUnitOfWork) -> PeriodSummaryOut:
    first_day, last_day = _month_range(month)

    # Get all transactions for the month
    txn_result = await uow.transactions.find_all(
        filters=[
            QueryFilter(field_name="date", operation=ge, value=first_day),
            QueryFilter(field_name="date", operation=le, value=last_day),
        ],
        pagination=ALL_RESULTS,
    )
    transactions = txn_result.items

    # Get active recurrent transactions
    recurrent_result = await uow.recurrent_transactions.find_all(
        filters=[
            QueryFilter(field_name="status", operation=eq, value="active"),
        ],
        pagination=ALL_RESULTS,
    )
    recurrents = recurrent_result.items

    # Calculate income
    income_earned = sum(t.amount for t in transactions if t.is_income)
    income_projected = sum(
        r.expected_amount
        for r in recurrents
        if r.category and r.category.treat_as_income
    )
    if income_projected == 0:
        income_projected = income_earned
    income_remaining = income_projected - income_earned

    # Calculate expenses
    expenses_recurring = sum(
        t.amount for t in transactions if not t.is_income and t.recurrent_id is not None
    )
    expenses_other = sum(
        t.amount for t in transactions if not t.is_income and t.recurrent_id is None
    )
    total_expenses = expenses_recurring + expenses_other

    return PeriodSummaryOut(
        income_earned=float(income_earned),
        income_projected=float(income_projected),
        income_remaining=float(income_remaining),
        expenses_recurring=float(expenses_recurring),
        expenses_other=float(expenses_other),
        current_net=float(income_earned - total_expenses),
        projected_net=float(income_projected - total_expenses),
    )


async def get_spending_breakdown(month: date, uow: IUnitOfWork) -> BreakdownOut:
    first_day, last_day = _month_range(month)

    # Get transactions for the month
    txn_result = await uow.transactions.find_all(
        filters=[
            QueryFilter(field_name="date", operation=ge, value=first_day),
            QueryFilter(field_name="date", operation=le, value=last_day),
        ],
        pagination=ALL_RESULTS,
    )
    transactions = txn_result.items

    # Get budgets for the month
    budget_result = await uow.budgets.find_all(
        filters=[
            QueryFilter(field_name="month", operation=eq, value=first_day),
        ],
        pagination=ALL_RESULTS,
    )
    budget_by_category: dict[int, float] = {
        b.category_id: float(b.budgeted) for b in budget_result.items
    }

    # Group by category
    income_by_cat: dict[str, float] = {}
    expense_by_cat: dict[str, float] = {}

    for t in transactions:
        cat_name = t.category.name if t.category else "Uncategorized"
        amount = float(t.amount)

        if t.is_income:
            income_by_cat[cat_name] = income_by_cat.get(cat_name, 0) + amount
        else:
            expense_by_cat[cat_name] = expense_by_cat.get(cat_name, 0) + amount

    # Build breakdown items
    def _build_items(
        by_cat: dict[str, float], transactions_list: list
    ) -> list[BreakdownItemOut]:
        total = sum(by_cat.values()) or 1
        items = []
        for cat_name, actual in sorted(by_cat.items(), key=lambda x: -x[1]):
            # Find budget for this category
            budgeted = 0.0
            for t in transactions_list:
                if t.category and t.category.name == cat_name and t.category_id:
                    budgeted = budget_by_category.get(t.category_id, 0.0)
                    break

            items.append(
                BreakdownItemOut(
                    category=cat_name,
                    actual=actual,
                    budgeted=budgeted,
                    percent_total=round(actual / total * 100),
                )
            )
        return items

    income_txns = [t for t in transactions if t.is_income]
    expense_txns = [t for t in transactions if not t.is_income]

    return BreakdownOut(
        income=_build_items(income_by_cat, income_txns),
        expenses=_build_items(expense_by_cat, expense_txns),
    )


async def get_upcoming_payments(uow: IUnitOfWork) -> list[UpcomingPaymentOut]:
    today = date.today()
    end_date = today + timedelta(days=30)

    result = await uow.recurrent_transactions.find_all(
        filters=[
            QueryFilter(field_name="status", operation=eq, value="active"),
            QueryFilter(field_name="next_billing_date", operation=ge, value=today),
            QueryFilter(field_name="next_billing_date", operation=le, value=end_date),
        ],
        pagination=PaginationParams(page=1, page_size=10),
        sort_by="next_billing_date",
        sort_order="asc",
    )

    payments = []
    for r in result.items:
        is_income = r.category.treat_as_income if r.category else False
        label = r.account.name if r.account else None
        amount = float(r.expected_amount) if is_income else -float(r.expected_amount)

        payments.append(
            UpcomingPaymentOut(
                id=r.id,
                name=r.merchant,
                date=r.next_billing_date,
                amount=amount,
                is_income=is_income,
                label=label,
            )
        )

    return payments
