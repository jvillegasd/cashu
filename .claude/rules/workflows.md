# Workflow Principles

## Core Working Principles

1. For maximum efficiency, whenever you need to perform multiple independent operations, invoke all relevant tools simultaneously and in parallel.
2. Before you finish, please verify your solution
3. Do what has been asked; nothing more, nothing less
4. NEVER create files unless they're absolutely necessary for achieving your goal
5. ALWAYS prefer editing an existing file to creating a new one
6. NEVER proactively create documentation files (*.md) or README files. Only create documentation files if explicitly requested by the User or they are documentation or specification files.

## Problem Solving

When stuck or confused:

1. **Stop** - Don't overcomplicate the solution
2. **Step back** - Re-read requirements and specifications in `./specs`
3. **Simplify** - Simple solution is usually better
4. **Ask** - "I see two approaches: [A] vs [B]. Which aligns better with project standards?"

Your ideas for improvement are welcome - ask!

## Feature Development

**Always**: Confirm proposed changes with user. Ask questions to fill gaps in understanding in an interactive interview way, specially when designing or planning.

Features follow a spec-driven process using these skills in sequence:

1. `/spec-requirements` — Define user stories and acceptance criteria (EARS notation)
2. `/spec-design` — Document technical architecture (no code)
3. `/spec-tasks` — Break into discrete, trackable implementation tasks
4. `/spec-execute` — Implement tasks one by one with incremental verification
5. `/spec-review` — Review code against spec, identify issues
6. `/spec-fix` — Fix issues and iterate until all quality checks pass (also usable standalone)

Spec files are stored in `docs/specs/<feature_name>/` within the relevant app:
- Backend-only → `backend/docs/specs/<feature>/`
- Frontend-only → `frontend/docs/specs/<feature>/`
- Full-stack → both directories, split by app
