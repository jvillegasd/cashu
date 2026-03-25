"""Unit tests for recurrent transaction domain service — pure function tests."""

from datetime import date

import pytest
from src.recurrent.schemas import CycleOut
from src.recurrent.service import (
    compute_billing_date,
    generate_cycles_for_month,
    get_cycle_range,
)

# ---------------------------------------------------------------------------
# compute_billing_date
# ---------------------------------------------------------------------------


class TestComputeBillingDateMonthly:
    def test_normal_case(self):
        """Anchor day 15, ref March → March 15."""
        result = compute_billing_date(date(2024, 1, 15), "monthly", date(2024, 3, 10))
        assert result == date(2024, 3, 15)

    def test_anchor_day_31_in_february_non_leap(self):
        """Anchor day 31 clamps to Feb 28 in a non-leap year."""
        result = compute_billing_date(date(2024, 1, 31), "monthly", date(2025, 2, 10))
        assert result == date(2025, 2, 28)

    def test_anchor_day_31_in_february_leap(self):
        """Anchor day 31 clamps to Feb 29 in a leap year."""
        result = compute_billing_date(date(2024, 1, 31), "monthly", date(2024, 2, 10))
        assert result == date(2024, 2, 29)

    def test_anchor_day_30_in_february_non_leap(self):
        """Anchor day 30 clamps to Feb 28 in a non-leap year."""
        result = compute_billing_date(date(2024, 3, 30), "monthly", date(2025, 2, 5))
        assert result == date(2025, 2, 28)

    def test_anchor_day_30_in_february_leap(self):
        """Anchor day 30 clamps to Feb 29 in a leap year."""
        result = compute_billing_date(date(2024, 3, 30), "monthly", date(2024, 2, 5))
        assert result == date(2024, 2, 29)

    def test_anchor_day_31_in_30_day_month(self):
        """Anchor day 31 clamps to 30 in April."""
        result = compute_billing_date(date(2024, 1, 31), "monthly", date(2024, 4, 15))
        assert result == date(2024, 4, 30)

    def test_anchor_day_1(self):
        """Anchor day 1 always stays on the 1st."""
        result = compute_billing_date(date(2024, 1, 1), "monthly", date(2024, 6, 20))
        assert result == date(2024, 6, 1)

    def test_december_ref(self):
        """Monthly billing in December works correctly."""
        result = compute_billing_date(date(2024, 1, 15), "monthly", date(2024, 12, 3))
        assert result == date(2024, 12, 15)


class TestComputeBillingDateWeekly:
    def test_anchor_wednesday_ref_monday(self):
        """Anchor is Wednesday, ref is Monday → Wednesday of that week."""
        # 2024-03-06 is Wednesday, 2024-03-04 is Monday
        anchor = date(2024, 3, 6)  # Wednesday
        ref = date(2024, 3, 4)  # Monday
        result = compute_billing_date(anchor, "weekly", ref)
        assert result == date(2024, 3, 6)  # Wednesday of that week
        assert result.weekday() == 2  # Wednesday

    def test_anchor_friday_ref_saturday(self):
        """Anchor is Friday, ref is Saturday → Friday of that week (day before)."""
        # 2024-03-08 is Friday, 2024-03-09 is Saturday
        anchor = date(2024, 3, 8)  # Friday
        ref = date(2024, 3, 9)  # Saturday
        result = compute_billing_date(anchor, "weekly", ref)
        assert result == date(2024, 3, 8)  # Friday
        assert result.weekday() == 4  # Friday

    def test_anchor_monday_ref_monday(self):
        """Same weekday returns the ref_date itself."""
        anchor = date(2024, 3, 4)  # Monday
        ref = date(2024, 3, 11)  # Monday
        result = compute_billing_date(anchor, "weekly", ref)
        assert result == date(2024, 3, 11)

    def test_anchor_sunday_ref_tuesday(self):
        """Anchor Sunday, ref Tuesday → Sunday of that week (goes forward).

        diff = 6 (Sunday) - 1 (Tuesday) = +5 days → Mar 12 + 5 = Mar 17.
        """
        anchor = date(2024, 3, 10)  # Sunday
        ref = date(2024, 3, 12)  # Tuesday
        result = compute_billing_date(anchor, "weekly", ref)
        assert result == date(2024, 3, 17)  # Sunday
        assert result.weekday() == 6  # Sunday

    @pytest.mark.parametrize(
        "anchor_weekday,ref_date,expected",
        [
            # anchor Monday(0), ref Wed → Mon of that week
            (date(2024, 1, 1), date(2024, 3, 6), date(2024, 3, 4)),
            # anchor Thursday(3), ref Mon → Thurs of that week
            (date(2024, 1, 4), date(2024, 3, 4), date(2024, 3, 7)),
        ],
        ids=["monday-anchor-wednesday-ref", "thursday-anchor-monday-ref"],
    )
    def test_parametrized_weekly(self, anchor_weekday, ref_date, expected):
        result = compute_billing_date(anchor_weekday, "weekly", ref_date)
        assert result == expected


