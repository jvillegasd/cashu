# Database Schema

## Conventions

- **Primary keys**: `BigInteger` with `Identity()` (auto-increment) on all tables.
- **Timestamps**: All tables include `created_at` (server default `now()`), `updated_at` (set on update), and `deleted_at` (soft delete).
- **Soft delete**: Records are never physically deleted. `deleted_at` is set to the current timestamp. The `is_deleted` property and `soft_delete()`/`restore()` methods are provided by the `Base` class.
- **Tenant isolation**: Models extending `TenantableBase` have a `tenant_id` FK to `tenant.id` (NOT NULL, indexed).
- **Naming convention**: Indexes use `{column}_idx`, unique constraints use `{table}_{column}_key`, foreign keys use `{table}_{col}_{ref_table}_fkey`, primary keys use `{table}_pkey`.

## Tables

### `tenant`

Core multi-tenancy table. Each tenant represents a company.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK, auto-increment |
| `name` | String | NOT NULL, UNIQUE |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

### `tenant_invitation`

Invitations for users to join a tenant. Extends `TenantableBase`.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK `tenant.id`, NOT NULL, indexed |
| `email` | String | NOT NULL, indexed |
| `token` | String | NOT NULL, UNIQUE, indexed |
| `accepted_at` | DateTime | nullable |
| `is_used` | Boolean | NOT NULL, default `False` |
| `expires_at` | DateTime | NOT NULL, default `now() + 7 days` |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Properties: `is_accepted`, `is_expired`. Method: `accept()` sets `accepted_at` and `is_used=True`.

### `auth_user`

Application users. A user may belong to a tenant (or be a superuser with no tenant).

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `fullname` | String | NOT NULL |
| `email` | String | NOT NULL, UNIQUE |
| `password` | LargeBinary | NOT NULL (bcrypt hash) |
| `role_id` | Integer | FK `security_role.id`, ON DELETE SET NULL |
| `tenant_id` | BigInteger | FK `tenant.id`, ON DELETE SET NULL, nullable, indexed |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Relationships: `role` (SecurityRole), `tenant` (Tenant), `refresh_tokens` (AuthRefreshToken[]).

### `auth_refresh_token`

Stores active refresh tokens for user sessions.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `uuid` | UUID (postgres) | PK |
| `user_id` | Integer | FK `auth_user.id`, ON DELETE CASCADE, NOT NULL |
| `refresh_token` | String | NOT NULL (random 64-char alphanum) |
| `expires_at` | DateTime | NOT NULL |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Relationships: `user` (AuthUser).

### `security_role`

RBAC roles assigned to users.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `name` | String | NOT NULL, UNIQUE |
| `detailed_name` | String | NOT NULL |
| `description` | String | nullable |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Seeded roles: `user` (default), `tenant_owner`.

Relationships: `users` (AuthUser[]), `permissions` (SecurityRolePermission[]).

### `security_permission`

Named permissions used in RBAC checks.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `name` | String | NOT NULL, UNIQUE |
| `description` | String | nullable |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Relationships: `role_permissions` (SecurityRolePermission[]).

### `security_role_permission`

Join table linking roles to permissions.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `role_id` | Integer | FK `security_role.id`, ON DELETE CASCADE, NOT NULL |
| `permission_id` | Integer | FK `security_permission.id`, ON DELETE CASCADE, NOT NULL |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Relationships: `role` (SecurityRole), `permission` (SecurityPermission).

## Entity Relationships

```
Tenant (1) ──< AuthUser (many)
Tenant (1) ──< TenantInvitation (many)

SecurityRole (1) ──< AuthUser (many)
SecurityRole (1) ──< SecurityRolePermission (many)
SecurityPermission (1) ──< SecurityRolePermission (many)

AuthUser (1) ──< AuthRefreshToken (many)
```
