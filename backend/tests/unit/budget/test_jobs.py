"""Unit tests for the daily budget materialization job — fan-out, semaphore,
per-tenant error isolation."""

import asyncio
import logging
from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest

# Sentinel right-edge used by the patched ``materialization_window_right_edge``
# in unit tests. The skip-already-current test gives a single budget a
# matching ``last_extended_through`` to exercise the early-return branch.
RIGHT_EDGE_SENTINEL = date(2099, 12, 31)


class _ConcurrencyTracker:
    """Records the high-water mark of concurrently running workers."""

    def __init__(self) -> None:
        self.in_flight = 0
        self.max_in_flight = 0

    async def hit(self, *, delay: float = 0.02) -> None:
        self.in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            await asyncio.sleep(delay)
        finally:
            self.in_flight -= 1


class _StreamResult:
    """Stand-in for an SQLAlchemy ``AsyncResult`` whose ``partitions()`` is
    an async generator yielding row chunks of ``size``."""

    def __init__(self, rows: list[tuple[int, int]], size: int) -> None:
        self._rows = rows
        self._size = size
        self.partition_count = 0

    async def partitions(self):
        for i in range(0, len(self._rows), self._size):
            self.partition_count += 1
            yield self._rows[i : i + self._size]


def _outer_uow_cm(rows: list[tuple[int, int]], partition_size: int) -> tuple:
    """Async-context-manager mock for the outer (no-tenant) UoW. Returns the
    context-manager and the underlying ``_StreamResult`` so tests can assert
    on partition iteration."""
    cm = MagicMock()
    uow = MagicMock()
    stream_result = _StreamResult(rows, partition_size)
    uow.session = MagicMock()
    uow.session.stream = AsyncMock(return_value=stream_result)
    cm.__aenter__ = AsyncMock(return_value=uow)
    cm.__aexit__ = AsyncMock(return_value=None)
    return cm, stream_result


def _tenant_uow_cm(get_by_id_side_effect):
    cm = MagicMock()
    uow = MagicMock()
    uow.budgets = MagicMock()
    uow.budgets.get_by_id = AsyncMock(side_effect=get_by_id_side_effect)
    uow.session = MagicMock()
    uow.session.flush = AsyncMock(return_value=None)
    cm.__aenter__ = AsyncMock(return_value=uow)
    cm.__aexit__ = AsyncMock(return_value=None)
    return cm


@pytest.fixture
def patch_jobs(monkeypatch):
    """Patch ``UnitOfWork`` and ``materialize_window`` inside src.budget.jobs.

    Returns a setup callable that itself returns the ``_StreamResult`` so the
    test can assert on partition iteration."""
    import src.budget.jobs as jobs

    def _setup(
        rows: list[tuple[int, int]],
        materialize_side_effect,
        get_by_id_side_effect=None,
        partition_size: int = jobs.PARTITION_SIZE,
    ) -> _StreamResult:
        if get_by_id_side_effect is None:

            def get_by_id_side_effect(budget_id: int):  # noqa: E306
                marker = MagicMock()
                marker.id = budget_id
                marker.last_extended_through = None
                return marker

        outer_cm, stream_result = _outer_uow_cm(rows, partition_size)

        def uow_factory(*_args, **kwargs):
            if kwargs.get("tenant_id") is None:
                return outer_cm
            return _tenant_uow_cm(get_by_id_side_effect)

        monkeypatch.setattr(jobs, "UnitOfWork", uow_factory)
        monkeypatch.setattr(jobs, "materialize_window_sql", materialize_side_effect)
        monkeypatch.setattr(
            jobs,
            "materialization_window_right_edge",
            lambda _today, _budget: RIGHT_EDGE_SENTINEL,
        )
        return stream_result

    return _setup


async def test_run_daily_caps_concurrency(monkeypatch, patch_jobs):
    """Active budgets are processed at most CONCURRENCY at a time."""
    monkeypatch.setattr(
        "src.budget.jobs.settings.BUDGET_MATERIALIZATION_CONCURRENCY", 3
    )
    tracker = _ConcurrencyTracker()

    async def materialize(_uow, _budget, _today):
        await tracker.hit()

    rows = [(i, i * 100) for i in range(1, 11)]
    patch_jobs(rows, materialize)

    from src.budget.jobs import run_daily_budget_materialization

    await run_daily_budget_materialization()

    assert tracker.max_in_flight == 3