class TestComputeBillingDateQuarterly:
    def test_anchor_1st_month_ref_3rd_month(self):
        """Anchor in 1st month of Q1, ref in 3rd month of Q2."""
        # Anchor Jan 15 (offset 0 in Q1), ref Jun 10 (Q2: Apr-Jun)
        # Q2 start = 4, offset 0 → Apr, day 15
        result = compute_billing_date(date(2024, 1, 15), "quarterly", date(2024, 6, 10))
        assert result == date(2024, 4, 15)

    def test_anchor_2nd_month_ref_different_quarter(self):
        """Anchor in 2nd month of Q1, ref in Q3."""
        # Anchor Feb 20 (offset 1 in Q1), ref Aug 5 (Q3: Jul-Sep)
        # Q3 start = 7, offset 1 → Aug, day 20
        result = compute_billing_date(date(2024, 2, 20), "quarterly", date(2024, 8, 5))
        assert result == date(2024, 8, 20)

    def test_anchor_3rd_month_ref_Q4(self):
        """Anchor in 3rd month of Q1, ref in Q4."""
        # Anchor Mar 10 (offset 2), ref Nov 15 (Q4: Oct-Dec)
        # Q4 start = 10, offset 2 → Dec, day 10
        result = compute_billing_date(
            date(2024, 3, 10), "quarterly", date(2024, 11, 15)
        )
        assert result == date(2024, 12, 10)

    def test_day_clamping_in_quarter(self):
        """Anchor day 31 clamps when target month has fewer days."""
        # Anchor Jan 31 (offset 0), ref Q2 (Apr-Jun) → Apr has 30 days
        result = compute_billing_date(date(2024, 1, 31), "quarterly", date(2024, 5, 1))
        assert result == date(2024, 4, 30)

    def test_anchor_feb_offset_in_Q3(self):
        """Anchor Feb (offset 1), ref in Q3 → Aug."""
        result = compute_billing_date(date(2024, 2, 28), "quarterly", date(2024, 7, 1))
        assert result == date(2024, 8, 28)


class TestComputeBillingDateYearly:
    def test_normal_case(self):
        """Anchor Mar 15, ref 2025 → 2025-03-15."""
        result = compute_billing_date(date(2024, 3, 15), "yearly", date(2025, 6, 1))
        assert result == date(2025, 3, 15)

    def test_leap_year_anchor_feb29_in_non_leap_year(self):
        """Anchor Feb 29 in leap year, ref in non-leap year → clamps to Feb 28."""
        result = compute_billing_date(date(2024, 2, 29), "yearly", date(2025, 6, 1))
        assert result == date(2025, 2, 28)

    def test_leap_year_anchor_feb29_in_leap_year(self):
        """Anchor Feb 29 in leap year, ref in another leap year → Feb 29."""
        result = compute_billing_date(date(2024, 2, 29), "yearly", date(2028, 6, 1))
        assert result == date(2028, 2, 29)

    def test_anchor_dec31(self):
        """Anchor Dec 31 stays Dec 31 in any year."""
        result = compute_billing_date(date(2024, 12, 31), "yearly", date(2025, 1, 15))
        assert result == date(2025, 12, 31)

    def test_anchor_jan1(self):
        """Anchor Jan 1 stays Jan 1 in target year."""
        result = compute_billing_date(date(2024, 1, 1), "yearly", date(2030, 8, 20))
        assert result == date(2030, 1, 1)


