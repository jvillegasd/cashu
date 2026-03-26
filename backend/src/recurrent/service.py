"""Recurrent transaction domain business logic."""

from datetime import date, timedelta

from src.recurrent.schemas import CycleOut
from src.unit_of_work import IUnitOfWork


def _last_day_of_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - timedelta(days=1)).day


def _month_end(ref: date) -> date:
    """Return the last day of the month containing ref."""
    return date(ref.year, ref.month, _last_day_of_month(ref.year, ref.month))


def get_cycle_range(cadence: str, ref_date: date) -> tuple[date, date]:
    """Return (start, end) of the billing cycle containing ref_date."""
    if cadence == "weekly":
        start = ref_date - timedelta(days=ref_date.weekday())  # Monday
        return start, start + timedelta(days=6)

    if cadence == "quarterly":
        q_month = ((ref_date.month - 1) // 3) * 3 + 1
        start = ref_date.replace(month=q_month, day=1)
        end_month = q_month + 2
        return start, date(
            ref_date.year, end_month, _last_day_of_month(ref_date.year, end_month)
        )

    if cadence == "yearly":
        return ref_date.replace(month=1, day=1), ref_date.replace(month=12, day=31)

    # monthly (default)
    return ref_date.replace(day=1), _month_end(ref_date)


def compute_billing_date(anchor_date: date, cadence: str, ref_date: date) -> date:
    """Compute the billing date for the cycle containing ref_date.

    Projects the anchor's day/weekday into the current cycle period.
    """
    if cadence == "weekly":
        diff = anchor_date.weekday() - ref_date.weekday()
        return ref_date + timedelta(days=diff)

    if cadence == "yearly":
        day = min(anchor_date.day, _last_day_of_month(ref_date.year, anchor_date.month))
        return date(ref_date.year, anchor_date.month, day)

    if cadence == "quarterly":
        anchor_q_offset = (anchor_date.month - 1) % 3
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
    if cadence == "weekly":
        cycles = []
        month_start = viewing_month.replace(day=1)
        month_end = _month_end(viewing_month)
        anchor_weekday = anchor_date.weekday()
        days_ahead = (anchor_weekday - month_start.weekday()) % 7
        current = month_start + timedelta(days=days_ahead)
        while current <= month_end:
            c_start, c_end = get_cycle_range("weekly", current)
            cycles.append(
                CycleOut(billing_date=current, cycle_start=c_start, cycle_end=c_end)
            )
            current += timedelta(days=7)
        return cycles

    # monthly, quarterly, yearly — single cycle
    billing = compute_billing_date(anchor_date, cadence, viewing_month)
    c_start, c_end = get_cycle_range(cadence, viewing_month)
    return [CycleOut(billing_date=billing, cycle_start=c_start, cycle_end=c_end)]


async def enrich_cycles_with_payments(
    recurrent_items: list,
    cycles_map: dict[int, list[CycleOut]],
    uow: IUnitOfWork,
) -> None:
    """Batch-query RecurrentPayment and set is_paid + transaction_id on cycles."""
    if not recurrent_items:
        return

    all_ids = [r.id for r in recurrent_items]
    all_cycles = [c for cs in cycles_map.values() for c in cs]
    if not all_cycles:
        return

    min_start = min(c.cycle_start for c in all_cycles)
    max_end = max(c.cycle_end for c in all_cycles)

    payments = await uow.recurrent_payments.find_by_recurrent_ids_and_cycle(
        all_ids, min_start, max_end
    )

    payment_index: dict[tuple[int, date], int] = {
        (p.recurrent_id, p.cycle_start): p.transaction_id for p in payments
    }

    for r_id, cycles in cycles_map.items():
        for cycle in cycles:
            txn_id = payment_index.get((r_id, cycle.cycle_start))
            if txn_id is not None:
                cycle.is_paid = True
                cycle.transaction_id = txn_id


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
