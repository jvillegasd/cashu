"""Recurrent transaction domain business logic."""

from datetime import date, timedelta

from src.interfaces import IUnitOfWork
from src.recurrent.models import RecurrentTransaction
from src.recurrent.schemas import CycleOut


def _last_day_of_month(year: int, month: int) -> int:
    if month == 12:
        return 31
    return (date(year, month + 1, 1) - timedelta(days=1)).day


def _quarter_start_month(month: int) -> int:
    """Return the first month of the quarter containing the given month."""
    return ((month - 1) // 3) * 3 + 1


def _month_end(ref: date) -> date:
    """Return the last day of the month containing ref."""
    return date(ref.year, ref.month, _last_day_of_month(ref.year, ref.month))


def get_cycle_range(cadence: str, ref_date: date) -> tuple[date, date]:
    """Return the calendar boundaries (start, end) of the cycle containing ref_date.

    Determines **the container** — the time period a ref_date falls within.
    This is independent of the anchor_date; it only depends on the cadence
    and the calendar position of ref_date.

    - weekly:    Monday–Sunday of the week containing ref_date
    - monthly:   1st–last day of the month containing ref_date
    - quarterly: 1st of quarter start month–last day of quarter end month
    - yearly:    Jan 1–Dec 31 of the year containing ref_date

    Used by generate_cycles_for_month (to set cycle_start/cycle_end)
    and create_payment (to determine which cycle a transaction belongs to).
    """
    if cadence == "weekly":
        start = ref_date - timedelta(days=ref_date.weekday())  # Monday
        return start, start + timedelta(days=6)

    if cadence == "quarterly":
        q_month = _quarter_start_month(ref_date.month)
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
    """Project the anchor_date into the cycle containing ref_date.

    Determines **the point** — when the bill is due within a cycle period.
    The anchor_date acts as a template: its day-of-week (weekly), day-of-month
    (monthly), month-offset+day (quarterly), or month+day (yearly) is projected
    into the cycle that ref_date falls in.

    - weekly:    same weekday as anchor in the week of ref_date
    - monthly:   anchor's day in ref_date's month (capped to month length)
    - quarterly: anchor's month offset within its quarter, applied to current quarter
    - yearly:    anchor's month+day in ref_date's year (day capped to month length)

    The day is capped via min(anchor.day, last_day_of_month) to handle months
    shorter than the anchor day (e.g., anchor=Jan 31 → Feb 28).

    Note: for weekly, the result may fall before ref_date (negative offset)
    if anchor's weekday is earlier in the week than ref_date's weekday.
    """
    if cadence == "weekly":
        diff = anchor_date.weekday() - ref_date.weekday()
        return ref_date + timedelta(days=diff)

    if cadence == "yearly":
        day = min(anchor_date.day, _last_day_of_month(ref_date.year, anchor_date.month))
        return date(ref_date.year, anchor_date.month, day)

    if cadence == "quarterly":
        anchor_q_offset = (anchor_date.month - 1) % 3
        current_q_start = _quarter_start_month(ref_date.month)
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
    """Generate all CycleOut objects visible within a calendar month.

    Combines compute_billing_date (the point) and get_cycle_range (the container)
    to produce complete cycle records for display.

    - weekly:              4-5 cycles. Uses compute_billing_date to find the first
                           occurrence of anchor's weekday in the month, adjusts
                           forward if it lands before month start, then iterates
                           every 7 days. Each iteration calls get_cycle_range to
                           get that week's Monday-Sunday boundaries.
    - monthly/quarterly/yearly: 1 cycle. Calls compute_billing_date once for the
                           billing date and get_cycle_range once for boundaries.
                           For quarterly/yearly the billing date may fall outside
                           the viewing month but the cycle is still returned.

    Each CycleOut is returned with is_paid=False; the caller is responsible for
    enriching with payment status via enrich_cycles_with_payments.
    """
    if cadence == "weekly":
        cycles = []
        month_start = viewing_month.replace(day=1)
        month_end = _month_end(viewing_month)
        current = compute_billing_date(anchor_date, "weekly", month_start)
        if current < month_start:
            current += timedelta(days=7)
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
    recurrent_items: list[RecurrentTransaction],
    cycles_map: dict[int, list[CycleOut]],
    uow: IUnitOfWork,
) -> None:
    """Batch-query RecurrentPayment records and mark cycles as paid in-place.

    1. Collects all recurrent IDs and finds the min/max date range across
       all cycles to make a single batch query.
    2. Builds an O(1) lookup index keyed by (recurrent_id, cycle_start).
    3. Iterates cycles_map and sets is_paid=True + transaction_id on any
       cycle that has a matching payment record.

    Mutates CycleOut objects in cycles_map directly — no return value.
    """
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
    """Create a RecurrentPayment linking a transaction to a recurrent cycle.

    Uses get_cycle_range(cadence, transaction_date) to determine which cycle
    the transaction falls in, then inserts a RecurrentPayment record.
    Protected by a unique constraint on (recurrent_id, cycle_start) — only
    one payment per cycle is allowed.

    Called by the transaction router when a transaction is created or
    updated with a recurrent_id.
    """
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
    """Soft-delete the RecurrentPayment linked to a transaction.

    Called by the transaction router when a linked transaction is deleted
    or its recurrent_id is changed/removed. No-op if no payment exists.
    """
    await uow.recurrent_payments.delete_by_transaction_id(transaction_id)
