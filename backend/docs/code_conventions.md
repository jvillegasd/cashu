# Code Conventions

## Data Handling

- **UTC conversion** applied to date/datetime fields in forms
- **JSONB columns** for flexible data storage (documents, metadata)

## Model Conventions

- All models must be soft-deletable unless it is specified
- Document cleanup on model deletion

## Architectural Principles

**"As simple as possible, but not simpler"**

- **KISS + DRY + YAGNI + Occam's Razor**: each new entity must justify its existence
- **Prior-art first**: look for existing solutions first, then write our own
- **Documentation = part of code**: architectural decisions are recorded in code and comments
- **No premature optimization**
- **100% certainty**: evaluate cascading effects before changes

## Code Quality Standards

**All code checks are mandatory - code must be CLEAN!**
No errors. No formatting issues. No compiler warnings.

**Architectural standards:**

- Minimally sufficient patterns (don't overcomplicate)
- Decomposition: break tasks into subtasks
- Cascading effects: evaluate impact of changes

## Coding Standards

### FORBIDDEN:

- **NO `print` print type** in production code - remove before commit!
- **NO hardcoded values** - use constants and configs!
- **NO code duplication** - reuse components and utilities!
- **NO ignoring errors** - handle all exceptions!
- **NO TODOs** in final code

### Mandatory rules:

- Use environment variables for configuration
- Reuse existing components and utilities
- Always handle exceptions explicitly
- **Meaningful names** for variables and functions
- **Early returns** to reduce nesting
- **Error handling** explicit and clear
