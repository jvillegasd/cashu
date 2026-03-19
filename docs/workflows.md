# Workflows

## Core Working Principles

1. For maximum efficiency, whenever you need to perform multiple independent operations, invoke all relevant tools simultaneously and in parallel.
2. Before you finish, please verify your solution
3. Do what has been asked; nothing more, nothing less
4. NEVER create files unless they're absolutely necessary for achieving your goal
5. ALWAYS prefer editing an existing file to creating a new one
6. NEVER proactively create documentation files (\*.md) or README files. Only create documentation files if explicitly requested by the User or they are documentation or specification files.

## Problem Solving

When stuck or confused:

1. **Stop** - Don't overcomplicate the solution
2. **Step back** - Re-read requirements and specifications in `./specs`
3. **Simplify** - Simple solution is usually better
4. **Ask** - "I see two approaches: [A] vs [B]. Which aligns better with project standards?"

Your ideas for improvement are welcome - ask!

## Feature Development

**Always**: Confirm proposed changes with user. Ask questions to fill gaps in understanding in an interactive interview way, specially when designing or planning.

User provides an intent with the feature details and you need to refine it by applying the following steps:

1. Requirements Phase: Define user stories and acceptance criteria in structured EARS notation.
2. Design Phase: Document the technical architecture, sequence diagrams, and implementation considerations
3. Implementation Planning: Break down the work into discrete, trackable tasks with clear descriptions and outcomes
4. Writing Phase: Create detailed documentation and specifications for the feature.
    4.1. Create a new folder in `docs/specs/<feature_name>`
    4.2. Create `requirements.md`. It captures user stories and acceptance criteria in structured EARS notation.
    4.3. Create `design.md`. It documents the technical architecture, sequence diagrams, and implementation considerations.
    4.4. Create `tasks.md`. Provides a detailed implementation plan with discrete, trackable tasks.
4. Execution Phase: Track progress as tasks are completed, with the ability to update and refine the spec as needed

### Requirements

The `requirements.md` file is written in the form of user stories with acceptance criteria in EARS notation. The way you wish your PM would give you requirements!

EARS (Easy Approach to Requirements Syntax) notation provides a structured format for writing clear, testable requirements. In a spec's `requirements.md` file, each requirement follows this pattern:

WHEN [condition/event]
THE SYSTEM SHALL [expected behavior]

For example:

WHEN a user submits a form with invalid data
THE SYSTEM SHALL display validation errors next to the relevant fields

### Design

The `design.md` file is where you document technical architecture, sequence diagrams, and implementation considerations. It's a great place to capture the big picture of how the system will work, including the components and their interactions. DO NOT include any implementation details or code snippets.

### Implementation plan

The `tasks.md` file is where you provide a detailed implementation plan with discrete, trackable tasks and sub-tasks. Each task is clearly defined, with a clear description, expected outcome, and any necessary resources or dependencies.
