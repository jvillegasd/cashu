# Account Enhancements — Backend Implementation Tasks

## Phase 1: Model & Migration

### Task 1.1 — Add new columns to Account model
**File:** `src/account/models.py`
- Add `is_default: Mapped[bool]` (Boolean, NOT NULL, default=False)
- Add `closed_at: Mapped[Optional[datetime]]` (DateTime(timezone=True), nullable)

### Task 1.2 — Generate Alembic migration
- `alembic revision --autogenerate -m "add_is_default_and_closed_at_to_account"`
- Verify migration adds both columns with correct defaults
- Run `alembic upgrade head`

**Verify:** `docker compose restart backend`, check migration applies cleanly.

---

## Phase 2: Repository Layer

### Task 2.1 — AccountRepository new methods
**File:** `src/account/repositories.py`
- `count_active() -> int` — count where status="active", deleted_at IS NULL
- `unset_default() -> None` — update is_default=false where is_default=true for tenant
- `find_default() -> Account | None` — find where is_default=true
- `find_oldest_active(exclude_id: int) -> Account | None` — oldest active by created_at, excluding given ID

### Task 2.2 — TransactionRepository new methods
**File:** `src/transaction/repositories.py`
- `sum_by_account(account_id) -> float`
- `count_by_account(account_id) -> int`
- `count_by_account_after_date(account_id, after_date) -> int`
- `bulk_update_account(old_account_id, new_account_id) -> int`
- `get_ids_by_account(account_id) -> list[int]`
- `get_ids_by_account_after_date(account_id, after_date) -> list[int]`

### Task 2.3 — RecurrentTransactionRepository new methods
**File:** `src/recurrent/repositories.py`
- `count_by_account(account_id) -> int`
- `bulk_update_account(old_account_id, new_account_id) -> int`
- `get_ids_by_account(account_id) -> list[int]`

### Task 2.4 — RecurrentPaymentRepository new methods
**File:** `src/recurrent/repositories.py`
- `bulk_hard_delete_by_transaction_ids(transaction_ids) -> int`
- `bulk_hard_delete_by_recurrent_ids(recurrent_ids) -> int`

**Verify:** Backend restarts without errors. Unit tests for each new method.

---

## Phase 3: Schemas

### Task 3.1 — Update existing schemas
**File:** `src/account/schemas.py`
- `AccountUpdateIn`: add `is_default: Optional[bool] = None`
- `AccountOut`: add `is_default: bool`, `closed_at: Optional[UTCDatetime] = None`

### Task 3.2 — Add new schemas
**File:** `src/account/schemas.py`
- `AccountCloseIn(Schema)`: `closed_at: date`
- `AccountClosePreviewOut(Schema)`: `transactions_count: int`, `recurrent_count: int`
- `AccountDeleteIn(Schema)`: `mode: Literal["transfer", "delete"]`, `target_account_id: Optional[int] = None`
- `AccountDeletePreviewOut(Schema)`: `transactions_count: int`, `recurrent_count: int`
- `AccountCloseOut(Schema)`: `account: AccountOut`, `deleted_transactions: int`, `deleted_recurrent: int`
- `AccountDeleteOut(Schema)`: `transferred_transactions: int`, `transferred_recurrent: int`, `deleted_transactions: int`, `deleted_recurrent: int`

**Verify:** Schema validation passes (unit tests).

---

## Phase 4: Service Layer

### Task 4.1 — Create account service
**File:** `src/account/service.py` (new)
- `create_account(data, uow)` — create + auto-default
- `update_account(account_id, data, uow)` — default toggle logic
- `recalculate_balance(account_id, uow)` — sum transactions, update balance
- `reassign_default(current_account_id, uow)` — find oldest active, set default

### Task 4.2 — Close account service functions
**File:** `src/account/service.py`
- `close_account(account_id, closed_at, uow)` — full closure flow
- `close_account_preview(account_id, closed_at, uow)` — preview counts

### Task 4.3 — Delete account service functions
**File:** `src/account/service.py`
- `delete_account(account_id, mode, target_account_id, uow)` — transfer or delete flow
- `delete_account_preview(account_id, uow)` — preview counts

**Verify:** Unit tests for all service functions with mocked UoW.

---

## Phase 5: Router & Endpoint Wiring

### Task 5.1 — Update account router for service delegation
**File:** `src/account/router.py`
- `POST /accounts` → call `create_account` service
- `PUT /accounts/{id}` → call `update_account` service
- Remove `DELETE /accounts/{id}` (replaced in 5.2)

### Task 5.2 — Add new account endpoints
**File:** `src/account/router.py`
- `POST /accounts/{id}/close` → `close_account` service
- `GET /accounts/{id}/close-preview` → `close_account_preview` service
- `POST /accounts/{id}/delete` → `delete_account` service
- `GET /accounts/{id}/delete-preview` → `delete_account_preview` service

### Task 5.3 — Add filter for is_default
**File:** `src/account/dependencies.py`
- Add `is_default` FilterField with `[eq]` operator

### Task 5.4 — Balance consolidation in transaction router
**File:** `src/transaction/router.py`
- After `POST /transactions`: recalculate balance for `data.account_id`
- After `PUT /transactions/{id}`: recalculate balance for old + new account
- After `DELETE /transactions/{id}`: recalculate balance for deleted tx's account

### Task 5.5 — Closed account validation in transaction router
**File:** `src/transaction/router.py`
- On `POST /transactions`: fetch account, reject if status == "closed"

**Verify:** Integration tests for all endpoints. Manual API testing.

---

## Phase 6: Testing

### Task 6.1 — Unit tests for schemas
**File:** `tests/unit/account/test_account_schemas.py` (update)
- Test new fields in AccountUpdateIn, AccountOut
- Test new schemas: AccountCloseIn, AccountDeleteIn, etc.

### Task 6.2 — Unit tests for service
**File:** `tests/unit/account/test_account_service.py` (new)
- Test create_account auto-default
- Test update_account default toggle
- Test close_account deletion order and counts
- Test delete_account transfer and delete modes
- Test recalculate_balance
- Test error cases (last account, closed target, etc.)

### Task 6.3 — Integration tests
**File:** `tests/integration/domain/test_accounts.py` (update)
- Test close endpoint with preview
- Test delete with transfer
- Test delete with hard-delete
- Test balance consolidation after transaction CRUD
- Test closed account blocks new transactions
- Test default account auto-assignment

**Verify:** `uv run pytest` — all tests pass, no regressions.

---

## Execution Order

```
Phase 1 (Model + Migration)
    ↓
Phase 2 (Repositories)
    ↓
Phase 3 (Schemas)
    ↓
Phase 4 (Service)
    ↓
Phase 5 (Router + Wiring)
    ↓
Phase 6 (Tests)
```

Each phase is independently verifiable. Phases 2 and 3 can be done in parallel.
