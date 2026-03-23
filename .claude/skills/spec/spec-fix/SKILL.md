---
name: spec-fix
description: Fix issues found during review — list, fix, re-check, and iterate until all quality checks pass
---

# Spec: Fix and Iterate

Fix all issues found during code review or quality checks. Iterate until everything passes — do not stop after one round.

This skill can be invoked standalone (after any failing check) or as part of the `/spec-review` flow.

## Input

Ask the user for:

1. **What failed** — a failing test, lint error, review finding, or just "run checks and fix everything"
2. **Scope** — backend, frontend, or both

If no specific failure is given, run all quality checks first to discover issues.

## Process

### Step 1: Discover Issues

Run all applicable quality checks:

**Backend:**
```bash
cd backend && uv run ruff check src/ tests/
cd backend && uv run ruff format --check src/ tests/
cd backend && uv run pytest -v
```

**Frontend:**
```bash
cd frontend && pnpm lint
cd frontend && pnpm build
cd frontend && pnpm test
cd frontend && pnpm cy:component
```

Collect every error, warning, and failure.

### Step 2: List Issues

For each issue found, document:

- **File**: exact path
- **Line**: line number (if applicable)
- **Issue**: what's wrong
- **Fix**: what needs to change

### Step 3: Apply Fixes

Fix every issue from the list. Follow project conventions (`.claude/rules/code-conventions.md`):

- No `print` statements
- No hardcoded values
- No code duplication
- No ignored errors
- No TODOs in final code
- Meaningful names, early returns
- Soft-delete on all models
- UTC conversion on datetime fields

### Step 4: Re-check

Run the same quality checks from Step 1 again.

### Step 5: Iterate

If **any checks still fail**:
- Go back to Step 2
- List the remaining issues
- Fix them
- Re-check
- **Repeat until all checks pass with zero errors**

Do NOT stop after one round. Do NOT skip checks. Do NOT leave known issues unfixed.

### Step 6: Report

When all checks pass, report the final status:

```
## Fix Summary

**Status**: ALL CHECKS PASSING

### Checks Run
- Ruff check: PASSED
- Ruff format: PASSED
- Pytest: PASSED (X tests)
- ESLint: PASSED
- Build: PASSED
- Vitest: PASSED (X tests)
- Cypress: PASSED (X tests)

### Issues Fixed
1. <file> — <what was fixed>
2. <file> — <what was fixed>

### Iterations: N
```

## Rules

- **Never stop with failing checks** — iterate until clean
- **Fix, don't just report** — this skill applies fixes, not just lists them
- **Re-run after every fix round** — don't assume a fix worked without verifying
- **Be specific** — cite exact file paths and line numbers
- **Follow conventions** — every fix must comply with project rules
- **Don't introduce new issues** — verify that fixes don't break other things
