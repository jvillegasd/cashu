# Account Enhancements — Frontend Technical Design

## 1. Type Changes

### `types/index.ts` — Account

Add:
```
isDefault: boolean
closedAt: string | null
```

### `types/api.ts` — ApiAccount

Add:
```
is_default: boolean
closed_at: string | null
```

### New API response types in `types/api.ts`

```typescript
interface ApiClosePreview {
  transactions_count: number;
  recurrent_count: number;
}

interface ApiDeletePreview {
  transactions_count: number;
  recurrent_count: number;
}

interface ApiCloseResult {
  account: ApiAccount;
  deleted_transactions: number;
  deleted_recurrent: number;
}

interface ApiDeleteResult {
  transferred_transactions: number;
  transferred_recurrent: number;
  deleted_transactions: number;
  deleted_recurrent: number;
}
```

---

## 2. Hook Changes

### `hooks/use-accounts.ts`

**Transformer update** — `toAccount()`:
- Map `is_default` → `isDefault`
- Map `closed_at` → `closedAt`

**New hooks:**

| Hook | API Call | Returns |
|------|----------|---------|
| `useCloseAccountPreview(id, closedAt)` | `GET /accounts/{id}/close-preview?closed_at=...` | `ApiClosePreview` |
| `useCloseAccount()` | `POST /accounts/{id}/close` | Mutation, invalidates `["accounts"]` |
| `useDeleteAccountPreview(id)` | `GET /accounts/{id}/delete-preview` | `ApiDeletePreview` |
| `useDeleteAccountFull()` | `POST /accounts/{id}/delete` | Mutation, invalidates `["accounts", "transactions", "recurrent"]` |

**Existing hook update** — `useDeleteAccount()`:
- Remove or keep as alias → redirects to `useDeleteAccountFull()`

### `hooks/use-transactions.ts`

**Mutation updates** — `useCreateTransaction`, `useUpdateTransaction`, `useDeleteTransaction`:
- Add `queryClient.invalidateQueries({ queryKey: ["accounts"] })` to `onSuccess`

---

## 3. Component Changes

### Accounts Table (`app/(dashboard)/accounts/page.tsx`)

**Default badge:**
- In account rows, show a small star/badge icon next to account name if `account.isDefault`
- Design: `material-symbols-outlined star` icon in `text-tertiary-fixed` color, small (14px)

**Closed date display:**
- If `account.closedAt`, show formatted date instead of "Last Updated" column value
- Text: "Closed {date}" in `text-on-surface-variant`

**Delete button visibility:**
- Hide delete button (trash icon) if the account is the only one in the list
- Count all accounts across all groups to determine total

### Account Sheet (`components/accounts/account-sheet.tsx`)

**Default toggle (edit mode only):**
- Add toggle switch below status section
- Label: "Default Account"
- Sends `is_default: true/false` in update payload

**Status section replacement:**
- Remove the Active/Closed toggle buttons
- For active accounts: show "Close Account" button (red outline) that opens `CloseAccountDialog`
- For closed accounts: show read-only "Closed on {date}" text

### Close Account Dialog (`components/accounts/close-account-dialog.tsx` — new)

**Layout:**
- Centered dialog (max-w-[480px])
- Warning icon + title "Close Account?"
- Date picker for closure date
- Preview section (loads on date change)
- Confirm/Cancel buttons

**Flow:**
1. User opens dialog
2. Selects closure date → triggers `GET /accounts/{id}/close-preview?closed_at=...`
3. Preview displays: "X transactions and Y recurrent items will be permanently deleted"
4. User confirms → `POST /accounts/{id}/close`
5. Success toast + dialog closes + cache invalidation

**Date picker:**
- Use native `<input type="date">` styled to match design system
- Default to today's date

### Delete Account Dialog (`components/accounts/delete-account-dialog.tsx` — redesign)

**Layout:**
- Centered dialog (max-w-[480px])
- Delete icon + title "Delete Account?"
- Preview counts from `GET /accounts/{id}/delete-preview`
- Two mode cards: Transfer / Delete Everything
- Conditional: account dropdown (transfer) or red warning (delete)
- Confirm/Cancel buttons

**Flow:**
1. Dialog opens → fetches `GET /accounts/{id}/delete-preview`
2. Shows item counts
3. User picks mode:
   - **Transfer**: shows dropdown of other active accounts
   - **Delete**: shows red warning text
4. Confirm → `POST /accounts/{id}/delete` with `{ mode, target_account_id? }`
5. Success toast + close + invalidate accounts, transactions, recurrent caches

**Mode cards design:**
- Two clickable cards side by side
- Selected card: `ring-2 ring-primary-container bg-surface-container-low`
- Unselected: `bg-surface-container-lowest hover:bg-surface-container-low`

### Transaction Forms

**Add Transaction Sheet:**
- After `useAllAccounts()` loads, pre-select account where `isDefault === true`
- Filter dropdown to only show active accounts (`account.status === "active"`)
- Initialize `account` state: `accounts.find(a => a.isDefault)?.id.toString() ?? ""`

**Update Transaction Sheet:**
- Filter dropdown to only show active accounts (plus the current account even if closed)
- Do NOT change pre-selection (keep current value)

---

## 4. i18n Keys

### English (`en.json`)

```
accounts.defaultBadge: "Default"
accounts.closedOn: "Closed {{date}}"
accounts.sheet.defaultAccount: "Default Account"
accounts.sheet.closeAccount: "Close Account"
accounts.closeDialog.title: "Close Account?"
accounts.closeDialog.selectDate: "Effective closure date"
accounts.closeDialog.preview: "{{transactions}} transactions and {{recurrent}} recurrent items will be permanently deleted."
accounts.closeDialog.noItems: "No items will be affected."
accounts.closeDialog.confirm: "Close Account"
accounts.closeDialog.success: "Account Closed"
accounts.deleteDialog.selectMode: "What would you like to do with linked items?"
accounts.deleteDialog.transferMode: "Transfer to another account"
accounts.deleteDialog.transferDescription: "Move all transactions and recurrent items to another account"
accounts.deleteDialog.deleteMode: "Delete everything"
accounts.deleteDialog.deleteDescription: "Permanently remove all linked transactions and recurrent items"
accounts.deleteDialog.selectTarget: "Transfer to"
accounts.deleteDialog.itemCount: "This account has {{transactions}} transactions and {{recurrent}} recurrent items."
accounts.deleteDialog.deleteWarning: "All items will be permanently deleted. This cannot be undone."
accounts.deleteDialog.confirmTransfer: "Transfer & Delete"
accounts.deleteDialog.confirmDelete: "Delete Everything"
accounts.deleteDialog.cannotDelete: "Cannot delete your only account"
```

### Spanish (`es.json`) — Same keys with Spanish translations.

---

## 5. Cache Invalidation Map

| Action | Invalidate |
|--------|------------|
| Create account | `["accounts"]` |
| Update account | `["accounts"]` |
| Close account | `["accounts"]`, `["transactions"]`, `["recurrent"]` |
| Delete account (transfer) | `["accounts"]`, `["transactions"]`, `["recurrent"]` |
| Delete account (delete) | `["accounts"]`, `["transactions"]`, `["recurrent"]` |
| Create transaction | `["transactions"]`, `["accounts"]` |
| Update transaction | `["transactions"]`, `["accounts"]` |
| Delete transaction | `["transactions"]`, `["accounts"]` |
