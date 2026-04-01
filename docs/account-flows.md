# Account Flows — Detailed Reference

## Data Model

| Field | Type | Description |
|-------|------|-------------|
| `id` | BigInteger | PK |
| `tenant_id` | Integer | FK to tenant, auto-injected |
| `name` | String(255) | Account name |
| `type` | String(50) | `cash`, `credit`, `investment`, `loan` |
| `balance` | Numeric(19,4) | Computed from transactions; manual override allowed |
| `currency` | String(3) | ISO currency code |
| `status` | String(20) | `active` or `closed` |
| `is_default` | Boolean | One per tenant, auto-assigned on first account |
| `closed_at` | DateTime(tz) | Nullable; set when account is closed |
| `created_at` | DateTime(tz) | Auto-set |
| `updated_at` | DateTime(tz) | Auto-updated |
| `deleted_at` | DateTime(tz) | Soft-delete marker (not used — accounts are hard-deleted) |

---

## Flow 1: Create Account

### Trigger
User clicks "Add Account" button, fills form (name, type, balance, currency), clicks "Save Account".

### Backend (`POST /accounts`)
1. Create account with provided fields via `uow.accounts.create()`
2. Count active accounts for the tenant (`count_active()`)
3. If this is the **only active account** (count == 1) → set `is_default = true`
4. Return created account

### Frontend
- Account sheet form: name, type, balance, currency
- Status defaults to `active`, not editable on create
- No default toggle on create (auto-assigned by backend)
- On success: toast "Account Created", cache invalidated, sheet closes

### Rules
- First account for a tenant is always default
- Balance is the initial balance set by user (not computed until first transaction)

---

## Flow 2: Update Account

### Trigger
User clicks an account row in the table, edits fields in the sheet, clicks "Update Account".

### Backend (`PUT /accounts/{id}`)
1. Parse update payload (any combination of: name, type, balance, currency, is_default)
2. **If `is_default = true`**:
   - Unset current default account for the tenant (`unset_default()`)
   - Then apply the update (sets this one as default)
3. **If `is_default = false`**:
   - Check if this account is currently the default
   - If yes, check if another active account exists
   - If no other active account → reject with 400 "Cannot unset default: no other active account"
4. Apply all fields via `uow.accounts.update_by_id()`
5. Return updated account

### Frontend
- Edit sheet shows: name, type, balance, currency, **default toggle** (active accounts only), **account status section**
- Default toggle: switch component, sends `is_default: true/false`
- Balance field: user can still manually override the computed balance
- On success: toast "Account Updated", cache invalidated, sheet closes

### Rules
- Only one default per tenant at any time
- Cannot unset default if no other active account exists
- Closed accounts don't show the default toggle

---

## Flow 3: Default Account

### Auto-assignment
- **On create**: First account becomes default automatically
- **On close**: If closed account was default → oldest active account becomes default
- **On delete**: If deleted account was default → oldest active account becomes default

### Manual toggle
- User toggles "Default Account" switch in the edit sheet
- Setting ON: unsets previous default, sets this one
- Setting OFF: only allowed if another active account exists

### Frontend usage
- Star icon (filled, gold) appears next to the default account name in the table
- Add Transaction form pre-selects the default account in the account dropdown
- Update Transaction form does NOT change selection (keeps current)

---

## Flow 4: Balance Consolidation

### Trigger
Any transaction create, update, or delete.

### Backend (in `src/transaction/router.py`)
- **`POST /transactions`**: After creating the transaction, call `recalculate_balance(data.account_id)`
- **`PUT /transactions/{id}`**: After updating, call `recalculate_balance(transaction.account_id)`. If account changed, also recalculate the old account: `recalculate_balance(old_account_id)`
- **`DELETE /transactions/{id}`**: After soft-deleting, call `recalculate_balance(account_id)`

### `recalculate_balance(account_id, uow)`
1. `SUM(amount)` of all non-deleted transactions for the account (`sum_by_account()`)
2. Update account balance to that sum
3. Return new balance

### Frontend
- Transaction mutations (create/update/delete) invalidate both `["transactions"]` and `["accounts"]` query keys
- Account balance in the table refreshes automatically after any transaction change

