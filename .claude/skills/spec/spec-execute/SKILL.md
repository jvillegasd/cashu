---
name: spec-execute
description: Execute an implementation plan task by task, tracking progress and verifying each step
---

# Spec Phase 4: Execution

Execute the implementation plan from `tasks.md` by working through each task in order. Track progress, verify each step, and update specs if needed.

## Input

Ask the user for:

1. **Feature name** — must match the name used in previous phases (e.g., `budget_alerts`)
2. The skill will locate and read `requirements.md`, `design.md`, and `tasks.md` from the spec directory

## Process

1. **Read all three spec files** — requirements, design, and tasks
2. **Create a TaskCreate item** for each task from `tasks.md`
3. **Execute tasks in order**:
   - Mark the task as `in_progress` before starting
   - Implement the changes described in the task
   - Verify the task works (run relevant tests if applicable)
   - Mark the task as `completed`
   - Move to the next task
4. **If a task reveals a needed spec change** — update the spec files before continuing. This is expected and acceptable.
5. **Final verification** — after all tasks are complete, run the full verification suite

## Execution Rules

- **One task at a time** — complete and verify before moving on
- **Follow the design** — implement what was designed, not something different
- **Follow project conventions** — use existing patterns, utilities, and components (see `.claude/rules/`)
- **Use existing skills** when tasks align:
  - Backend module creation → follow `/create-backend-module` patterns
  - Frontend module creation → follow `/create-frontend-module` patterns
  - API wiring → follow `/wire-frontend-backend` patterns
- **Verify incrementally** — don't wait until the end to test. Run relevant checks after each task:
  - After backend changes: `cd backend && uv run pytest tests/unit/<domain>/ -v`
  - After frontend changes: `cd frontend && pnpm build`
  - After test changes: run those specific tests
- **Don't skip the verification task** — the final task in every plan is verification

## Final Verification

After all tasks are complete, run the full suite based on scope:

**Backend:**
```bash
cd backend && uv run ruff check src/ && uv run ruff format --check src/ && uv run pytest -v
```

**Frontend:**
```bash
cd frontend && pnpm lint && pnpm build && pnpm test && pnpm cy:component
```

**Full-stack:** run both.

## Spec Updates During Execution

If implementation reveals that the spec needs updating (e.g., a missing requirement, a design change), update the spec files before continuing:

- Add new acceptance criteria to `requirements.md` if a new edge case is discovered
- Update `design.md` if the architecture changes
- Add/modify tasks in `tasks.md` if work scope changes

This keeps the spec as a living, accurate record of what was built and why.

## Next Step

After execution is complete and verification passes, invoke `/spec-review` for a final quality review.
