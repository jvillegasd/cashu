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

### `account`

Financial accounts (bank, credit card, investment, loan). Extends `TenantableBase`.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK `tenant.id`, NOT NULL, indexed |
| `name` | String(255) | NOT NULL |
| `type` | String(50) | NOT NULL (cash, credit, investment, loan) |
| `balance` | Numeric(19,4) | NOT NULL, default 0 |
| `currency` | String(3) | NOT NULL, default "USD" |
| `status` | String(20) | NOT NULL, default "active" (active, closed) |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

### `category_group`

Category group container. Extends `TenantableBase`.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK `tenant.id`, NOT NULL, indexed |
| `name` | String(255) | NOT NULL |
| `description` | String(500) | nullable, default "" |
| `treat_as_income` | Boolean | NOT NULL, default false |
| `hidden` | Boolean | NOT NULL, default false |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Relationships: `categories` (Category[], lazy="selectin").

### `category`

Expense or income classification. Extends `TenantableBase`.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK `tenant.id`, NOT NULL, indexed |
| `name` | String(255) | NOT NULL |
| `description` | String(500) | nullable, default "" |
| `treat_as_income` | Boolean | NOT NULL, default false |
| `hidden` | Boolean | NOT NULL, default false |
| `category_group_id` | Integer | FK `category_group.id`, nullable |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Relationships: `category_group` (CategoryGroup, lazy="selectin").

### `transaction`

A single financial movement. Extends `TenantableBase`.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK `tenant.id`, NOT NULL, indexed |
| `date` | Date | NOT NULL, indexed |
| `payee` | String(255) | NOT NULL |
| `amount` | Numeric(19,4) | NOT NULL |
| `currency` | String(3) | NOT NULL, default "USD" |
| `notes` | String(1000) | nullable, default "" |
| `is_income` | Boolean | NOT NULL, default false |
| `account_id` | Integer | FK `account.id`, NOT NULL |
| `category_id` | Integer | FK `category.id`, nullable |
| `recurrent_id` | Integer | FK `recurrent_transaction.id`, nullable |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

Relationships: `account` (Account), `category` (Category), `recurrent` (RecurrentTransaction). All lazy="selectin".

### `recurrent_transaction`

Recurring financial commitments (subscriptions, bills). Extends `TenantableBase`.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK `tenant.id`, NOT NULL, indexed |
| `merchant` | String(255) | NOT NULL |
| `cadence` | String(20) | NOT NULL (weekly, monthly, quarterly, yearly) |
| `next_billing_date` | Date | NOT NULL |
| `expected_amount` | Numeric(19,4) | NOT NULL |
| `currency` | String(3) | NOT NULL, default "USD" |
| `status` | String(20) | NOT NULL, default "active" (active, pending) |
| `category_id` | Integer | FK `category.id`, nullable |
| `account_id` | Integer | FK `account.id`, nullable |
| `description` | String(500) | nullable, default "" |
| `notes` | String(1000) | nullable, default "" |
| `last_day_of_month` | Boolean | NOT NULL, default false |
| `start_month` | Date | nullable |
| `end_month` | Date | nullable |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

### `budget`

Monthly budget allocation per category. Table name: `budget`. Extends `TenantableBase`.

| Column | Type | Constraints |
|---|---|---|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK `tenant.id`, NOT NULL, indexed |
| `month` | Date | NOT NULL |
| `budgeted` | Numeric(19,4) | NOT NULL, default 0 |
| `activity` | Numeric(19,4) | NOT NULL, default 0 |
| `available` | Numeric(19,4) | NOT NULL, default 0 |
| `category_id` | Integer | FK `category.id`, NOT NULL |
| `created_at` | DateTime(tz) | NOT NULL, default `now()` |
| `updated_at` | DateTime(tz) | nullable |
| `deleted_at` | DateTime(tz) | nullable, indexed |

## Entity Relationships

```
Tenant (1) ──< AuthUser (many)
Tenant (1) ──< TenantInvitation (many)
Tenant (1) ──< Account (many)
Tenant (1) ──< CategoryGroup (many)
Tenant (1) ──< Category (many)
Tenant (1) ──< Transaction (many)
Tenant (1) ──< RecurrentTransaction (many)
Tenant (1) ──< Budget (many)

SecurityRole (1) ──< AuthUser (many)
SecurityRole (1) ──< SecurityRolePermission (many)
SecurityPermission (1) ──< SecurityRolePermission (many)

AuthUser (1) ──< AuthRefreshToken (many)

CategoryGroup (1) ──< Category (many)
Account (1) ──< Transaction (many)
Category (1) ──< Transaction (many)
RecurrentTransaction (1) ──< Transaction (many)
Category (1) ──< Budget (many)
```
