# Account Enhancements — Backend Requirements

## Overview

Enhance the account module with four capabilities: default account designation, automatic balance consolidation from transactions, account closure with effective date, and safe account deletion with transfer or hard-delete options.

---


## Feature 1: Default Account

### User Stories

**US-1.1** — As a user, WHEN I create my first account, THEN it SHALL be automatically marked as the default account.

**US-1.2** — As a user, WHEN I have multiple accounts, THEN I SHALL be able to designate any active account as default via a toggle.

**US-1.3** — As a user, WHEN I set a new account as default, THEN the previous default SHALL be automatically unset (only one default at a time).

**US-1.4** — As a user, WHEN I delete or close the default account, THEN the system SHALL assign the next oldest active account as the new default.

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-1.1 | `Account` model has an `is_default` boolean field, default `false` |
| AC-1.2 | Creating the first account for a tenant sets `is_default = true` automatically |
| AC-1.3 | `PUT /accounts/{id}` with `is_default: true` unsets any other default in the same tenant |
| AC-1.4 | Only one account per tenant can have `is_default = true` at any time |
| AC-1.5 | Setting `is_default: false` on the current default is rejected if no other active account exists |
| AC-1.6 | When the default account is deleted or closed, the oldest active account becomes default |
| AC-1.7 | `AccountOut` response includes `is_default` field |
| AC-1.8 | `GET /accounts` supports `is_default[eq]` filter |

---

## Feature 2: Balance Consolidation

### User Stories

**US-2.1** — As a user, WHEN a transaction is created, updated, or deleted for an account, THEN the account balance SHALL be automatically recalculated from the sum of all active transactions.

**US-2.2** — As a user, I SHALL still be able to manually set the account balance to override the computed value.

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-2.1 | After creating a transaction, the linked account's balance is updated to reflect the sum of all non-deleted transactions for that account |
| AC-2.2 | After updating a transaction (amount change or account change), both old and new account balances are recalculated |
| AC-2.3 | After deleting a transaction (soft-delete), the linked account's balance is recalculated |
| AC-2.4 | `PUT /accounts/{id}` with a `balance` field still allows manual override |
| AC-2.5 | Balance recalculation is scoped to the same tenant |
| AC-2.6 | Recalculation uses `SUM(amount)` of all non-deleted transactions for the account |

---

## Feature 3: Account Closure

### User Stories

**US-3.1** — As a user, WHEN I close an account, THEN I SHALL provide an effective closure date via a date picker.

**US-3.2** — As a user, WHEN I confirm closure, THEN all transactions dated after the closure date SHALL be hard-deleted immediately.

**US-3.3** — As a user, WHEN I confirm closure, THEN all recurrent items linked to the account SHALL be hard-deleted immediately.

**US-3.4** — As a user, WHEN an account is closed, THEN it SHALL remain visible in the dashboard but SHALL NOT be selectable for new transactions.

**US-3.5** — As a user, WHEN I am about to close an account, THEN the system SHALL warn me about the number of transactions and recurrent items that will be deleted.

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-3.1 | `Account` model has a `closed_at` datetime field (nullable) |
| AC-3.2 | A new endpoint `POST /accounts/{id}/close` accepts `{ closed_at: date }` |
| AC-3.3 | On close: all transactions for this account with `date > closed_at` are hard-deleted |
| AC-3.4 | On close: all recurrent transactions linked to this account are hard-deleted |
| AC-3.5 | On close: all recurrent payments linked to deleted transactions/recurrent items are hard-deleted |
| AC-3.6 | On close: account `status` is set to `"closed"` and `closed_at` is stored |
| AC-3.7 | On close: account balance is recalculated (excluding deleted transactions) |
| AC-3.8 | A preview endpoint `GET /accounts/{id}/close-preview?closed_at={date}` returns counts of items that would be affected |
| AC-3.9 | Closed accounts cannot be selected for new transactions (validation in transaction creation) |
| AC-3.10 | If closed account was default, the oldest active account becomes default |
| AC-3.11 | `AccountOut` includes `closed_at` field |

---

## Feature 4: Account Deletion

### User Stories

**US-4.1** — As a user, WHEN I delete an account, THEN I SHALL choose between transferring linked items to another account OR deleting everything.

**US-4.2** — As a user, WHEN I choose to transfer, THEN all transactions and recurrent items SHALL be moved to the selected target account.

**US-4.3** — As a user, WHEN I choose to delete everything, THEN all transactions, recurrent items, and recurrent payments SHALL be hard-deleted along with the account.

**US-4.4** — As a user, I SHALL NOT be able to delete my last remaining account.

**US-4.5** — As a user, WHEN I am about to delete an account, THEN the system SHALL show me how many items will be affected.

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-4.1 | A new endpoint `POST /accounts/{id}/delete` accepts `{ mode: "transfer" \| "delete", target_account_id?: int }` |
| AC-4.2 | `mode: "transfer"` requires `target_account_id` — validates it exists, is active, same tenant |
| AC-4.3 | Transfer mode: updates `account_id` on all transactions and recurrent items to `target_account_id` |
| AC-4.4 | Transfer mode: recalculates balance on both source (before delete) and target accounts |
| AC-4.5 | Delete mode: hard-deletes all recurrent payments linked to the account's transactions/recurrent items |
| AC-4.6 | Delete mode: hard-deletes all transactions for the account |
| AC-4.7 | Delete mode: hard-deletes all recurrent items for the account |
| AC-4.8 | Both modes: hard-deletes the account itself after cleanup |
| AC-4.9 | Cannot delete if it's the only account for the tenant (400 error) |
| AC-4.10 | If deleted account was default, the oldest remaining active account becomes default |
| AC-4.11 | A preview endpoint `GET /accounts/{id}/delete-preview` returns counts of transactions and recurrent items that would be affected |
| AC-4.12 | The existing `DELETE /accounts/{id}` (soft-delete) is replaced by `POST /accounts/{id}/delete` |

---

## Cross-Cutting Concerns

| ID | Criteria |
|----|----------|
| CC-1 | All operations are tenant-scoped |
| CC-2 | All new fields included in API response schemas |
| CC-3 | All hard-deletes clean up recurrent_payment links first (FK RESTRICT) |
| CC-4 | New endpoints require authentication and RBAC |
| CC-5 | Database migration via Alembic |
| CC-6 | Unit tests for service layer, integration tests for endpoints |
