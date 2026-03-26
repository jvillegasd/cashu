"""Recurrent transaction domain business logic."""

from datetime import date, timedelta

from src.recurrent.schemas import CycleOut
from src.unit_of_work import IUnitOfWork


def _last_day_of_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - timedelta(days=1)).day


def get_cycle_range(cadence: str, ref_date: date) -> tuple[date, date]:
    """Return (start, end) of the billing cycle containing ref_date."""
    if cadence == "weekly":
        start = ref_date - timedelta(days=ref_date.weekday())  # Monday
        return start, start + timedelta(days=6)
    if cadence == "quarterly":
        q_month = ((ref_date.month - 1) // 3) * 3 + 1
        start = ref_date.replace(month=q_month, day=1)
        if q_month + 3 > 12:
            end = ref_date.replace(year=ref_date.year + 1, month=1, day=1) - timedelta(
                days=1
            )
        else:
            end = ref_date.replace(month=q_month + 3, day=1) - timedelta(days=1)
        return start, end
    if cadence == "yearly":
        return ref_date.replace(month=1, day=1), ref_date.replace(month=12, day=31)
    # monthly (default)
    start = ref_date.replace(day=1)
    if ref_date.month == 12:
        end = ref_date.replace(year=ref_date.year + 1, month=1, day=1) - timedelta(
            days=1
        )
    else:
        end = ref_date.replace(month=ref_date.month + 1, day=1) - timedelta(days=1)
    return start, end


def compute_billing_date(anchor_date: date, cadence: str, ref_date: date) -> date:
    """Compute the billing date for the cycle containing ref_date.

    Projects the anchor's day/weekday into the current cycle period.
    """
    if cadence == "weekly":
        # Same weekday as anchor within the week of ref_date
        anchor_weekday = anchor_date.weekday()
        ref_weekday = ref_date.weekday()
        diff = anchor_weekday - ref_weekday
        return ref_date + timedelta(days=diff)

    if cadence == "yearly":
        day = min(anchor_date.day, _last_day_of_month(ref_date.year, anchor_date.month))
        return date(ref_date.year, anchor_date.month, day)

    if cadence == "quarterly":
        # Find the anchor's position within its quarter (month offset 0-2)
        anchor_q_offset = (anchor_date.month - 1) % 3
        # Find the start of the current quarter
        current_q_start = ((ref_date.month - 1) // 3) * 3 + 1
        target_month = current_q_start + anchor_q_offset
        if target_month > 12:
            target_month -= 12
        day = min(anchor_date.day, _last_day_of_month(ref_date.year, target_month))
        return date(ref_date.year, target_month, day)

    # monthly
    day = min(anchor_date.day, _last_day_of_month(ref_date.year, ref_date.month))
    return date(ref_date.year, ref_date.month, day)


def generate_cycles_for_month(
    anchor_date: date, cadence: str, viewing_month: date
) -> list[CycleOut]:
    """Generate all billing cycles within the viewing month.

    For monthly: 1 cycle.
    For weekly: 4-5 cycles (every occurrence of the anchor weekday in the month).
    For quarterly/yearly: 1 cycle (the current period's cycle, even if billing
    date falls in a different month).
    """
    month_start = viewing_month.replace(day=1)
    if viewing_month.month == 12:
        month_end = viewing_month.replace(day=31)
    else:
        month_end = viewing_month.replace(
            month=viewing_month.month + 1, day=1
        ) - timedelta(days=1)

    if cadence == "weekly":
        # Generate every occurrence of the anchor weekday in the month
        cycles = []
        anchor_weekday = anchor_date.weekday()
        # Find first occurrence of anchor weekday in the month
        day = month_start
        days_ahead = (anchor_weekday - day.weekday()) % 7
        first_occurrence = day + timedelta(days=days_ahead)
        current = first_occurrence
        while current <= month_end:
            c_start, c_end = get_cycle_range("weekly", current)
            cycles.append(
                CycleOut(
                    billing_date=current,
                    cycle_start=c_start,
                    cycle_end=c_end,
                )
            )
            current += timedelta(days=7)
        return cycles

    if cadence in ("quarterly", "yearly"):
        # Show the current period's cycle even if billing date is in another month
        billing = compute_billing_date(anchor_date, cadence, viewing_month)
        c_start, c_end = get_cycle_range(cadence, viewing_month)
        return [
            CycleOut(
                billing_date=billing,
                cycle_start=c_start,
                cycle_end=c_end,
            )
        ]

    # monthly
    billing = compute_billing_date(anchor_date, "monthly", viewing_month)
    c_start, c_end = get_cycle_range("monthly", viewing_month)
    return [
        CycleOut(
            billing_date=billing,
            cycle_start=c_start,
            cycle_end=c_end,
        )
    ]


async def enrich_cycles_with_payments(
    recurrent_items: list,
    cycles_map: dict[int, list[CycleOut]],
    uow: IUnitOfWork,
) -> None:
    """Batch-query RecurrentPayment and set is_paid + transaction_id on cycles."""
    if not recurrent_items:
        return

    # Collect all (recurrent_id, cycle_start, cycle_end) ranges to query
    all_ids = [r.id for r in recurrent_items]

    # Find the overall date range across all cycles
    all_cycles = [c for cs in cycles_map.values() for c in cs]
    if not all_cycles:
        return
    min_start = min(c.cycle_start for c in all_cycles)
    max_end = max(c.cycle_end for c in all_cycles)

    payments = await uow.recurrent_payments.find_by_recurrent_ids_and_cycle(
        all_ids, min_start, max_end
    )

    # Index payments by (recurrent_id, cycle_start)
    payment_index: dict[tuple[int, date], int] = {}
    for p in payments:
        payment_index[(p.recurrent_id, p.cycle_start)] = p.transaction_id

    # Apply to cycles
    for r_id, cycles in cycles_map.items():
        for cycle in cycles:
            key = (r_id, cycle.cycle_start)
            if key in payment_index:
                cycle.is_paid = True
                cycle.transaction_id = payment_index[key]


async def create_payment(
    recurrent_id: int,
    transaction_id: int,
    transaction_date: date,
    cadence: str,
    uow: IUnitOfWork,
) -> None:
    """Create a RecurrentPayment record for the cycle of the transaction date."""
    cycle_start, cycle_end = get_cycle_range(cadence, transaction_date)
    await uow.recurrent_payments.create(
        recurrent_id=recurrent_id,
        transaction_id=transaction_id,
        cycle_start=cycle_start,
        cycle_end=cycle_end,
    )


async def delete_payment_by_transaction(
    transaction_id: int,
    uow: IUnitOfWork,
) -> None:
    """Delete the RecurrentPayment record linked to a transaction."""
    await uow.recurrent_payments.delete_by_transaction_id(transaction_id)
