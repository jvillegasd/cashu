"""Account domain business logic."""

from datetime import date

from src.account.exceptions import (
    AccountAlreadyClosed,
    CannotDeleteLastAccount,
    CannotTransferToSameAccount,
    CannotUnsetDefault,
    TargetAccountClosed,
    TargetAccountNotFound,
)
from src.account.models import Account
from src.account.schemas import AccountCreateIn, AccountUpdateIn
from src.interfaces import IUnitOfWork


async def create_account(data: AccountCreateIn, uow: IUnitOfWork) -> Account:
    """Create an account. First account for a tenant becomes default."""
    account = await uow.accounts.create(**data.model_dump())
    active_count = await uow.accounts.count_active()
    if active_count == 1:
        account = await uow.accounts.update_by_id(account.id, is_default=True)
    return account


async def update_account(
    account_id: int, data: AccountUpdateIn, uow: IUnitOfWork
) -> Account:
    """Update an account with default-toggle logic."""
    update_data = data.model_dump(exclude_unset=True)

    if "is_default" in update_data:
        if update_data["is_default"] is True:
            await uow.accounts.unset_default()
        elif update_data["is_default"] is False:
            current = await uow.accounts.get_by_id(account_id)
            if current.is_default:
                other = await uow.accounts.find_oldest_active(exclude_id=account_id)
                if not other:
                    raise CannotUnsetDefault()

    return await uow.accounts.update_by_id(account_id, **update_data)


async def recalculate_balance(account_id: int, uow: IUnitOfWork) -> float:
    """Recalculate account balance from the sum of its transactions."""
    total = await uow.transactions.sum_by_account(account_id)
    await uow.accounts.update_by_id(account_id, balance=total)
    return total


async def reassign_default(current_account_id: int, uow: IUnitOfWork) -> None:
    """If the given account was default, reassign to the oldest active account."""
    account = await uow.accounts.get_by_id(current_account_id)
    if not account.is_default:
        return
    await uow.accounts.update_by_id(current_account_id, is_default=False)
    other = await uow.accounts.find_oldest_active(exclude_id=current_account_id)
    if other:
        await uow.accounts.update_by_id(other.id, is_default=True)


async def close_account_preview(
    account_id: int, closed_at: date, uow: IUnitOfWork
) -> dict:
    """Preview the impact of closing an account."""
    await uow.accounts.get_by_id(account_id)
    tx_count = await uow.transactions.count_by_account_after_date(account_id, closed_at)
    rec_count = await uow.recurrent_transactions.count_by_account(account_id)
    return {"transactions_count": tx_count, "recurrent_count": rec_count}


async def close_account(
    account_id: int,
    closed_at: date,
    mode: str,
    target_account_id: int | None,
    uow: IUnitOfWork,
) -> dict:
    """Close an account: transfer or delete post-date transactions and recurrent items."""
    account = await uow.accounts.get_by_id(account_id)
    if account.status == "closed":
        raise AccountAlreadyClosed()

    tx_ids_after = await uow.transactions.get_ids_by_account_after_date(
        account_id, closed_at
    )
    recurrent_ids = await uow.recurrent_transactions.get_ids_by_account(account_id)

    result = {
        "transferred_transactions": 0,
        "transferred_recurrent": 0,
        "deleted_transactions": 0,
        "deleted_recurrent": 0,
    }

    if mode == "transfer":
        if not target_account_id:
            raise TargetAccountNotFound()
        if target_account_id == account_id:
            raise CannotTransferToSameAccount()
        target = await uow.accounts.get_by_id(target_account_id)
        if target.status == "closed":
            raise TargetAccountClosed()

        # Transfer post-date transactions to target account
        for tx_id in tx_ids_after:
            await uow.transactions.update_by_id(tx_id, account_id=target_account_id)
        result["transferred_transactions"] = len(tx_ids_after)

        # Transfer recurrent items to target account
        result["transferred_recurrent"] = (
            await uow.recurrent_transactions.bulk_update_account(
                account_id, target_account_id
            )
        )

        # Recalculate target balance
        await recalculate_balance(target_account_id, uow)

    elif mode == "delete":
        # Hard-delete recurrent payments first (FK RESTRICT)
        await uow.recurrent_payments.bulk_hard_delete_by_transaction_ids(tx_ids_after)
        await uow.recurrent_payments.bulk_hard_delete_by_recurrent_ids(recurrent_ids)

        # Hard-delete transactions after closure date
        for tx_id in tx_ids_after:
            await uow.transactions.hard_delete_by_id(tx_id)
        result["deleted_transactions"] = len(tx_ids_after)

        # Unlink recurrent references from surviving transactions
        await uow.transactions.unlink_recurrent_ids(recurrent_ids)

        # Hard-delete recurrent items
        for rec_id in recurrent_ids:
            await uow.recurrent_transactions.hard_delete_by_id(rec_id)
        result["deleted_recurrent"] = len(recurrent_ids)

    # Update account status and closed_at
    was_default = account.is_default
    await uow.accounts.update_by_id(
        account_id, status="closed", closed_at=closed_at
    )

    # Recalculate balance from remaining transactions
    await recalculate_balance(account_id, uow)

    # Reassign default if needed
    if was_default:
        await uow.accounts.update_by_id(account_id, is_default=False)
        other = await uow.accounts.find_oldest_active(exclude_id=account_id)
        if other:
            await uow.accounts.update_by_id(other.id, is_default=True)

    updated = await uow.accounts.get_by_id(account_id)
    return {"account": updated, **result}