# ---------------------------------------------------------------------------
# get_cycle_range
# ---------------------------------------------------------------------------


class TestGetCycleRangeMonthly:
    def test_january(self):
        start, end = get_cycle_range("monthly", date(2024, 1, 15))
        assert start == date(2024, 1, 1)
        assert end == date(2024, 1, 31)

    def test_february_non_leap(self):
        start, end = get_cycle_range("monthly", date(2025, 2, 10))
        assert start == date(2025, 2, 1)
        assert end == date(2025, 2, 28)

    def test_february_leap(self):
        start, end = get_cycle_range("monthly", date(2024, 2, 10))
        assert start == date(2024, 2, 1)
        assert end == date(2024, 2, 29)

    def test_december_year_boundary(self):
        start, end = get_cycle_range("monthly", date(2024, 12, 25))
        assert start == date(2024, 12, 1)
        assert end == date(2024, 12, 31)

    def test_april_30_day_month(self):
        start, end = get_cycle_range("monthly", date(2024, 4, 15))
        assert start == date(2024, 4, 1)
        assert end == date(2024, 4, 30)

    def test_ref_on_first_day(self):
        start, end = get_cycle_range("monthly", date(2024, 6, 1))
        assert start == date(2024, 6, 1)
        assert end == date(2024, 6, 30)

    def test_ref_on_last_day(self):
        start, end = get_cycle_range("monthly", date(2024, 7, 31))
        assert start == date(2024, 7, 1)
        assert end == date(2024, 7, 31)


class TestGetCycleRangeWeekly:
    def test_monday_edge(self):
        """Ref on Monday → cycle starts that Monday."""
        ref = date(2024, 3, 4)  # Monday
        start, end = get_cycle_range("weekly", ref)
        assert start == date(2024, 3, 4)  # Monday
        assert end == date(2024, 3, 10)  # Sunday
        assert start.weekday() == 0
        assert end.weekday() == 6

    def test_sunday_edge(self):
        """Ref on Sunday → cycle starts the preceding Monday."""
        ref = date(2024, 3, 10)  # Sunday
        start, end = get_cycle_range("weekly", ref)
        assert start == date(2024, 3, 4)  # Monday
        assert end == date(2024, 3, 10)  # Sunday

    def test_mid_week(self):
        """Ref on Wednesday → cycle starts Monday."""
        ref = date(2024, 3, 6)  # Wednesday
        start, end = get_cycle_range("weekly", ref)
        assert start == date(2024, 3, 4)
        assert end == date(2024, 3, 10)

    def test_week_spanning_month_boundary(self):
        """Week that spans month boundary (e.g., Jan 29 Mon - Feb 4 Sun)."""
        ref = date(2024, 1, 31)  # Wednesday
        start, end = get_cycle_range("weekly", ref)
        assert start == date(2024, 1, 29)  # Monday
        assert end == date(2024, 2, 4)  # Sunday

    def test_week_spanning_year_boundary(self):
        """Week spanning Dec 30 (Mon) to Jan 5 (Sun)."""
        ref = date(2025, 1, 1)  # Wednesday
        start, end = get_cycle_range("weekly", ref)
        assert start == date(2024, 12, 30)  # Monday
        assert end == date(2025, 1, 5)  # Sunday


