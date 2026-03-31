# Account Enhancements — Backend Technical Design

## 1. Model Changes

### Account model (`src/account/models.py`)

Add two new columns:

| Column | Type | Constraints | Default | Purpose |
|--------|------|-------------|---------|---------|
| `is_default` | `Boolean` | NOT NULL | `false` | Marks the tenant's default account |
| `closed_at` | `DateTime(timezone=True)` | Nullable | `None` | Effective closure timestamp |

No new tables are needed. No FK changes required.

---

## 2. Migration

Single Alembic migration adding `is_default` and `closed_at` columns to the `account` table.

- `is_default`: `server_default=false`, non-nullable
- `closed_at`: nullable datetime with timezone

---

## 3. Service Layer (`src/account/service.py` — new file)

All new business logic lives in pure service functions. The router delegates to the service.

### Functions

#### `create_account(data, uow) -> Account`
1. Create the account via `uow.accounts.create()`
2. Check if this is the tenant's only active account (`count_active`)
3. If yes → set `is_default = true`
4. Return account

#### `update_account(account_id, data, uow) -> Account`
1. If `is_default` is being set to `true`:
   - Unset current default (`unset_default`)
   - Set this account as default
2. If `is_default` is being set to `false`:
   - Reject if no other active account exists (400)
3. Pass remaining fields to `uow.accounts.update_by_id()`
4. Return updated account

#### `close_account(account_id, closed_at, uow) -> dict`
1. Fetch the account, validate it's active
2. Count transactions after `closed_at` and recurrent items linked to account (for response)
3. Hard-delete recurrent payments linked to:
   - Transactions of this account dated after `closed_at`
   - Recurrent items linked to this account
4. Hard-delete transactions dated after `closed_at` for this account
5. Hard-delete recurrent items linked to this account
6. Set `status = "closed"`, `closed_at = closed_at`
7. Recalculate balance from remaining transactions
8. If was default → reassign default to oldest active account
9. Return summary of deleted counts

#### `close_account_preview(account_id, closed_at, uow) -> dict`
1. Count transactions after `closed_at` for this account
2. Count recurrent items linked to this account
3. Return `{ transactions_count, recurrent_count }`

#### `delete_account(account_id, mode, target_account_id, uow) -> dict`
1. Fetch the account, validate it exists
2. Ensure it's not the only account (`count_active` >= 2, or if closed, at least 1 other exists)
3. **If mode == "transfer":**
   - Validate `target_account_id` exists, is active, same tenant
   - Bulk-update `account_id` on all transactions → target
   - Bulk-update `account_id` on all recurrent items → target
   - Recalculate target account balance
4. **If mode == "delete":**
   - Hard-delete recurrent payments linked to this account's transactions
   - Hard-delete recurrent payments linked to this account's recurrent items
   - Hard-delete all transactions for this account
   - Hard-delete all recurrent items for this account
5. Hard-delete the account itself
6. If was default → reassign default
7. Return summary

#### `delete_account_preview(account_id, uow) -> dict`
1. Count transactions for this account
2. Count recurrent items for this account
3. Return `{ transactions_count, recurrent_count }`

#### `recalculate_balance(account_id, uow) -> float`
1. `SUM(amount)` of all non-deleted transactions for the account
2. Update account balance
3. Return new balance

#### `reassign_default(current_account_id, uow)`
1. Find oldest active account that isn't the current one
2. If found → set `is_default = true`

---

## 4. Repository Changes

### AccountRepository (`src/account/repositories.py`)

| Method | Purpose |
|--------|---------|
| `count_active() -> int` | Count non-deleted, status="active" accounts for tenant |
| `unset_default() -> None` | Set `is_default = false` on current default |
| `find_default() -> Account \| None` | Find the default account |
| `find_oldest_active(exclude_id) -> Account \| None` | Find oldest active account excluding given ID |

### TransactionRepository (`src/transaction/repositories.py`)

| Method | Purpose |
|--------|---------|
| `sum_by_account(account_id) -> float` | Sum all non-deleted transaction amounts for an account |
| `count_by_account(account_id) -> int` | Count non-deleted transactions for an account |
| `count_by_account_after_date(account_id, after_date) -> int` | Count transactions after a date |
| `bulk_update_account(old_account_id, new_account_id) -> int` | Reassign all transactions to new account |
| `get_ids_by_account(account_id) -> list[int]` | Get transaction IDs for an account (for payment cleanup) |
| `get_ids_by_account_after_date(account_id, after_date) -> list[int]` | Get transaction IDs after a date |

### RecurrentTransactionRepository (`src/recurrent/repositories.py`)