### Rules
- Balance is always the sum of all non-deleted transactions for the account
- User can still manually override via `PUT /accounts/{id}` with a `balance` field
- Manual override will be overwritten on the next transaction change

---

## Flow 5: Close Account

### Trigger
User clicks an account row → edit sheet → "Close Account" button → Close Account dialog opens.

### Step 1: Select closure date
- Date picker defaults to today
- Changing the date triggers a preview request

### Step 2: Preview (`GET /accounts/{id}/close-preview?closed_at=YYYY-MM-DD`)
- Returns `{ transactions_count, recurrent_count }`
- `transactions_count`: non-deleted transactions for this account with `date > closed_at`
- `recurrent_count`: non-deleted recurrent items linked to this account

### Step 3: Choose mode for recurrent items (only shown if `recurrent_count > 0`)

**Option A — Transfer recurrent items:**
- User selects a target account from dropdown (active accounts only, excludes current)
- Recurrent items will be moved to the target account

**Option B — Delete recurrent items:**
- Red warning: "All affected items will be permanently deleted. This cannot be undone."
- Recurrent items will be hard-deleted

If `recurrent_count == 0`, the mode selection is hidden entirely.

### Step 4: Confirm (`POST /accounts/{id}/close`)

**Request:**
```json
{
  "closed_at": "2026-03-15",
  "mode": "transfer",
  "target_account_id": 5
}
```

**Backend execution order:**

1. Validate account exists and is not already closed
2. Get IDs of transactions after closure date and recurrent items for this account
3. **Always: hard-delete post-date transactions**
   - First delete recurrent payments referencing those transactions (FK safety)
   - Then hard-delete each transaction
4. **Handle recurrent items by mode:**
   - `transfer`: Validate target account (exists, active, not same, not closed). Bulk-update `account_id` on all recurrent items → target account
   - `delete`: Delete recurrent payments referencing the recurrent items. Unlink `recurrent_id` on surviving transactions (`SET recurrent_id = NULL`). Hard-delete each recurrent item
5. Set `status = "closed"` and `closed_at` on the account
6. Recalculate balance from remaining transactions (pre-date transactions)
7. If account was default → unset default, reassign to oldest active account

**Response:**
```json
{
  "account": { "id": 3, "name": "Credit Card", "status": "closed", "closed_at": "2026-03-15T00:00:00Z", "balance": -251.27, ... },
  "deleted_transactions": 4,
  "transferred_recurrent": 3,
  "deleted_recurrent": 0
}
```

### Frontend after close
- Account row shows:
  - Balance: recalculated value (only from pre-date transactions)
  - Last Updated column: "Closed Mar 15, 2026" (formatted closed_at date)
  - Status: gray cancel icon
  - No delete button if it's the only account
- Net worth and breakdown update
- Edit sheet for closed accounts shows read-only "Closed on {date}" instead of the close button
- Default toggle hidden for closed accounts
- Closed accounts filtered out of transaction form dropdowns

### Validation errors
| Scenario | Status | Message |
|----------|--------|---------|
| Already closed | 400 | "Account is already closed" |
| Transfer without target_account_id | 404 | "Target account not found" |
| Transfer to self | 400 | "Cannot transfer to the same account" |
| Transfer to closed account | 400 | "Target account is closed" |

---

## Flow 6: Delete Account

### Trigger
User clicks trash icon on an account row → Delete Account dialog opens.

### Guard: Last account
- If only 1 account exists (across all types), the trash icon is **hidden** in the UI
- Backend also validates: if `total accounts <= 1` → 400 "Cannot delete last account"

### Step 1: Preview (`GET /accounts/{id}/delete-preview`)
- Returns `{ transactions_count, recurrent_count }`
- Counts **all** non-deleted transactions and recurrent items for this account (not date-filtered)

### Step 2: Choose mode (only shown if items exist)

**Option A — Transfer to another account:**
- User selects target account from dropdown (active accounts only, excludes current)
- All transactions AND recurrent items move to the target

**Option B — Delete everything:**
- Red warning: "All items will be permanently deleted. This cannot be undone."
- All transactions, recurrent items, and their payment links are hard-deleted

If `transactions_count == 0` and `recurrent_count == 0`, the mode selection is hidden — just shows "Delete Everything" button directly.

### Step 3: Confirm (`POST /accounts/{id}/delete`)

