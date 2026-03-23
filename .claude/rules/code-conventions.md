All code in this project must follow these rules:

- **Soft-delete all models** unless explicitly specified otherwise
- **UTC conversion** on all date/datetime fields
- **No `print` statements** in production code — remove before commit
- **No hardcoded values** — use constants and configs
- **No code duplication** — reuse components and utilities
- **No ignoring errors** — handle all exceptions explicitly
- **No TODOs** in final code
- **Meaningful names** for variables and functions
- **Early returns** to reduce nesting
- **KISS + DRY + YAGNI**: each new entity must justify its existence
- **Prior-art first**: look for existing solutions before writing new ones
- **Evaluate cascading effects** before making changes
- **All code checks must pass** — no errors, no formatting issues, no warnings
