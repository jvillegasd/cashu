---
name: spec-tasks
description: Break a feature design into discrete implementation tasks with descriptions, outcomes, and file lists
---

# Spec Phase 3: Implementation Planning

Break the technical design into discrete, trackable implementation tasks and produce a `tasks.md` file. This phase reads both the requirements and design from previous phases.

## Input

Ask the user for:

1. **Feature name** — must match the name used in previous phases (e.g., `budget_alerts`)
2. The skill will locate and read both `requirements.md` and `design.md` from the spec directory

## Process

1. **Read requirements and design** — understand what needs to be built and how
2. **Identify discrete units of work** — each task should be independently completable
3. **Order by dependency** — tasks that others depend on come first
4. **Always end with verification** — final task runs tests, lint, and build

## Spec File Location

Create `tasks.md` in the same directory as the other spec files:

- `backend/docs/specs/<feature>/tasks.md`
- `frontend/docs/specs/<feature>/tasks.md`
- Or both, for full-stack features

## Output Format

Follow the structure in `backend/docs/specs/enhance_unit_tests/tasks.md`:

```markdown
# Tasks: <Feature Title>

## Task 1: <Imperative title>

**Description:** <What needs to be done — clear enough that another developer could execute it>

**Outcome:** <What should be true when this task is complete>

**Files:** <Comma-separated list of files to create or modify>

## Task 2: <Next task>

**Description:** ...

**Outcome:** ...

**Files:** ...

## Task N: Verify all tests pass

**Description:** Run the full test suite and linter to confirm no regressions.

**Outcome:** All tests pass. No lint errors. Build succeeds.

**Files:** (none — verification only)
```

## Rules

- Number tasks sequentially: Task 1, Task 2, Task 3, etc.
- Each task has exactly three sections: **Description**, **Outcome**, **Files**
- Tasks should be **small enough to complete in one focused session** — if a task feels too large, split it
- Tasks should be **ordered by dependency** — a task should not reference files or concepts from a later task
- Each task title is **imperative** — "Add X", "Create Y", "Wire Z" (not "Adding X" or "X was added")
- The **Files** section lists every file that will be created or modified (helps track scope)
- The **final task** must always be verification:
  - Backend: `cd backend && uv run ruff check src/ && uv run pytest -v`
  - Frontend: `cd frontend && pnpm lint && pnpm build && pnpm test`
  - Both: run all of the above
- For full-stack features, consider grouping tasks by app (backend tasks first, then frontend, then wiring)
- Reference the existing skills when tasks align:
  - Backend module → reference `/create-backend-module` skill pattern
  - Frontend module → reference `/create-frontend-module` skill pattern
  - Wiring → reference `/wire-frontend-backend` skill pattern

## After Writing

- Present the task list to the user for review
- Ask if any tasks are missing, too large, or in the wrong order
- Only finalize once the user confirms the plan

## Next Step

After tasks are approved, invoke `/spec-execute` to implement the tasks one by one.
