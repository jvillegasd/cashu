---
name: spec-design
description: Design the technical architecture for a feature based on its requirements, producing a design.md
---

# Spec Phase 2: Design

Design the technical architecture for a feature and produce a `design.md` document. This phase reads the requirements from Phase 1 and translates them into an architectural plan.

## Input

Ask the user for:

1. **Feature name** — must match the name used in `/spec-requirements` (e.g., `budget_alerts`)
2. The skill will locate and read the `requirements.md` from the appropriate `docs/specs/<feature>/` directory

## Process

1. **Read the requirements** — load `requirements.md` from the spec directory
2. **Explore the codebase** — understand existing patterns, models, services, and architecture that relate to this feature. Use Explore agents for thorough codebase analysis.
3. **Identify key decisions** — what components are needed, how they interact, what patterns to follow
4. **Ask the user** about key architectural decisions before writing (e.g., "Should this be a new domain module or extend an existing one?")
5. **Write the design document**

## Spec File Location

Create `design.md` in the same directory as `requirements.md`:

- `backend/docs/specs/<feature>/design.md`
- `frontend/docs/specs/<feature>/design.md`
- Or both, for full-stack features

## Output Format

Follow the structure in `backend/docs/specs/enhance_unit_tests/design.md`:

```markdown
# Design: <Feature Title>

## Architecture Overview

<High-level description of the approach and how it fits into the existing system>

## <Component/Layer Name>

<Description of this component, its responsibilities, and how it interacts with others>

## <Data Flow / Sequence>

<Describe the flow of data through the system, using text diagrams or ASCII art>

```
Step 1 → Step 2 → Step 3
```

## <Strategy / Pattern Name>

<Explain the chosen pattern and why>

| Concept | Detail |
|---|---|
| ... | ... |

## Directory Structure

```
<Show new/modified directory structure>
```
```

## Rules

- **NO code snippets** — this is a design document, not implementation
- **NO implementation details** — describe what, not how
- Document the **big picture**: components, interactions, data flow
- Include diagrams where helpful (ASCII, text-based flow diagrams)
- Reference existing patterns in the codebase (e.g., "follows the account module pattern")
- Explain **why** decisions were made, not just what they are
- Include: architecture overview, component responsibilities, data strategy, directory structure
- If the design affects multiple domains or services, show the interaction between them

## After Writing

- Present the design to the user for review
- Highlight any trade-offs or alternative approaches considered
- Only finalize once the user confirms the design is acceptable

## Next Step

After design is approved, invoke `/spec-tasks` to break the design into implementation tasks.