class TestGetCycleRangeQuarterly:
    @pytest.mark.parametrize(
        "ref_date,expected_start,expected_end",
        [
            (date(2024, 1, 15), date(2024, 1, 1), date(2024, 3, 31)),
            (date(2024, 2, 28), date(2024, 1, 1), date(2024, 3, 31)),
            (date(2024, 3, 31), date(2024, 1, 1), date(2024, 3, 31)),
        ],
        ids=["Q1-jan", "Q1-feb", "Q1-mar"],
    )
    def test_q1(self, ref_date, expected_start, expected_end):
        start, end = get_cycle_range("quarterly", ref_date)
        assert start == expected_start
        assert end == expected_end

    @pytest.mark.parametrize(
        "ref_date,expected_start,expected_end",
        [
            (date(2024, 4, 1), date(2024, 4, 1), date(2024, 6, 30)),
            (date(2024, 5, 15), date(2024, 4, 1), date(2024, 6, 30)),
            (date(2024, 6, 30), date(2024, 4, 1), date(2024, 6, 30)),
        ],
        ids=["Q2-apr", "Q2-may", "Q2-jun"],
    )
    def test_q2(self, ref_date, expected_start, expected_end):
        start, end = get_cycle_range("quarterly", ref_date)
        assert start == expected_start
        assert end == expected_end

    @pytest.mark.parametrize(
        "ref_date,expected_start,expected_end",
        [
            (date(2024, 7, 1), date(2024, 7, 1), date(2024, 9, 30)),
            (date(2024, 8, 20), date(2024, 7, 1), date(2024, 9, 30)),
            (date(2024, 9, 30), date(2024, 7, 1), date(2024, 9, 30)),
        ],
        ids=["Q3-jul", "Q3-aug", "Q3-sep"],
    )
    def test_q3(self, ref_date, expected_start, expected_end):
        start, end = get_cycle_range("quarterly", ref_date)
        assert start == expected_start
        assert end == expected_end

    @pytest.mark.parametrize(
        "ref_date,expected_start,expected_end",
        [
            (date(2024, 10, 1), date(2024, 10, 1), date(2024, 12, 31)),
            (date(2024, 11, 15), date(2024, 10, 1), date(2024, 12, 31)),
            (date(2024, 12, 31), date(2024, 10, 1), date(2024, 12, 31)),
        ],
        ids=["Q4-oct", "Q4-nov", "Q4-dec"],
    )
    def test_q4(self, ref_date, expected_start, expected_end):
        start, end = get_cycle_range("quarterly", ref_date)
        assert start == expected_start
        assert end == expected_end


class TestGetCycleRangeYearly:
    def test_any_date_gives_full_year(self):
        start, end = get_cycle_range("yearly", date(2024, 7, 15))
        assert start == date(2024, 1, 1)
        assert end == date(2024, 12, 31)

    def test_jan_1(self):
        start, end = get_cycle_range("yearly", date(2024, 1, 1))
        assert start == date(2024, 1, 1)
        assert end == date(2024, 12, 31)

    def test_dec_31(self):
        start, end = get_cycle_range("yearly", date(2024, 12, 31))
        assert start == date(2024, 1, 1)
        assert end == date(2024, 12, 31)

    def test_different_years(self):
        for year in (2023, 2024, 2025):
            start, end = get_cycle_range("yearly", date(year, 6, 1))
            assert start == date(year, 1, 1)
            assert end == date(year, 12, 31)


# ---------------------------------------------------------------------------
# generate_cycles_for_month
# ---------------------------------------------------------------------------


