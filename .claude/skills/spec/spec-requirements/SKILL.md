---
name: spec-requirements
description: Gather requirements interactively and produce a structured requirements.md with EARS notation user stories
---

# Spec Phase 1: Requirements

Gather feature requirements through an interactive interview and produce a structured `requirements.md` file with user stories and EARS notation acceptance criteria.

## Input

Ask the user for:

1. **Feature name** (snake_case) — e.g., `budget_alerts`, `recurring_import`
2. **Brief intent** — one sentence describing what the feature should do
3. **Scope** — backend-only, frontend-only, or full-stack

Then conduct an **interactive interview** to clarify:
- Who are the actors? (user, admin, system)
- What are the main flows? (happy path, edge cases)
- What are the constraints? (performance, security, data model)
- What are the error scenarios?
- What are the acceptance criteria?

**Do not assume** — ask questions to fill gaps. Use an interactive, conversational approach, especially when details are ambiguous.

## Spec File Location

Create the spec directory and `requirements.md` based on scope:

- **Backend-only** → `backend/docs/specs/<feature>/requirements.md`
- **Frontend-only** → `frontend/docs/specs/<feature>/requirements.md`
- **Full-stack** → create in **both**:
  - `backend/docs/specs/<feature>/requirements.md` — backend-specific requirements
  - `frontend/docs/specs/<feature>/requirements.md` — frontend-specific requirements

## Output Format

Follow the structure in `backend/docs/specs/enhance_unit_tests/requirements.md`:

```markdown
# Requirements: <Feature Title>

## Overview

<1-3 sentences describing the feature and its purpose>

## User Stories

### US-1: <Story title>

**As a** <actor>
**I want to** <action>
**So that** <benefit>

#### Acceptance Criteria

WHEN <condition/event>
THE SYSTEM SHALL <expected behavior>

WHEN <another condition>
THE SYSTEM SHALL <another behavior>

### US-2: <Next story>
...
```

## Rules

- Each user story gets a numbered ID: US-1, US-2, US-3, etc.
- User stories follow **As a / I want to / So that** format
- Acceptance criteria use **EARS notation**: `WHEN [condition] THE SYSTEM SHALL [behavior]`
- Each story should have 2-5 acceptance criteria — enough to be testable, not exhaustive
- Keep requirements at the **what** level, not the **how** — no implementation details
- Group related stories logically
- Include edge cases and error scenarios as separate user stories or acceptance criteria
- The overview section should be understandable by a non-technical stakeholder

## After Writing

- Present the requirements to the user for review
- Ask if any stories are missing or need refinement
- Only finalize once the user confirms the requirements are complete

## Next Step

After requirements are approved, invoke `/spec-design` to create the technical design document.
