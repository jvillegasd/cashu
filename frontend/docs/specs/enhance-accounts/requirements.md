# Account Enhancements — Frontend Requirements

## Overview

Update the accounts UI to support default account designation, display consolidated balance, account closure with date picker and warnings, and account deletion with transfer-or-delete flow.

---

## Feature 1: Default Account

### User Stories

**US-1.1** — As a user, WHEN I view the accounts table, THEN I SHALL see which account is marked as default (visual indicator).

**US-1.2** — As a user, WHEN I edit an account, THEN I SHALL be able to toggle the default switch on/off.

**US-1.3** — As a user, WHEN I create a transaction, THEN the default account SHALL be pre-selected in the account dropdown.

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-1.1 | Account table rows show a default badge/star icon for the default account |
| AC-1.2 | Account edit sheet includes an "is default" toggle switch |
| AC-1.3 | Toggle sends `is_default: true/false` via `PUT /accounts/{id}` |
| AC-1.4 | Add transaction sheet pre-selects the default account from `useAllAccounts()` |
| AC-1.5 | Update transaction sheet does NOT pre-select default (preserves current) |
| AC-1.6 | `Account` type includes `isDefault: boolean` field |
| AC-1.7 | `ApiAccount` type includes `is_default: boolean` field |
| AC-1.8 | Account dropdown in transaction forms only shows active accounts |

---

## Feature 2: Balance Display

### User Stories

**US-2.1** — As a user, WHEN a transaction is created/updated/deleted, THEN the account balance displayed in the table SHALL reflect the updated value (via cache invalidation).

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-2.1 | Transaction mutations invalidate `["accounts"]` query key so balance refreshes |
| AC-2.2 | No frontend balance computation — backend is the source of truth |

---

## Feature 3: Account Closure

### User Stories

**US-3.1** — As a user, WHEN I click to close an account, THEN I SHALL see a dialog with a date picker for the effective closure date.

**US-3.2** — As a user, WHEN I select a closure date, THEN I SHALL see a warning showing how many transactions and recurrent items will be deleted.

**US-3.3** — As a user, WHEN I confirm closure, THEN the account status SHALL change to "closed" and the affected items SHALL be removed.

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-3.1 | Account sheet's status section is replaced by a "Close Account" button when editing an active account |
| AC-3.2 | Clicking "Close Account" opens a `CloseAccountDialog` with a date picker |
| AC-3.3 | On date selection, dialog calls `GET /accounts/{id}/close-preview?closed_at=...` |
| AC-3.4 | Preview response displayed as warning: "X transactions and Y recurrent items will be permanently deleted" |
| AC-3.5 | Confirm button calls `POST /accounts/{id}/close` with `{ closed_at }` |
| AC-3.6 | On success: dialog closes, accounts cache invalidated, success toast |
| AC-3.7 | Closed accounts show `closed_at` date in the table (e.g., "Closed Mar 15, 2026") |
| AC-3.8 | Account sheet for closed accounts shows read-only status, no "Close" button |

---

## Feature 4: Account Deletion

### User Stories

**US-4.1** — As a user, WHEN I click delete on an account, THEN I SHALL see a dialog asking whether to transfer items or delete everything.

**US-4.2** — As a user, WHEN I choose to transfer, THEN I SHALL see a dropdown of other active accounts to transfer to.

**US-4.3** — As a user, WHEN I choose to delete everything, THEN I SHALL see a warning with the count of items to be deleted.

**US-4.4** — As a user, WHEN I have only one account, THEN the delete button SHALL be hidden or disabled.

### Acceptance Criteria

| ID | Criteria |
|----|----------|
| AC-4.1 | `DeleteAccountDialog` is redesigned with two-step flow: choose mode → confirm |
| AC-4.2 | Step 1: Shows item counts from `GET /accounts/{id}/delete-preview` |
| AC-4.3 | Step 1: Two radio/card options: "Transfer to another account" and "Delete everything" |
| AC-4.4 | Transfer option: shows dropdown of active accounts (excluding current) |
| AC-4.5 | Delete option: shows red warning with counts |
| AC-4.6 | Confirm calls `POST /accounts/{id}/delete` with `{ mode, target_account_id? }` |
| AC-4.7 | On success: dialog closes, all caches invalidated (accounts, transactions, recurrent), success toast |
| AC-4.8 | Delete button hidden when only 1 account exists |
| AC-4.9 | Transfer dropdown only shows active, non-current accounts |

---

## Cross-Cutting

| ID | Criteria |
|----|----------|
| CC-1 | All new user-facing strings added to `en.json` and `es.json` |
| CC-2 | All new hooks follow existing TanStack Query patterns |
| CC-3 | All modals follow the design system (shadow-ambient, rounded-xl, etc.) |
| CC-4 | Transaction mutations also invalidate `["accounts"]` for balance refresh |