class TestGenerateCyclesMonthly:
    def test_returns_exactly_one_cycle(self):
        anchor = date(2024, 1, 15)
        cycles = generate_cycles_for_month(anchor, "monthly", date(2024, 3, 1))
        assert len(cycles) == 1

    def test_cycle_structure(self):
        anchor = date(2024, 1, 15)
        cycles = generate_cycles_for_month(anchor, "monthly", date(2024, 3, 1))
        cycle = cycles[0]
        assert isinstance(cycle, CycleOut)
        assert cycle.billing_date == date(2024, 3, 15)
        assert cycle.cycle_start == date(2024, 3, 1)
        assert cycle.cycle_end == date(2024, 3, 31)
        assert cycle.is_paid is False
        assert cycle.transaction_id is None

    def test_anchor_day_clamped_in_february(self):
        anchor = date(2024, 1, 31)
        cycles = generate_cycles_for_month(anchor, "monthly", date(2025, 2, 1))
        assert cycles[0].billing_date == date(2025, 2, 28)
        assert cycles[0].cycle_start == date(2025, 2, 1)
        assert cycles[0].cycle_end == date(2025, 2, 28)

    def test_december_viewing_month(self):
        anchor = date(2024, 1, 10)
        cycles = generate_cycles_for_month(anchor, "monthly", date(2024, 12, 1))
        assert len(cycles) == 1
        assert cycles[0].billing_date == date(2024, 12, 10)
        assert cycles[0].cycle_start == date(2024, 12, 1)
        assert cycles[0].cycle_end == date(2024, 12, 31)


class TestGenerateCyclesWeekly:
    def test_returns_4_or_5_cycles(self):
        """A month should have 4 or 5 occurrences of any weekday."""
        anchor = date(2024, 3, 6)  # Wednesday
        cycles = generate_cycles_for_month(anchor, "weekly", date(2024, 3, 1))
        assert len(cycles) in (4, 5)

    def test_march_2024_wednesdays(self):
        """March 2024 has 5 Wednesdays: 6, 13, 20, 27 — wait, Mar 1 is Friday.
        Wednesdays: Mar 6, 13, 20, 27 → 4 Wednesdays."""
        anchor = date(2024, 3, 6)  # Wednesday
        cycles = generate_cycles_for_month(anchor, "weekly", date(2024, 3, 1))
        billing_dates = [c.billing_date for c in cycles]
        assert billing_dates == [
            date(2024, 3, 6),
            date(2024, 3, 13),
            date(2024, 3, 20),
            date(2024, 3, 27),
        ]

    def test_month_with_5_occurrences(self):
        """August 2024 starts on Thursday → 5 Thursdays: 1, 8, 15, 22, 29."""
        anchor = date(2024, 8, 1)  # Thursday
        cycles = generate_cycles_for_month(anchor, "weekly", date(2024, 8, 1))
        assert len(cycles) == 5
        billing_dates = [c.billing_date for c in cycles]
        assert billing_dates == [
            date(2024, 8, 1),
            date(2024, 8, 8),
            date(2024, 8, 15),
            date(2024, 8, 22),
            date(2024, 8, 29),
        ]

    def test_first_day_of_month_alignment(self):
        """When the anchor weekday falls on the 1st of the month."""
        # July 2024: Monday is July 1
        anchor = date(2024, 7, 1)  # Monday
        cycles = generate_cycles_for_month(anchor, "weekly", date(2024, 7, 1))
        assert cycles[0].billing_date == date(2024, 7, 1)

    def test_last_day_of_month_alignment(self):
        """When the anchor weekday falls on the last day of the month."""
        # March 2024: Sunday is March 31
        anchor = date(2024, 3, 31)  # Sunday
        cycles = generate_cycles_for_month(anchor, "weekly", date(2024, 3, 1))
        billing_dates = [c.billing_date for c in cycles]
        assert date(2024, 3, 31) in billing_dates

    def test_each_cycle_has_correct_week_range(self):
        """Each weekly cycle should span Mon-Sun."""
        anchor = date(2024, 3, 6)  # Wednesday
        cycles = generate_cycles_for_month(anchor, "weekly", date(2024, 3, 1))
        for cycle in cycles:
            assert cycle.cycle_start.weekday() == 0  # Monday
            assert cycle.cycle_end.weekday() == 6  # Sunday
            assert (cycle.cycle_end - cycle.cycle_start).days == 6

    def test_february_2024_mondays(self):
        """Feb 2024 (leap year): Mondays are Feb 5, 12, 19, 26 → 4 cycles."""
        anchor = date(2024, 1, 1)  # Monday
        cycles = generate_cycles_for_month(anchor, "weekly", date(2024, 2, 1))
        assert len(cycles) == 4
        billing_dates = [c.billing_date for c in cycles]
        assert billing_dates == [
            date(2024, 2, 5),
            date(2024, 2, 12),
            date(2024, 2, 19),
            date(2024, 2, 26),
        ]