**Request:**
```json
{
  "mode": "transfer",
  "target_account_id": 1
}
```

**Backend execution order for `mode: transfer`:**

1. Validate account exists
2. Validate not the last account
3. Validate target account (exists, active, not same, not closed)
4. Bulk-update `account_id` on all transactions → target
5. Bulk-update `account_id` on all recurrent items → target
6. Recalculate target account balance
7. **Hard-delete the account** (physical removal, not soft-delete)
8. If was default → reassign to oldest active

**Backend execution order for `mode: delete`:**

1. Validate account exists
2. Validate not the last account
3. Get all transaction IDs and recurrent IDs for this account
4. Hard-delete recurrent payments (referencing both transactions and recurrent items)
5. Hard-delete all transactions
6. Hard-delete all recurrent items
7. **Hard-delete the account**
8. If was default → reassign to oldest active

**Response:**
```json
{
  "transferred_transactions": 17,
  "transferred_recurrent": 3,
  "deleted_transactions": 0,
  "deleted_recurrent": 0
}
```

### Frontend after delete
- Account row disappears completely
- Group counter updates (e.g., "2 ACCOUNTS" → "1 ACCOUNTS")
- If group becomes empty, the group header disappears
- Net worth and breakdown recalculate
- Success toast: "Account Deleted — {name}"
- Caches invalidated: accounts, transactions, recurrent

### Validation errors
| Scenario | Status | Message |
|----------|--------|---------|
| Last account | 400 | "Cannot delete last account" |
| Transfer without target_account_id | 404 | "Target account not found" |
| Transfer to self | 400 | "Cannot transfer to the same account" |
| Transfer to closed account | 400 | "Target account is closed" |

---

## Flow 7: Transaction → Closed Account Validation

### Trigger
User tries to create a transaction with `account_id` pointing to a closed account.

### Backend (`POST /transactions`)
1. Fetch the account by `account_id`
2. If `account.status == "closed"` → reject with 400 "Cannot create transactions for a closed account"

### Frontend
- Add Transaction form: account dropdown only shows `status === "active"` accounts
- Update Transaction form: shows active accounts + the current transaction's account (even if closed, so existing value is preserved)

---

## API Endpoints Summary

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/accounts` | List accounts (filterable, paginated) |
| `POST` | `/accounts` | Create account (auto-default) |
| `GET` | `/accounts/{id}` | Get account by ID |
| `PUT` | `/accounts/{id}` | Update account (default toggle, balance override) |
| `GET` | `/accounts/{id}/close-preview` | Preview close impact (query: `closed_at`) |
| `POST` | `/accounts/{id}/close` | Close account (transfer or delete recurrent items) |
| `GET` | `/accounts/{id}/delete-preview` | Preview delete impact |
| `POST` | `/accounts/{id}/delete` | Delete account (transfer or delete everything) |

### Filters (`GET /accounts`)
- `name[eq]`, `name[ilike]`
- `type[eq]`, `type[in]`
- `status[eq]`
- `currency[eq]`
- `is_default[eq]`

---

## FK Deletion Order

All hard-deletes must respect FK RESTRICT constraints. The safe order is:

```
1. recurrent_payment  (references transaction + recurrent_transaction)
2. transaction         (references account, has recurrent_id → recurrent_transaction)
3. recurrent_transaction (references account)
4. account
```

When deleting recurrent items but keeping transactions, step 2 is replaced by:
- `UPDATE transaction SET recurrent_id = NULL` (unlink)

---

## Close vs Delete — Comparison

| Aspect | Close | Delete |
|--------|-------|--------|
| **Account after** | Remains visible, status=closed | Completely removed |
| **Transactions** | Post-date: always hard-deleted. Pre-date: kept | All: transferred or hard-deleted |
| **Recurrent items** | User chooses: transfer or delete | User chooses: transfer or delete (with transactions) |
| **Balance after** | Recalculated from surviving pre-date transactions | N/A (account gone) |
| **Dashboard** | Account still shows in table with closed status | Account disappears |
| **New transactions** | Blocked (400 error) | N/A (account gone) |
| **Reversible?** | No (deleted items are gone, but account persists) | No (everything is gone) |
| **Last account** | Allowed (can close last account) | Blocked (must have at least 1) |
