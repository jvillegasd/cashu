# Account Enhancements — Frontend Implementation Tasks

## Phase 1: Types & Hooks

### Task 1.1 — Update Account types
**Files:** `types/index.ts`, `types/api.ts`
- Add `isDefault`, `closedAt` to `Account`
- Add `is_default`, `closed_at` to `ApiAccount`
- Add new API response types: `ApiClosePreview`, `ApiDeletePreview`, `ApiCloseResult`, `ApiDeleteResult`

### Task 1.2 — Update account hooks
**File:** `hooks/use-accounts.ts`
- Update `toAccount()` to map new fields
- Add `useCloseAccountPreview(id, closedAt)` — GET query
- Add `useCloseAccount()` — POST mutation
- Add `useDeleteAccountPreview(id)` — GET query
- Add `useDeleteAccountFull()` — POST mutation (invalidates accounts + transactions + recurrent)

### Task 1.3 — Update transaction hooks for balance invalidation
**File:** `hooks/use-transactions.ts`
- Add `queryClient.invalidateQueries({ queryKey: ["accounts"] })` to create/update/delete mutation `onSuccess`

**Verify:** TypeScript compiles, hooks load without errors.

---

## Phase 2: Default Account UI

### Task 2.1 — Default badge in accounts table
**File:** `app/(dashboard)/accounts/page.tsx`
- Show star icon next to account name when `account.isDefault`
- Design: `material-symbols-outlined star` in `text-tertiary-fixed`, 14px

### Task 2.2 — Default toggle in account sheet
**File:** `components/accounts/account-sheet.tsx`
- Add toggle switch for `isDefault` (edit mode only)
- Include `is_default` in update payload

### Task 2.3 — Pre-select default account in add transaction
**File:** `components/transactions/add-transaction-sheet.tsx`
- Initialize account state to `accounts.find(a => a.isDefault)?.id.toString()`
- Filter dropdown to only active accounts

### Task 2.4 — Filter closed accounts from transaction dropdowns
**Files:** `components/transactions/add-transaction-sheet.tsx`, `components/transactions/update-transaction-sheet.tsx`
- Add sheet: show only `status === "active"` accounts
- Update sheet: show active accounts + the current transaction's account (even if closed)

**Verify:** Default badge visible, toggle works, pre-selection works in add form.

---

## Phase 3: Account Closure UI

### Task 3.1 — Replace status section in account sheet
**File:** `components/accounts/account-sheet.tsx`
- Active accounts: replace Active/Closed toggle with "Close Account" button
- Closed accounts: show read-only "Closed on {date}" label
- "Close Account" button opens `CloseAccountDialog`

### Task 3.2 — Create CloseAccountDialog
**File:** `components/accounts/close-account-dialog.tsx` (new)
- Dialog with date picker + preview + confirm
- Calls `useCloseAccountPreview` on date change
- Calls `useCloseAccount` on confirm
- Warning message with item counts
- Success toast on completion

### Task 3.3 — Show closed date in accounts table
**File:** `app/(dashboard)/accounts/page.tsx`
- If `account.closedAt`, show "Closed {formatted date}" in the Last Updated column

**Verify:** Full closure flow works end-to-end with backend.

---

## Phase 4: Account Deletion UI

### Task 4.1 — Redesign DeleteAccountDialog
**File:** `components/accounts/delete-account-dialog.tsx`
- Fetch preview on open: `useDeleteAccountPreview`
- Show item counts
- Two mode cards: Transfer / Delete Everything
- Transfer: account dropdown (active, non-current accounts)
- Delete: red warning
- Confirm calls `useDeleteAccountFull`
- Success toast + cache invalidation

### Task 4.2 — Hide delete button for last account
**File:** `app/(dashboard)/accounts/page.tsx`
- Count total accounts across all groups
- If total === 1, hide the delete trash icon

**Verify:** Full deletion flow works (both transfer and delete modes).

---

## Phase 5: i18n

### Task 5.1 — Add English translations
**File:** `i18n/locales/en.json`
- All new keys from design doc

### Task 5.2 — Add Spanish translations
**File:** `i18n/locales/es.json`
- All new keys from design doc

**Verify:** Switch language in settings, all new strings render correctly.

---

## Execution Order

```
Phase 1 (Types + Hooks) — depends on backend being deployed
    ↓
Phase 2 (Default Account UI)
Phase 3 (Closure UI)        ← can be parallel with Phase 2
Phase 4 (Deletion UI)       ← can be parallel with Phase 2/3
    ↓
Phase 5 (i18n)
```

Phase 2, 3, and 4 are independent and can be built in any order. Phase 5 should be done last since it's additive.