| Method | Purpose |
|--------|---------|
| `count_by_account(account_id) -> int` | Count non-deleted recurrent items for an account |
| `bulk_update_account(old_account_id, new_account_id) -> int` | Reassign recurrent items |
| `get_ids_by_account(account_id) -> list[int]` | Get recurrent IDs for an account |

### RecurrentPaymentRepository (`src/recurrent/repositories.py`)

| Method | Purpose |
|--------|---------|
| `bulk_hard_delete_by_transaction_ids(transaction_ids) -> int` | Hard-delete payments by transaction IDs |
| `bulk_hard_delete_by_recurrent_ids(recurrent_ids) -> int` | Hard-delete payments by recurrent IDs |

---

## 5. Schema Changes (`src/account/schemas.py`)

### Updated Schemas

**AccountCreateIn** — No change (is_default auto-assigned by service)

**AccountUpdateIn** — Add:
```
is_default: Optional[bool] = None
```

**AccountOut** — Add:
```
is_default: bool
closed_at: Optional[UTCDatetime] = None
```

### New Schemas

**AccountCloseIn:**
```
closed_at: date  (required)
```

**AccountClosePreviewOut:**
```
transactions_count: int
recurrent_count: int
```

**AccountDeleteIn:**
```
mode: Literal["transfer", "delete"]  (required)
target_account_id: Optional[int] = None
```

**AccountDeletePreviewOut:**
```
transactions_count: int
recurrent_count: int
```

**AccountCloseOut:**
```
account: AccountOut
deleted_transactions: int
deleted_recurrent: int
```

**AccountDeleteOut:**
```
transferred_transactions: int  (0 if mode=delete)
transferred_recurrent: int     (0 if mode=delete)
deleted_transactions: int      (0 if mode=transfer)
deleted_recurrent: int         (0 if mode=transfer)
```

---

## 6. Router Changes (`src/account/router.py`)

### Modified Endpoints

| Endpoint | Change |
|----------|--------|
| `POST /accounts` | Delegate to `create_account` service (auto-default) |
| `PUT /accounts/{id}` | Delegate to `update_account` service (default toggle) |
| `DELETE /accounts/{id}` | **Remove** — replaced by `POST /accounts/{id}/delete` |

### New Endpoints

| Method | Path | Request | Response | Status |
|--------|------|---------|----------|--------|
| `POST` | `/accounts/{id}/close` | `AccountCloseIn` | `AccountCloseOut` | 200 |
| `GET` | `/accounts/{id}/close-preview` | `?closed_at=YYYY-MM-DD` | `AccountClosePreviewOut` | 200 |
| `POST` | `/accounts/{id}/delete` | `AccountDeleteIn` | `AccountDeleteOut` | 200 |
| `GET` | `/accounts/{id}/delete-preview` | — | `AccountDeletePreviewOut` | 200 |

### Filter Changes (`src/account/dependencies.py`)

Add `is_default` filter:
```
is_default: ClassVar[FilterField] = FilterField(
    field_name="is_default", allowed_operators=["[eq]"]
)
```

---

## 7. Balance Consolidation in Transaction Router

The transaction router (`src/transaction/router.py`) must call `recalculate_balance` after:

| Endpoint | Accounts to recalculate |
|----------|------------------------|
| `POST /transactions` | New transaction's `account_id` |
| `PUT /transactions/{id}` | Old `account_id` + new `account_id` (if changed) |
| `DELETE /transactions/{id}` | Deleted transaction's `account_id` |

Import `recalculate_balance` from `src.account.service` and call it at the end of each endpoint.

---

## 8. Transaction Create Validation

In `src/transaction/router.py` (or a new `src/transaction/service.py`), add validation on `POST /transactions`:
- Fetch the account by `account_id`
- If `account.status == "closed"` → raise 400: "Cannot create transactions for a closed account"

---

## 9. Deletion Order (FK Safety)

All hard-deletes must respect FK RESTRICT constraints. Order:

1. `recurrent_payment` (references both `transaction` and `recurrent_transaction`)
2. `transaction` (references `account`)
3. `recurrent_transaction` (references `account`)
4. `account`

---

## 10. Error Cases

| Scenario | HTTP Status | Message |
|----------|-------------|---------|
| Set `is_default=false` on only active account | 400 | "Cannot unset default: no other active account" |
| Close already-closed account | 400 | "Account is already closed" |
| Delete last remaining account | 400 | "Cannot delete last account" |
| Transfer to non-existent account | 404 | "Target account not found" |
| Transfer to closed account | 400 | "Target account is closed" |
| Transfer to same account | 400 | "Cannot transfer to the same account" |
| Delete mode=transfer without target_account_id | 422 | Pydantic validation |
| Create transaction for closed account | 400 | "Cannot create transactions for a closed account" |
