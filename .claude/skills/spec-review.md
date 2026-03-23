---
name: spec-review
description: Review implemented code against its spec, fix issues, and iterate until all quality checks pass
---

# Spec Phase 5: Code Review

Review all code produced during execution against the spec and project standards. Fix any issues found and iterate until all quality checks pass.

## Input

Ask the user for:

1. **Feature name** — must match the name used in previous phases (e.g., `budget_alerts`)
2. The skill will locate and read `requirements.md`, `design.md`, and `tasks.md` from the spec directory

## Process

### Step 1: Load Context

- Read all spec files (requirements, design, tasks)
- Identify all files created or modified (from the **Files** sections in `tasks.md`)
- Read each of those files

### Step 2: Review

Check the implementation against these categories:

**Correctness**
- Does the code fulfill every acceptance criterion from `requirements.md`?
- Walk through each `WHEN ... THE SYSTEM SHALL ...` and verify it is implemented
- Are edge cases and error scenarios handled?

**Architecture**
- Does the implementation match `design.md`?
- Are components, data flows, and interactions as designed?
- Were any deviations made? If so, are they justified and documented?

**Conventions**
- Does the code follow project rules (`.claude/rules/code-conventions.md`)?
  - No `print` statements
  - No hardcoded values
  - No code duplication
  - No ignored errors
  - No TODOs
  - Meaningful names, early returns
  - Soft-delete on all models
  - UTC conversion on datetime fields
- Does it follow the established patterns in the codebase?

**Tests**
- Are unit tests present and passing?
- Are integration tests present and passing (backend)?
- Are component tests present (frontend)?
- Do tests cover the acceptance criteria?

**Completeness**
- Were all tasks from `tasks.md` completed?
- Are there any TODO comments left in the code?
- Are all new files properly imported/registered where needed?

### Step 3: Run Quality Checks

Run all applicable checks based on scope:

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

### Step 4: Fix and Iterate

If **any issues are found** (review findings or failing checks):

1. List each issue:
   - **File**: path to the file
   - **Issue**: what's wrong
   - **Fix**: what needs to change
2. Apply all fixes
3. Re-run the quality checks from Step 3
4. **Repeat Steps 2-4 until all checks pass and no issues remain**

Do NOT stop after one round. Keep iterating. The review is only complete when:
- All acceptance criteria are verified
- All quality checks pass (zero errors)
- No convention violations remain
- No TODO comments exist in new code

### Step 5: Summary

When all checks pass, produce a final summary:

```markdown
## Review Summary: <Feature Name>

**Status**: PASSED

### Files Reviewed
- `path/to/file1.py` — OK
- `path/to/file2.tsx` — OK (fixed: removed hardcoded value)

### Quality Checks
- Ruff: PASSED
- Pytest: PASSED (X tests)
- Build: PASSED
- Vitest: PASSED (X tests)
- Cypress: PASSED (X tests)

### Acceptance Criteria Coverage
- US-1: All criteria met
- US-2: All criteria met
- ...

### Issues Fixed During Review
- <description of fix 1>
- <description of fix 2>
- (or "None — code passed on first review")
```

## Rules

- **Be thorough** — check every file, every acceptance criterion
- **Be strict** — enforce all conventions without exception
- **Be iterative** — don't stop until everything passes
- **Be specific** — cite exact file paths and line numbers for issues
- **Fix, don't just report** — this skill fixes issues, not just lists them
