# Claude.md

Generic multi-tenant Python 3.12 + FastAPI template. Provides authentication (JWT + refresh tokens), RBAC, tenant isolation, repository pattern, and Unit of Work for managing database transactions.

## Key Project Features

- Multi-tenant architecture with automatic tenant isolation
- JWT authentication with refresh token rotation
- Role-based access control (RBAC)
- Repository pattern with generic CRUD operations
- Unit of Work for transaction management
- Django-inspired filtering system
- Pagination support
- Manage tenants and tenant invitations

## Documentation

Detailed docs in `docs/`:
- `building_the_project.md` - Dev setup, Docker, dependencies, tech stack, env vars
- `running_tests.md` - Test commands and conventions
- `database_schema.md` - Models and relationships
- `service_architecture.md` - Architecture patterns, middleware, auth, filtering, pagination
- `code_conventions.md` - Patterns and conventions
- `workflows.md` - Feature development process
- `specs/` - Feature specifications and requirements