async def test_run_daily_isolates_per_tenant_failures(monkeypatch, patch_jobs, caplog):
    """A single tenant's failure is logged and does not abort the rest."""
    monkeypatch.setattr(
        "src.budget.jobs.settings.BUDGET_MATERIALIZATION_CONCURRENCY", 5
    )
    completed: list[int] = []

    async def materialize(_uow, budget, _today):
        completed.append(budget.id)

    def get_by_id(budget_id: int):
        if budget_id == 2:
            raise RuntimeError("tenant 2 boom")
        marker = MagicMock()
        marker.id = budget_id
        marker.last_extended_through = None
        return marker

    rows = [(1, 100), (2, 200), (3, 300), (4, 400)]
    patch_jobs(rows, materialize, get_by_id_side_effect=get_by_id)

    caplog.set_level(logging.ERROR, logger="src.budget.jobs")
    from src.budget.jobs import run_daily_budget_materialization

    await run_daily_budget_materialization()

    assert sorted(completed) == [1, 3, 4]

    error_records = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(error_records) == 1
    message = error_records[0].getMessage()
    assert "budget_id=2" in message
    assert "tenant_id=200" in message


async def test_run_daily_no_budgets_is_a_noop(monkeypatch, patch_jobs):
    """An empty budget set returns cleanly without invoking workers."""
    monkeypatch.setattr(
        "src.budget.jobs.settings.BUDGET_MATERIALIZATION_CONCURRENCY", 5
    )

    async def materialize(*_args):
        raise AssertionError("materialize_window should not be called")

    patch_jobs([], materialize)

    from src.budget.jobs import run_daily_budget_materialization

    await run_daily_budget_materialization()


async def test_run_daily_iterates_partitions(monkeypatch, patch_jobs):
    """All tenants across N partitions are processed exactly once."""
    monkeypatch.setattr(
        "src.budget.jobs.settings.BUDGET_MATERIALIZATION_CONCURRENCY", 5
    )
    completed: list[int] = []

    async def materialize(_uow, budget, _today):
        completed.append(budget.id)

    rows = [(i, i * 100) for i in range(1, 1201)]  # 1200 tenants
    stream = patch_jobs(rows, materialize, partition_size=100)

    from src.budget.jobs import run_daily_budget_materialization

    await run_daily_budget_materialization()

    assert len(completed) == 1200
    assert sorted(completed) == [i for i in range(1, 1201)]
    assert stream.partition_count == 12


async def test_run_daily_skips_already_current_tenants(monkeypatch, patch_jobs):
    """Budgets whose ``last_extended_through`` covers the right edge are
    skipped; eligible budgets run materialize_window and get stamped."""
    monkeypatch.setattr(
        "src.budget.jobs.settings.BUDGET_MATERIALIZATION_CONCURRENCY", 5
    )

    completed: list[int] = []
    stamped: dict[int, date] = {}

    async def materialize(_uow, budget, _today):
        completed.append(budget.id)

    budgets: dict[int, MagicMock] = {}

    def get_by_id(budget_id: int):
        marker = MagicMock()
        marker.id = budget_id
        # Tenant 2 is already current; the other two are stale.
        marker.last_extended_through = RIGHT_EDGE_SENTINEL if budget_id == 2 else None
        budgets[budget_id] = marker
        return marker

    rows = [(1, 100), (2, 200), (3, 300)]
    patch_jobs(rows, materialize, get_by_id_side_effect=get_by_id)

    from src.budget.jobs import run_daily_budget_materialization

    await run_daily_budget_materialization()

    # The already-current tenant short-circuits before materialize_window.
    assert sorted(completed) == [1, 3]

    # And the eligible tenants are stamped with the right edge for next run.
    for stale_id in (1, 3):
        stamped[stale_id] = budgets[stale_id].last_extended_through
    assert stamped == {1: RIGHT_EDGE_SENTINEL, 3: RIGHT_EDGE_SENTINEL}
    # The current one stays at the same value (no overwrite).
    assert budgets[2].last_extended_through == RIGHT_EDGE_SENTINEL
