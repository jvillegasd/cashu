# Period-Boundary Validation on Budget Writes

## Problem

`BudgetCreateIn` (`backend/src/budget_allocation/schemas.py`) accepts
any `date` for `month`:

```python
class BudgetCreateIn(Schema):
    month: date
    budgeted: float = 0
    category_id: int
```

The storage layer treats `month` as the `period_start` boundary. The
summary read looks up budgets with `budget.month == p_start`, where
`p_start` comes from the user's budget period config (monthly
calendar start, custom interval anchor, days-window offset, etc.).
If a client POSTs a `month` that does not align with the user's
period grid — e.g. `2026-02-15` under monthly, or `2026-02-10` under
a quarterly config anchored at `2026-01-01` — the row is written
but invisible. It cannot be read back by summary, it cannot be
invalidated by transaction writes, and it clutters the copy-source
list.

## Constraints

- Project rule (`.claude/rules/code-conventions.md`): all
  request-body validation lives in Pydantic schemas, never in
  routers or services.
- User-specific period config (`user_setting.budget_period_type`,
  `budget_period_anchor`, `budget_period_interval`) determines what
  a valid `month` is. The schema alone cannot know this.

## Options

### Option A — Schema validator with Pydantic context

Use `model_validator(mode='after')` with context, populated by a
FastAPI dependency that wraps parsing. Sketch:

```python
async def parsed_budget_create(
    payload: BudgetCreatePayload,
    uow: TenantableUnitOfWorkDependency,
    user: UserOut = Depends(verified_user),
) -> BudgetCreateIn:
    period_type, anchor, interval = await get_user_period_config(uow, user.id)
    return BudgetCreateIn.model_validate(
        payload.model_dump(),
        context={"period_type": period_type, "anchor": anchor, "interval": interval},
    )
```

```python
class BudgetCreateIn(Schema):
    month: date
    budgeted: float = 0
    category_id: int

    @model_validator(mode="after")
    def month_must_match_period_boundary(self, info):
        ctx = info.context or {}
        snapped, _ = get_period_boundaries(
            self.month, ctx["period_type"], ctx["anchor"], ctx["interval"]
        )
        if snapped != self.month:
            raise ValueError(
                f"month {self.month.isoformat()} does not match the user's "
                f"period boundary (expected {snapped.isoformat()})."
            )
        return self
```

Pros:
- Keeps validation in the schema.
- Raises a 422 with a Pydantic-style detail.

Cons:
- Requires changing the router signature for `POST /budgets` (and
  every write endpoint that takes a `month`).
- Introduces a DB read during request parsing; a misconfigured user
  setting propagates as a 422 rather than a 500.

### Option B — Add a snap-to-boundary normalizer instead of hard-failing

If the user sends `2026-02-15`, silently snap to the period boundary
before persisting. Same plumbing as Option A, but replaces the
`raise ValueError` with `self.month = snapped`.

Pros:
- No client-facing breakage; older frontends keep working.

Cons:
- Silent correction hides bugs. A frontend that sent the wrong
  month would never learn.
- Ambiguous when the request straddles two periods (edge case for
  custom anchors).

### Option C — Enforce at the endpoint layer via a FastAPI dependency

Accept `BudgetCreateIn` as-is and use a separate `Depends(...)` that
raises `HTTPException(422)` if `month` is off-boundary. Not a
schema validator.

Pros:
- Zero Pydantic plumbing changes.

Cons:
- Violates the project rule that validation lives in schemas.

## Recommendation

Option A with a shared helper, applied to:
- `BudgetCreateIn` (`POST /budgets`)
- `BudgetCopyIn.source_month` and `BudgetCopyIn.target_month`
  (`POST /budgets/copy`)
- `BudgetMoveIn.month` (`POST /budgets/move`)
- `DELETE /budgets/clear` query param (use a typed wrapper)
- `GET /budgets/summary` query param (idempotent — snapping is
  arguably sufficient here, but worth consistency)

The user's period config is already fetched by every write
endpoint (for carryover invalidation), so adding it to request
parsing is one extra trip at worst.

## Implementation Outline

1. Add a `@validate_period_boundary` helper in
   `backend/src/budget_allocation/schemas.py` that reads
   `info.context`.
2. Apply to `month` fields across the four schemas above.
3. Add a FastAPI dependency `parsed_budget_create` (and siblings)
   that wraps `Body(...)` and injects the period-config context.
4. Swap the route signatures to depend on the parsed schema instead
   of raw `BudgetCreateIn`.
5. Tests:
   - 422 when POST /budgets sends a non-boundary `month`.
   - 201 when the boundary matches.
   - Quarterly-anchor scenario where `month == anchor + 3 months`
     is valid but `month == anchor + 1 month` is not.

## Open Questions

1. Do we also want a migration that audits existing off-boundary
   rows and flags them? (Deferred.)
2. Should the error payload include the expected boundary, so the
   frontend can auto-correct the submission? Probably yes.
3. How does this interact with finding #4 (per-user period config
   vs tenant-scoped carryover snapshots)? Once #4 is resolved, the
   config source here may change.

## Out of Scope

- Correcting historically mis-written rows.
- Changing the on-disk type of `budget.month` from plain `DATE` to
  a domain-specific type.