async def delete_account_preview(account_id: int, uow: IUnitOfWork) -> dict:
    """Preview the impact of deleting an account."""
    await uow.accounts.get_by_id(account_id)
    tx_count = await uow.transactions.count_by_account(account_id)
    rec_count = await uow.recurrent_transactions.count_by_account(account_id)
    return {"transactions_count": tx_count, "recurrent_count": rec_count}


async def delete_account(
    account_id: int,
    mode: str,
    target_account_id: int | None,
    uow: IUnitOfWork,
) -> dict:
    """Delete an account with transfer or hard-delete of linked items."""
    account = await uow.accounts.get_by_id(account_id)

    # Ensure not the last account
    active_count = await uow.accounts.count_active()
    # Count total non-deleted accounts (active + closed) minus this one
    total_non_deleted = active_count
    if account.status == "closed":
        # If closing a closed account, still need at least 1 other
        total_non_deleted = active_count  # active_count excludes closed
    # Simpler check: count all non-deleted accounts
    all_accounts = await uow.accounts.find_all()
    if all_accounts.total <= 1:
        raise CannotDeleteLastAccount()

    was_default = account.is_default
    result = {
        "transferred_transactions": 0,
        "transferred_recurrent": 0,
        "deleted_transactions": 0,
        "deleted_recurrent": 0,
    }

    if mode == "transfer":
        if not target_account_id:
            raise TargetAccountNotFound()
        if target_account_id == account_id:
            raise CannotTransferToSameAccount()

        target = await uow.accounts.get_by_id(target_account_id)
        if target.status == "closed":
            raise TargetAccountClosed()

        # Transfer transactions
        result["transferred_transactions"] = await uow.transactions.bulk_update_account(
            account_id, target_account_id
        )
        # Transfer recurrent items
        result[
            "transferred_recurrent"
        ] = await uow.recurrent_transactions.bulk_update_account(
            account_id, target_account_id
        )
        # Recalculate target balance
        await recalculate_balance(target_account_id, uow)

    elif mode == "delete":
        # Get IDs for FK-safe deletion order
        tx_ids = await uow.transactions.get_ids_by_account(account_id)
        recurrent_ids = await uow.recurrent_transactions.get_ids_by_account(account_id)

        # 1. Hard-delete recurrent payments first
        await uow.recurrent_payments.bulk_hard_delete_by_transaction_ids(tx_ids)
        await uow.recurrent_payments.bulk_hard_delete_by_recurrent_ids(recurrent_ids)

        # 2. Hard-delete transactions
        for tx_id in tx_ids:
            await uow.transactions.hard_delete_by_id(tx_id)
        result["deleted_transactions"] = len(tx_ids)

        # 3. Hard-delete recurrent items
        for rec_id in recurrent_ids:
            await uow.recurrent_transactions.hard_delete_by_id(rec_id)
        result["deleted_recurrent"] = len(recurrent_ids)

    # Hard-delete the account itself
    await uow.accounts.hard_delete_by_id(account_id)

    # Reassign default if needed
    if was_default:
        other = await uow.accounts.find_oldest_active(exclude_id=account_id)
        if other:
            await uow.accounts.update_by_id(other.id, is_default=True)

    return result
