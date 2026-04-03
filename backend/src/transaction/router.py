"""Transaction domain API endpoints."""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import TYPE_CHECKING

from fastapi import APIRouter, status

if TYPE_CHECKING:
    from src.transaction.models import Transaction
from fastapi.responses import StreamingResponse
from src.account.exceptions import AccountClosed
from src.account.service import recalculate_balance
from src.dependencies import (
    PaginationDependency,
    TenantableUnitOfWorkDependency,
)
from src.pagination import PaginationParams, PaginationResponse
from src.recurrent.service import create_payment, delete_payment_by_transaction
from src.transaction.dependencies import TransactionFiltersDep
from src.transaction.schemas import (
    TransactionCreateIn,
    TransactionOut,
    TransactionUpdateIn,
)

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=PaginationResponse[TransactionOut])
async def list_transactions(
    uow: TenantableUnitOfWorkDependency,
    pagination: PaginationDependency,
    filters: TransactionFiltersDep,
):
    result = await uow.transactions.find_all(
        filters=filters,
        pagination=pagination,
        sort_by=pagination.sort_by or "date",
        sort_order=pagination.sort_order,
    )
    return PaginationResponse.from_pagination_result(
        result,
        [TransactionOut.model_validate(i, from_attributes=True) for i in result.items],
    )


@router.get("/export")
async def export_transactions(
    uow: TenantableUnitOfWorkDependency,
    filters: TransactionFiltersDep,
):
    result = await uow.transactions.find_all(
        filters=filters,
        pagination=PaginationParams(page=-1),
        sort_by="date",
        sort_order="desc",
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["date", "payee", "amount", "currency", "category", "account", "notes"]
    )
    for tx in result.items:
        writer.writerow(
            [
                tx.date.isoformat() if isinstance(tx.date, date) else tx.date,
                tx.payee,
                tx.amount,
                tx.currency,
                tx.category.name if tx.category else "",
                tx.account.name if tx.account else "",
                tx.notes,
            ]
        )

    buf.seek(0)
    filename = f"transactions-{date.today().isoformat()}.csv"
    return StreamingResponse(
        buf,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TransactionOut)
async def create_transaction(
    data: TransactionCreateIn, uow: TenantableUnitOfWorkDependency
):
    # Validate account is not closed
    account = await uow.accounts.get_by_id(data.account_id)
    if account.status == "closed":
        raise AccountClosed()

    transaction = await uow.transactions.create(**data.model_dump())
    if transaction.recurrent_id:
        recurrent = await uow.recurrent_transactions.get_by_id(transaction.recurrent_id)
        await create_payment(
            recurrent_id=transaction.recurrent_id,
            transaction_id=transaction.id,
            transaction_date=transaction.date,
            cadence=recurrent.cadence,
            uow=uow,
        )

    # Recalculate account balance
    await recalculate_balance(data.account_id, uow)

    # Notifications
    await _notify_transaction(transaction, uow)

    return TransactionOut.model_validate(transaction, from_attributes=True)


@router.get("/{transaction_id}", response_model=TransactionOut)
async def get_transaction(transaction_id: int, uow: TenantableUnitOfWorkDependency):
    transaction = await uow.transactions.get_by_id(transaction_id)
    return TransactionOut.model_validate(transaction, from_attributes=True)


@router.put("/{transaction_id}", response_model=TransactionOut)
async def update_transaction(
    transaction_id: int, data: TransactionUpdateIn, uow: TenantableUnitOfWorkDependency
):
    old = await uow.transactions.get_by_id(transaction_id)
    old_recurrent_id = old.recurrent_id
    old_account_id = old.account_id

    # Validate new account is not closed (if account_id is changing)
    update_data = data.model_dump(exclude_unset=True)
    new_account_id = update_data.get("account_id")
    if new_account_id and new_account_id != old_account_id:
        new_account = await uow.accounts.get_by_id(new_account_id)
        if new_account.status == "closed":
            raise AccountClosed()

    transaction = await uow.transactions.update_by_id(
        transaction_id, **data.model_dump(exclude_unset=True)
    )
    new_recurrent_id = transaction.recurrent_id

    if old_recurrent_id != new_recurrent_id:
        # Unlink old
        if old_recurrent_id:
            await delete_payment_by_transaction(transaction.id, uow)
        # Link new
        if new_recurrent_id:
            recurrent = await uow.recurrent_transactions.get_by_id(new_recurrent_id)
            await create_payment(
                recurrent_id=new_recurrent_id,
                transaction_id=transaction.id,
                transaction_date=transaction.date,
                cadence=recurrent.cadence,
                uow=uow,
            )

    # Recalculate balance for affected accounts
    await recalculate_balance(transaction.account_id, uow)
    if old_account_id != transaction.account_id:
        await recalculate_balance(old_account_id, uow)

    return TransactionOut.model_validate(transaction, from_attributes=True)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(transaction_id: int, uow: TenantableUnitOfWorkDependency):
    transaction = await uow.transactions.get_by_id(transaction_id)
    account_id = transaction.account_id
    if transaction.recurrent_id:
        await delete_payment_by_transaction(transaction.id, uow)
    await uow.transactions.delete_by_id(transaction_id)

    # Recalculate account balance
    await recalculate_balance(account_id, uow)


async def _notify_transaction(
    transaction: Transaction, uow: TenantableUnitOfWorkDependency
) -> None:
    """Fire notifications for a newly created transaction."""
    from src.notification.constants import (
        LARGE_EXPENSE_THRESHOLD,
        NotificationCategory,
        NotificationType,
        ReferenceType,
    )
    from src.notification.service import create_notification

    uid: int = uow._user_id  # type: ignore[assignment]

    # Income received
    if transaction.amount > 0 and transaction.category:
        is_income = transaction.category.treat_as_income or (
            transaction.category.category_group
            and transaction.category.category_group.treat_as_income
        )
        if is_income:
            await create_notification(
                uow,
                user_id=uid,
                category=NotificationCategory.TRANSACTION_EVENT,
                type=NotificationType.INCOME_RECEIVED,
                title=f"Income received — ${abs(transaction.amount):,.2f}",
                reference_type=ReferenceType.TRANSACTION,
                reference_id=transaction.id,
            )

    # Recurrent fulfilled
    if transaction.recurrent_id:
        try:
            recurrent = await uow.recurrent_transactions.get_by_id(
                transaction.recurrent_id
            )
            await create_notification(
                uow,
                user_id=uid,
                category=NotificationCategory.TRANSACTION_EVENT,
                type=NotificationType.RECURRENT_FULFILLED,
                title=f"{recurrent.merchant} payment fulfilled",
                reference_type=ReferenceType.TRANSACTION,
                reference_id=transaction.id,
            )
        except Exception:  # nosec: B110 — notification is best-effort
            pass

    # Large expense
    if transaction.amount < -LARGE_EXPENSE_THRESHOLD:
        await create_notification(
            uow,
            user_id=uid,
            category=NotificationCategory.TRANSACTION_EVENT,
            type=NotificationType.LARGE_EXPENSE,
            title=f"Large expense: ${abs(transaction.amount):,.2f} at {transaction.payee}",
            reference_type=ReferenceType.TRANSACTION,
            reference_id=transaction.id,
        )