class TestGenerateCyclesQuarterly:
    def test_returns_one_cycle(self):
        anchor = date(2024, 1, 15)
        cycles = generate_cycles_for_month(anchor, "quarterly", date(2024, 2, 1))
        assert len(cycles) == 1

    def test_viewing_month_not_billing_month(self):
        """Viewing month is Feb (within Q1) but billing date is Jan 15 → still 1 cycle."""
        anchor = date(2024, 1, 15)  # offset 0 → maps to Q start month
        cycles = generate_cycles_for_month(anchor, "quarterly", date(2024, 2, 10))
        assert len(cycles) == 1
        cycle = cycles[0]
        assert cycle.billing_date == date(2024, 1, 15)
        assert cycle.cycle_start == date(2024, 1, 1)
        assert cycle.cycle_end == date(2024, 3, 31)

    def test_viewing_month_is_billing_month(self):
        """Viewing month IS the billing month."""
        anchor = date(2024, 1, 15)
        cycles = generate_cycles_for_month(anchor, "quarterly", date(2024, 1, 20))
        assert len(cycles) == 1
        assert cycles[0].billing_date == date(2024, 1, 15)

    def test_q4_cycle_range(self):
        anchor = date(2024, 1, 10)
        cycles = generate_cycles_for_month(anchor, "quarterly", date(2024, 11, 5))
        assert cycles[0].cycle_start == date(2024, 10, 1)
        assert cycles[0].cycle_end == date(2024, 12, 31)


class TestGenerateCyclesYearly:
    def test_returns_one_cycle(self):
        anchor = date(2024, 6, 15)
        cycles = generate_cycles_for_month(anchor, "yearly", date(2025, 3, 1))
        assert len(cycles) == 1

    def test_any_viewing_month_returns_correct_year_date(self):
        """Viewing month is August, anchor is March 15 → billing 2024-03-15."""
        anchor = date(2020, 3, 15)
        cycles = generate_cycles_for_month(anchor, "yearly", date(2024, 8, 10))
        assert len(cycles) == 1
        cycle = cycles[0]
        assert cycle.billing_date == date(2024, 3, 15)
        assert cycle.cycle_start == date(2024, 1, 1)
        assert cycle.cycle_end == date(2024, 12, 31)

    def test_leap_year_anchor_in_non_leap_viewing_year(self):
        """Anchor Feb 29, viewing in non-leap year → billing Feb 28."""
        anchor = date(2024, 2, 29)
        cycles = generate_cycles_for_month(anchor, "yearly", date(2025, 5, 1))
        assert cycles[0].billing_date == date(2025, 2, 28)

    def test_viewing_january(self):
        anchor = date(2024, 7, 4)
        cycles = generate_cycles_for_month(anchor, "yearly", date(2025, 1, 1))
        assert cycles[0].billing_date == date(2025, 7, 4)
        assert cycles[0].cycle_start == date(2025, 1, 1)
        assert cycles[0].cycle_end == date(2025, 12, 31)

    def test_viewing_december(self):
        anchor = date(2024, 7, 4)
        cycles = generate_cycles_for_month(anchor, "yearly", date(2025, 12, 15))
        assert cycles[0].billing_date == date(2025, 7, 4)
        assert cycles[0].cycle_start == date(2025, 1, 1)
        assert cycles[0].cycle_end == date(2025, 12, 31)
